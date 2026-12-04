"""
link_validator.py
Provides validation, cleaning, and quality checks for job links in the email bot.
"""
import requests
import urllib3
from urllib.parse import urlparse

# Disable SSL verification warnings to prevent logging noise
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Blocked/wrong domains for official posts
WRONG_DOMAINS = [
    "sarkariresult.com", "freejobalert.com", "rojgarresult.com",
    "naukri.com", "shine.com", "indeed.com", "foundit.in",
    "monsterindia.com", "timesjobs.com", "glassdoor.com",
    "facebook.com", "twitter.com", "instagram.com", "youtube.com",
    "linkedin.com/login", "linkedin.com/signup"
]

INVALID_PLACEHOLDERS = {
    "n/a", "na", "none", "null", "false", "tba", "coming soon", "tbd", "", "-",
    "not mentioned", "not specified", "not available"
}

def is_url_working(url: str) -> bool:
    """
    Checks if a URL is reachable and does not return HTTP 404 (Not Found).
    Bypasses SSL verification to avoid false negatives on government websites.
    """
    if not url or url.strip().lower() in INVALID_PLACEHOLDERS:
        return False
    if not url.startswith("http://") and not url.startswith("https://"):
        return False

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        # Try HEAD request first (faster)
        resp = requests.head(url, headers=headers, timeout=6, allow_redirects=True, verify=False)
        if resp.status_code == 404:
            print(f"[LINK CHECK] HEAD returned 404 for: {url}")
            return False
        if resp.status_code >= 400:
            # Try GET if HEAD returned 405 Method Not Allowed or other client error
            resp = requests.get(url, headers=headers, timeout=6, allow_redirects=True, verify=False, stream=True)
            if resp.status_code == 404:
                print(f"[LINK CHECK] GET returned 404 for: {url}")
                return False
        return True
    except requests.exceptions.RequestException as e:
        print(f"[LINK CHECK] HEAD check failed for {url}: {e}. Trying GET...")
        try:
            resp = requests.get(url, headers=headers, timeout=6, allow_redirects=True, verify=False, stream=True)
            if resp.status_code == 404:
                print(f"[LINK CHECK] GET returned 404 for: {url}")
                return False
            return True
        except Exception as ex:
            print(f"[LINK CHECK] Connection failed for {url}: {ex}")
            return False

def clean_and_validate_links(job_data: dict, source_url: str) -> dict:
    """
    Cleans placeholders, self-referential links (loops), and broken links.
    Normalizes them to 'Not Mentioned' so they are handled correctly by templates.
    """
    link_keys = [
        "APPLY_ONLINE_LINK", "NOTIFICATION_PDF", "OFFICIAL_WEBSITE", "REGISTRATION_LINK",
        "ADMIT_CARD_LINK", "ANSWER_KEY_LINK", "RESULT_LINK", "MERIT_LIST_LINK"
    ]

    source_clean = source_url.strip().lower().rstrip('/')

    for key in link_keys:
        val = job_data.get(key, "")
        if isinstance(val, dict):
            url = str(val.get("url", val.get("link", "")))
        else:
            url = str(val)

        url = url.strip()

        # 1. Check placeholder strings
        if not url or url.lower() in INVALID_PLACEHOLDERS:
            job_data[key] = "Not Mentioned"
            continue

        # 2. Check for self-referential / loops (matches source URL)
        url_clean = url.lower().rstrip('/')
        if url_clean == source_clean or source_clean in url_clean:
            print(f"[LINK CHECK] Loop detected on '{key}': points to source URL {url}")
            job_data[key] = "Not Mentioned"
            continue

        # 3. Check for valid scheme
        if not url.startswith("http://") and not url.startswith("https://"):
            print(f"[LINK CHECK] Invalid scheme on '{key}': {url}")
            job_data[key] = "Not Mentioned"
            continue

        # 4. Check for blocked wrong domains (e.g. sarkariresult.com)
        for bad in WRONG_DOMAINS:
            if bad in url.lower():
                print(f"[LINK CHECK] Blocked domain detected on '{key}': {url}")
                job_data[key] = "Not Mentioned"
                break
        if job_data[key] == "Not Mentioned":
            continue

        # 5. Reachability/404 check
        if not is_url_working(url):
            print(f"[LINK CHECK] Link '{key}' is broken/unreachable: {url}")
            job_data[key] = "Not Mentioned"
            continue

        # Update it with the sanitized URL
        job_data[key] = url

    return job_data
