"""
src/scrapers/gulf_scraper.py
Gulf job links via LinkedIn public search with Gulf city/location filters.

Removed (all block bots or timeout):
  - NaukriGulf, GulfTalent, Bayt  → block scraping
  - Aramco, ADNOC, NEOM, Emirates, Qatar Airways → DNS/timeout

Active sources:
  1. LinkedIn Gulf (main) — proven working, 7-day filter
  2. KuwaitJobsHere.com   — direct website scraping (no LinkedIn duplicate)
  3. Gulf News Jobs       — Google News RSS for Gulf jobs
"""
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

_SOCIAL = [
    "instagram.com", "facebook.com", "twitter.com", "x.com",
    "youtube.com", "tiktok.com", "snapchat.com", "pinterest.com",
    "linkedin.com/company", "linkedin.com/in/",
]

# Companies whose LinkedIn posts we should SKIP (we scrape them directly instead)
_LINKEDIN_COMPANY_BLOCKLIST = [
    "kuwaitjobshere",   # Scraped directly from kuwaitjobshere.com
]


def _is_social(url: str) -> bool:
    return any(b in url.lower() for b in _SOCIAL)


def _is_blocked_linkedin_company(job_url: str, soup_context: "BeautifulSoup | None" = None) -> bool:
    """Returns True if the LinkedIn job belongs to a blocked company."""
    url_lower = job_url.lower()
    for company in _LINKEDIN_COMPANY_BLOCKLIST:
        if company in url_lower:
            return True
    # Also check surrounding anchor text / data attributes if soup context given
    if soup_context:
        page_text = soup_context.get_text(" ", strip=True).lower()
        for company in _LINKEDIN_COMPANY_BLOCKLIST:
            if company in page_text and "/jobs/view/" in url_lower:
                return True
    return False


def _soup(url: str, timeout: int = 12) -> BeautifulSoup | None:
    try:
        res = requests.get(url, headers=HEADERS, timeout=timeout)
        if res.status_code == 200:
            return BeautifulSoup(res.text, "html.parser")
    except Exception as e:
        print(f"[GULF SCRAPER] Error fetching {url[:60]}: {e}")
    return None


# ──────────────────────────────────────────────────────────────────
# 1.  LinkedIn public search — Gulf cities  (MAIN SOURCE)
# ──────────────────────────────────────────────────────────────────
GULF_LOCATIONS = [
    "Dubai", "Abu Dhabi", "Riyadh", "Doha",
    "Kuwait City", "Muscat", "Manama"
]
GULF_KEYWORDS = [
    "Engineer", "Manager", "Analyst", "Developer",
    "Consultant", "Accountant", "Sales", "IT"
]


def get_linkedin_gulf_links(limit: int = 15) -> list:
    """
    Scrapes public LinkedIn job search with Gulf city filters.
    - Strictly last 7 days only (f_TPR=r604800)
    - Filters out jobs from blocked companies (e.g. kuwaitjobshere — scraped directly)
    """
    import random
    links = []
    locs = GULF_LOCATIONS.copy()
    kws  = GULF_KEYWORDS.copy()
    random.shuffle(locs)
    random.shuffle(kws)

    for loc in locs:
        if len(links) >= limit:
            break
        for kw in kws[:2]:
            if len(links) >= limit:
                break
            # f_TPR=r604800 → only jobs posted in last 7 days (604800 seconds)
            url = (
                f"https://www.linkedin.com/jobs/search"
                f"?keywords={quote(kw)}&location={quote(loc)}&f_TPR=r604800"
            )
            print(f"[GULF] LinkedIn -> {kw} in {loc} (Last 7 Days)")
            soup = _soup(url)
            if not soup:
                continue
            found = 0
            for a in soup.find_all("a", href=True):
                href = a["href"]
                if "/jobs/view/" in href and not _is_social(href):
                    clean = href.split("?")[0].strip()
                    # Skip jobs from companies we scrape directly
                    if _is_blocked_linkedin_company(clean):
                        print(f"[GULF] ⛔ Blocked company LinkedIn post — skipping: {clean[:60]}")
                        continue
                    if clean not in links:
                        links.append(clean)
                        found += 1
                if len(links) >= limit:
                    break
            print(f"[GULF] Found {found} links for {kw} in {loc}")
            time.sleep(1)

    return links[:limit]


# ──────────────────────────────────────────────────────────────────
# 2.  KuwaitJobsHere.com — Direct website scraping
#     Jobs posted by @kuwaitjobshere on LinkedIn come from their
#     own website. We scrape it directly to get richer data and
#     avoid being filtered by LinkedIn's login wall.
# ──────────────────────────────────────────────────────────────────
def get_kuwaitjobshere_links(limit: int = 10) -> list:
    """
    Scrapes job listings directly from kuwaitjobshere.com.
    Homepage = page 1, then pagination via /2, /3, /4 ...
    Job URL pattern: /jobs/XXXXXXX-job-title.html
    """
    links = []
    # Page 1 is the homepage itself; subsequent pages are /2, /3 ...
    page_urls = ["https://kuwaitjobshere.com/"] + [
        f"https://kuwaitjobshere.com/{p}" for p in range(2, 6)  # pages 2-5
    ]

    for url in page_urls:
        if len(links) >= limit:
            break
        print(f"[KUWAIT] Scraping: {url}")
        soup = _soup(url, timeout=15)
        if not soup:
            print(f"[KUWAIT] Failed to fetch {url}. Skipping.")
            continue

        found_on_page = 0
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            # Accept only individual job detail pages: /jobs/XXXXXXX-title.html
            if "/jobs/" in href and href.endswith(".html") and len(href) > 35:
                full_url = href if href.startswith("http") else f"https://kuwaitjobshere.com{href}"
                if full_url not in links:
                    links.append(full_url)
                    found_on_page += 1
            if len(links) >= limit:
                break

        print(f"[KUWAIT] Found {found_on_page} job links.")
        time.sleep(1)

    return links[:limit]


# ──────────────────────────────────────────────────────────────────
# 3.  Google News RSS — Gulf jobs  (lightweight, no bot block)
# ──────────────────────────────────────────────────────────────────
def get_gulf_news_links(limit: int = 8) -> list:
    """Gulf job headlines from Google News RSS."""
    links = []
    queries = [
        "Dubai Abu Dhabi job vacancy 2026 hiring",
        "Gulf jobs Saudi Arabia Qatar Kuwait 2026 recruitment",
    ]
    for q in queries:
        if len(links) >= limit:
            break
        rss_url = f"https://news.google.com/rss/search?q={quote(q)}&hl=en-IN&gl=IN&ceid=IN:en"
        try:
            res = requests.get(rss_url, headers=HEADERS, timeout=12)
            if res.status_code != 200:
                continue
            soup = BeautifulSoup(res.text, "xml")
            for item in soup.find_all("item"):
                link_tag = item.find("link")
                href = link_tag.text.strip() if link_tag else ""
                if href and not _is_social(href) and href not in links:
                    links.append(href)
                if len(links) >= limit:
                    break
        except Exception as e:
            print(f"[GULF] News RSS error: {e}")
    return links[:limit]


# ──────────────────────────────────────────────────────────────────
# Combined aggregator
# ──────────────────────────────────────────────────────────────────
def get_all_gulf_links(limit: int = 15) -> list:
    """
    Combined Gulf sources:
      1. KuwaitJobsHere.com direct   (high quality, no login wall)
      2. LinkedIn Gulf public search (7-day filter, company blocklist applied)
      3. Google News RSS             (fallback)
    """
    all_links = []

    # Source 1: KuwaitJobsHere direct (up to 5 slots)
    kuwait_limit = min(5, limit)
    kuwait_links = get_kuwaitjobshere_links(limit=kuwait_limit)
    all_links.extend(kuwait_links)
    print(f"[GULF] KuwaitJobsHere: {len(kuwait_links)} links collected.")

    # Source 2: LinkedIn Gulf (remaining slots)
    remaining = limit - len(all_links)
    if remaining > 0:
        li_links = get_linkedin_gulf_links(limit=remaining)
        all_links.extend(li_links)

    # Source 3: Google News RSS fallback
    if len(all_links) < limit:
        all_links.extend(get_gulf_news_links(limit=limit - len(all_links)))

    seen = set()
    unique = []
    for lnk in all_links:
        if lnk not in seen and not _is_social(lnk):
            seen.add(lnk)
            unique.append(lnk)
    return unique[:limit]
