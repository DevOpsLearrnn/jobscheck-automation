"""
scraper.py
Fetches and cleans text content from a job URL.
Lessons Learned:
  - Follow Google redirects to the real destination
  - Strip navigation / header / footer noise
  - Enforce a 2026-only rule to skip old / outdated posts
"""
import re
import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# Tags whose content we strip before sending to AI (saves tokens)
NOISE_TAGS = ["script", "style", "nav", "header", "footer",
              "aside", "form", "noscript", "svg", "iframe"]


def _unwrap_google_redirect(url: str) -> str:
    """Resolve google.com/url?... redirects to the final destination."""
    import urllib.parse
    if "google.com/url" in url:
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        inner = params.get("url", params.get("q", [url]))[0]
        return inner
    return url


def scrape_job_page(url: str, timeout: int = 15) -> dict:
    """
    Fetches `url`, follows redirects (handles Google alert redirects),
    and returns::

        {
            "url"  : final resolved URL,
            "text" : cleaned plain-text content,
            "html" : raw HTML,
            "year_ok": True if the page appears to contain 2026 content,
        }

    Returns empty dict on failure.
    """
    try:
        # Unwrap google.com/url redirect links immediately
        url = _unwrap_google_redirect(url)

        resp = requests.get(url, headers=HEADERS, timeout=timeout, allow_redirects=True)
        final_url = resp.url                       # after all redirects
        print(f"[SCRAPE] {final_url}")


        soup  = BeautifulSoup(resp.text, "html.parser")
        
        # PRESERVE LINKS: Expose actual URLs
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Make relative URLs absolute
            if href.startswith('/'):
                from urllib.parse import urljoin
                href = urljoin(final_url, href)
            
            # Identify if it's a PDF
            label = "[LINK]"
            if href.lower().endswith('.pdf'):
                label = "[DIRECT PDF FILE]"
            elif any(x in href.lower() for x in ['pdf', 'document', 'download']):
                label = "[POTENTIAL PDF]"
                
            a.string = f"{a.get_text(strip=True)} {label}: {href}"

        # Remove noise
        for tag in soup(NOISE_TAGS):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)

        # Collapse excessive whitespace
        text = re.sub(r'\n{3,}', '\n\n', text)

        # 2026 relevance check (skip pages that only mention old years)
        year_ok = _check_year_2026(text)

        return {
            "url"    : final_url,
            "text"   : text[:8000],    # cap to protect API quota
            "html"   : resp.text,
            "year_ok": year_ok,
        }

    except Exception as exc:
        print(f"[SCRAPE ERROR] {exc}")
        return {}


def has_job_keywords(text: str, min_markers: int = 2) -> bool:
    """
    Returns True if the page text contains enough recruitment-related
    keywords to be worth sending to the AI.  Saves API quota.
    """
    markers = [
        "vacancy", "vacancies", "recruitment", "apply online",
        "application form", "notification", "admit card",
        "result", "exam date", "last date", "eligibility",
    ]
    count = sum(1 for m in markers if m in text.lower())
    return count >= min_markers


def _check_year_2026(text: str) -> bool:
    """
    Returns True if the page text contains at least one mention of 2026.
    Soft filter – a page may be valid even without an explicit year.
    """
    return "2026" in text
