"""
pdf_handler.py
Handles detection of official vs competitor PDF links and re-hosts competitor PDFs to WordPress.
"""
import os
import re
import requests
from urllib.parse import urlparse
from src.wp_handler import upload_media, WP_USER, WP_APP_PASSWORD, WP_URL
from requests.auth import HTTPBasicAuth

# Official Indian Government Domain Patterns
OFFICIAL_DOMAINS = [
    ".gov.in",
    ".nic.in",
    "upsc.gov.in",
    "ssc.nic.in",
    "indianrailways.gov.in",
    "ncs.gov.in",
    "ibps.in",
    "drdo.gov.in",
    "isro.gov.in",
    "nta.ac.in",
]

def is_official_domain(url: str) -> bool:
    """Check if a URL belongs to a trusted government or official domain."""
    if not url or url == "Not Mentioned":
        return True
    
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    for official in OFFICIAL_DOMAINS:
        if domain.endswith(official) or official in domain:
            return True
    
    return False

def download_pdf(url: str, save_path: str) -> bool:
    """Download a PDF from a URL."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=30, stream=True)
        if resp.status_code == 200:
            content_type = resp.headers.get("Content-Type", "").lower()
            if "text/html" in content_type:
                print(f"❌ URL points to a webpage (like Google Drive) instead of a direct PDF: {content_type}")
                return False
                
            with open(save_path, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        else:
            print(f"❌ PDF Download failed: HTTP {resp.status_code}")
    except Exception as e:
        print(f"❌ Exception during PDF download: {e}")
    return False

def sanitize_filename(text: str) -> str:
    """Convert job title to a safe filename."""
    name = re.sub(r'[^a-zA-Z0-9\s-]', '', text).strip().lower()
    name = re.sub(r'\s+', '-', name)
    return name[:50]

def process_pdf_links_in_html(html_content: str, post_title: str) -> str:
    """
    Finds PDF links in HTML. If they are competitor links, re-hosts them.
    Returns the updated HTML.
    """
    # Regex to find links ending in .pdf
    # Pattern: <a...href="([^"]+\.pdf)"
    pdf_pattern = r'href=["\'](https?://[^"\']+\.pdf)["\']'
    matches = re.findall(pdf_pattern, html_content, re.IGNORECASE)
    
    if not matches:
        return html_content

    updated_html = html_content
    processed_urls = set()

    for pdf_url in matches:
        if pdf_url in processed_urls:
            continue
        processed_urls.add(pdf_url)

        # Skip official domains
        if is_official_domain(pdf_url):
            print(f"✅ PDF link is official: {pdf_url[:60]}...")
            continue

        print(f"⚠️ Competitor PDF detected: {pdf_url[:60]}...")
        
        # Prepare re-hosting
        clean_name = sanitize_filename(post_title)
        temp_filename = f"{clean_name}-updated-notification.pdf"
        temp_path = os.path.join(os.getcwd(), temp_filename)

        if download_pdf(pdf_url, temp_path):
            print(f"📥 Downloaded competitor PDF.")
            media_id = upload_media(temp_path, "application/pdf", temp_filename)
            
            if media_id:
                # Fetch new URL
                auth = HTTPBasicAuth(WP_USER, WP_APP_PASSWORD)
                try:
                    resp = requests.get(
                        f"{WP_URL}/wp-json/wp/v2/media/{media_id}",
                        auth=auth,
                        timeout=15
                    )
                    if resp.status_code == 200:
                        new_url = resp.json().get("source_url")
                        if new_url:
                            print(f"🚀 PDF Re-hosted: {new_url}")
                            # Replace all occurrences in HTML
                            updated_html = updated_html.replace(pdf_url, new_url)
                except Exception as e:
                    print(f"❌ Failed to fetch media URL: {e}")
            
            # Cleanup
            try: os.remove(temp_path)
            except: pass

    return updated_html
