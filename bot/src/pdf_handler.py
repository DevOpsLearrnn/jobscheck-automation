"""
pdf_handler.py
Handles detection of official vs competitor PDF links and re-hosts competitor PDFs to WordPress.
"""
import os
import re
import requests
import time
import base64
from urllib.parse import urlparse
from src.wp_publisher import upload_media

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
        return True # Don't process empty links
    
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    # Check against explicit official domain list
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
                print(f"[ERROR] URL points to a webpage (like Google Drive) instead of a direct PDF: {content_type}")
                return False
                
            with open(save_path, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            return True
        else:
            print(f"[ERROR] PDF Download failed: HTTP {resp.status_code}")
    except Exception as e:
        print(f"[ERROR] Exception during PDF download: {e}")
    return False

def sanitize_filename(text: str) -> str:
    """Convert job title to a safe filename."""
    name = re.sub(r'[^a-zA-Z0-9\s-]', '', text).strip().lower()
    name = re.sub(r'\s+', '-', name)
    return name[:50]

def process_pdf_link(job_data: dict, wp_url: str) -> dict:
    """
    Checks NOTIFICATION_PDF in job_data.
    If it's a competitor PDF, downloads it, uploads to WP, and updates link.
    """
    is_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true"
    pdf_url_raw = job_data.get("NOTIFICATION_PDF", "")
    
    if isinstance(pdf_url_raw, dict):
        pdf_url = str(pdf_url_raw.get("url", pdf_url_raw.get("link", "")))
    else:
        pdf_url = str(pdf_url_raw)
        
    pdf_url = pdf_url.strip()
    
    if not pdf_url or pdf_url.lower() in ["not mentioned", "none", "null", "false"]:
        return job_data

    # Skip re-hosting for private jobs unless it's a direct PDF
    if is_private and not pdf_url.lower().endswith('.pdf'):
        print(f"[PDF] Private job detected. Skipping re-hosting for non-PDF link.")
        return job_data

    # 1. Check if it's already an official domain
    if is_official_domain(pdf_url):
        print(f"[PDF] Link is official: {pdf_url}")
        return job_data

    print(f"[PDF] Competitor link detected: {pdf_url}")
    
    # 2. Prepare for re-hosting
    job_title = job_data.get("JOB_TITLE", "notification")
    clean_name = sanitize_filename(job_title)
    temp_filename = f"{clean_name}-notification.pdf"
    temp_path = os.path.join(os.getcwd(), temp_filename)
    
    # 3. Download
    if download_pdf(pdf_url, temp_path):
        print(f"[PDF] Downloaded to {temp_path}")
        
        # 4. Upload to WordPress
        media_id = upload_media(temp_path, "application/pdf", temp_filename)
        
        if media_id:
            # Get the new URL of the uploaded media
            WP_USER = os.getenv("WP_USER") or os.getenv("WP_USERNAME")
            WP_PASS = os.getenv("WP_APP_PASSWORD")
            auth_string = f"{WP_USER}:{WP_PASS}"
            token = base64.b64encode(auth_string.encode()).decode()
            
            try:
                resp = requests.get(
                    f"{wp_url.rstrip('/')}/wp-json/wp/v2/media/{media_id}",
                    headers={"Authorization": f"Basic {token}"},
                    timeout=15
                )
                if resp.status_code == 200:
                    new_url = resp.json().get("source_url")
                    if new_url:
                        print(f"[PDF] Re-hosted successfully: {new_url}")
                        job_data["NOTIFICATION_PDF"] = new_url
            except Exception as e:
                print(f"[ERROR] Failed to fetch media URL: {e}")
        
        # 5. Cleanup temp file
        try:
            os.remove(temp_path)
        except:
            pass
            
    return job_data
