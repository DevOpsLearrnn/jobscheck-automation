"""
src/scrapers/agent_scraper.py
Scrapes verified overseas job listings from:
  1. eMigrate Job Seeker Portal  (emigrate.gov.in)  — Tier 4 agent-verified jobs
  2. MEA Registered Recruiting Agent (RA) Directory  — official agent list

These are the ONLY legally-verified sources for broker/agent-type Gulf jobs in India.
All others (WhatsApp, Telegram, Instagram agents) are NOT used.
"""
import re
import requests
import io
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from typing import Optional

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/123.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

EMIGRATE_BASE    = "https://emigrate.gov.in"
EMIGRATE_JOBS_URL = "https://emigrate.gov.in/ext/jobSeeker.action"

# PDF URL for MEA Registered Recruiting Agents list (updated by MEA periodically)
MEA_RA_PDF_URL = "https://www.mea.gov.in/images/attach/03-list-4-2024.pdf"


# ──────────────────────────────────────────────────────────────────
# 1. eMigrate Job Seeker Portal
# ──────────────────────────────────────────────────────────────────
def get_emigrate_job_links(limit: int = 10) -> list:
    """
    Fetches overseas vacancy links from the eMigrate portal.
    Returns job detail page URLs.
    """
    links = []
    try:
        print("[AGENT] Fetching eMigrate overseas jobs...")
        res = requests.get(EMIGRATE_JOBS_URL, headers=HEADERS, timeout=20)
        if res.status_code != 200:
            print(f"[AGENT] eMigrate returned {res.status_code}")
            return links

        soup = BeautifulSoup(res.text, "html.parser")

        # Try to find job listing links (form-based portal)
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("/"):
                href = urljoin(EMIGRATE_BASE, href)
            if ("job" in href.lower() or "vacancy" in href.lower() or "demand" in href.lower()) and len(href) > 30:
                if href not in links:
                    links.append(href)
            if len(links) >= limit:
                break

        if not links:
            # Fallback: try the public job board sub-pages
            for subpath in [
                "/ext/jobSeeker.action?mode=jobList",
                "/ext/publicsearch.action",
            ]:
                res2 = requests.get(EMIGRATE_BASE + subpath, headers=HEADERS, timeout=15)
                if res2.status_code == 200:
                    soup2 = BeautifulSoup(res2.text, "html.parser")
                    for a in soup2.find_all("a", href=True):
                        href = a["href"]
                        if href.startswith("/"):
                            href = urljoin(EMIGRATE_BASE, href)
                        if len(href) > 35 and href not in links:
                            links.append(href)
                        if len(links) >= limit:
                            break
                if links:
                    break

        print(f"[AGENT] eMigrate: found {len(links)} links")
    except Exception as e:
        print(f"[AGENT] eMigrate error: {e}")

    return links[:limit]


# ──────────────────────────────────────────────────────────────────
# 2. MEA Registered Recruiting Agent (RA) PDF → extract agent websites
# ──────────────────────────────────────────────────────────────────
def get_ra_agent_websites(limit: int = 20) -> list:
    """
    Downloads the MEA Registered Recruiting Agent PDF and extracts
    agent website URLs. These websites are then scraped for overseas job links.
    Returns a list of agent website URLs.
    """
    websites = []
    try:
        print("[AGENT] Downloading MEA RA PDF list...")
        res = requests.get(MEA_RA_PDF_URL, headers=HEADERS, timeout=30)
        if res.status_code != 200:
            print(f"[AGENT] MEA RA PDF returned {res.status_code}")
            return websites

        # Try to extract URLs from PDF using pdfminer if available
        try:
            import pdfminer.high_level as pdf_hl
            text = pdf_hl.extract_text(io.BytesIO(res.content))
            urls = re.findall(r'https?://[^\s,\n]+', text)
            for url in urls:
                url = url.strip().strip('"\'').rstrip(".,;:)[]{}").strip('"\'')
                if len(url) > 10 and url not in websites:
                    websites.append(url)
                if len(websites) >= limit:
                    break
            print(f"[AGENT] MEA PDF: extracted {len(websites)} agent URLs (pdfminer)")
        except ImportError:
            # Fallback: regex on raw bytes
            raw_text = res.content.decode("latin-1", errors="replace")
            urls = re.findall(r'https?://[^\s<>,\n]+', raw_text)
            for url in urls:
                url = url.strip().strip('"\'').rstrip(".,;:)[]{}").strip('"\'')
                if len(url) > 10 and url not in websites:
                    websites.append(url)
                if len(websites) >= limit:
                    break
            print(f"[AGENT] MEA PDF: extracted {len(websites)} agent URLs (fallback)")
    except Exception as e:
        print(f"[AGENT] MEA RA PDF error: {e}")

    return websites[:limit]


def get_agent_job_links_from_site(agent_url: str, limit: int = 3) -> list:
    """
    Given a registered agent's website URL, scrapes their careers/jobs page.
    """
    links = []
    careers_paths = [
        "/jobs", "/careers", "/vacancies", "/overseas-jobs",
        "/current-openings", "/job-listings",
    ]
    try:
        # Try the base site first
        res = requests.get(agent_url, headers=HEADERS, timeout=12)
        if res.status_code != 200:
            return links
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("/"):
                href = urljoin(agent_url, href)
            if any(p in href.lower() for p in ["job", "career", "vacanc", "opening"]) and len(href) > 20:
                if href not in links:
                    links.append(href)
            if len(links) >= limit:
                return links

        # Try known careers sub-paths
        for path in careers_paths:
            if len(links) >= limit:
                break
            try:
                res2 = requests.get(agent_url.rstrip("/") + path, headers=HEADERS, timeout=10)
                if res2.status_code == 200:
                    soup2 = BeautifulSoup(res2.text, "html.parser")
                    for a in soup2.find_all("a", href=True):
                        href = a["href"]
                        if href.startswith("/"):
                            href = urljoin(agent_url, href)
                        if len(href) > 20 and href not in links:
                            links.append(href)
                        if len(links) >= limit:
                            break
            except Exception:
                pass
    except Exception as e:
        print(f"[AGENT] Error scraping {agent_url}: {e}")
    return links[:limit]


def get_all_agent_links(limit: int = 10) -> list:
    """
    Combines eMigrate job links + jobs from MEA-registered agent websites.
    These are the safest, legally-verified overseas job sources.
    """
    all_links = []

    # eMigrate direct jobs
    all_links.extend(get_emigrate_job_links(limit=limit // 2))

    # Agent websites → job links
    agent_sites = get_ra_agent_websites(limit=10)
    for site in agent_sites[:5]:   # Try top 5 agent sites
        if len(all_links) >= limit:
            break
        all_links.extend(get_agent_job_links_from_site(site, limit=3))

    seen = set()
    unique = [l for l in all_links if not (l in seen or seen.add(l))]
    return unique[:limit]
