import os
import sys
import json
import requests
import argparse
import datetime
from main import process_links

# Force IPv4 socket resolution
try:
    import src.utils.ipv4_patch
except ImportError:
    try:
        import ipv4_patch
    except ImportError:
        pass

# Reconfigure stdout/stderr to support Unicode (UTF-8) on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
}


def parse_iso_datetime(dt_str):
    """Parses ISO-8601 datetime string to naive UTC datetime safely across Python versions."""
    try:
        return datetime.datetime.strptime(dt_str[:19], "%Y-%m-%dT%H:%M:%S")
    except Exception as e:
        print(f"[DATE] Parse failed for '{dt_str}': {e}")
        return None


# ─── India/Remote location keywords ──────────────────────────────────────────
_INDIA_KEYWORDS = [
    "india", "bangalore", "bengaluru", "pune", "gurugram", "gurgaon",
    "delhi", "mumbai", "chennai", "hyderabad", "noida", "ahmedabad",
    "kolkata", "remote india", "blr", "ncr", "bom", "hyd"
]
_REMOTE_KEYWORDS = ["remote", "wfh", "work from home", "anywhere", "worldwide"]

def _is_india_or_remote(location_str: str) -> bool:
    loc = location_str.lower()
    return any(k in loc for k in _INDIA_KEYWORDS) or any(k in loc for k in _REMOTE_KEYWORDS)

def _is_non_english(text: str) -> bool:
    """Detect Portuguese/Spanish/French to skip non-English jobs."""
    markers = ["vaga de", "experiência", "conhecimento", "português", "requisito",
               "estágio", "remoto de", "años de", "experiencia", "disponibilidad"]
    return any(m in text.lower() for m in markers)


# ─── GREENHOUSE API ───────────────────────────────────────────────────────────
def get_greenhouse_links(companies, days=30):
    """Fetches job URLs from Greenhouse boards API for listed companies."""
    links = []
    current_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    for comp in companies:
        name = comp.get("name")
        slug = comp.get("slug")
        print(f"[GREENHOUSE] Fetching {name} ({slug})...", flush=True)
        url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                print(f"[GREENHOUSE] 404 for slug '{slug}'. Skipping.")
                continue
            r.raise_for_status()
            jobs = r.json().get("jobs", [])
            print(f"[GREENHOUSE] {name}: {len(jobs)} total jobs")

            added = 0
            for job in jobs:
                location = job.get("location", {}).get("name", "")
                if not _is_india_or_remote(location):
                    continue

                pub_str = job.get("first_published") or job.get("updated_at")
                if pub_str:
                    pub_dt = parse_iso_datetime(pub_str)
                    if pub_dt and (current_time - pub_dt).days > days:
                        continue

                job_url = job.get("absolute_url")
                if job_url:
                    links.append(job_url)
                    added += 1

            print(f"[GREENHOUSE] {name}: {added} India/Remote jobs added")
        except Exception as e:
            print(f"[GREENHOUSE] Error for {name}: {e}")

    return links


# ─── LEVER API ───────────────────────────────────────────────────────────────
def get_lever_links(companies, days=30):
    """Fetches job URLs from Lever public postings API."""
    links = []
    current_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    for comp in companies:
        name = comp.get("name")
        slug = comp.get("slug")
        print(f"[LEVER] Fetching {name} ({slug})...", flush=True)
        url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                print(f"[LEVER] 404 for slug '{slug}'. Skipping.")
                continue
            r.raise_for_status()
            jobs = r.json()
            if not isinstance(jobs, list):
                print(f"[LEVER] Unexpected response for {name}. Skipping.")
                continue
            print(f"[LEVER] {name}: {len(jobs)} total jobs")

            added = 0
            for job in jobs:
                categories = job.get("categories", {})
                location = categories.get("location") or ""
                all_locs = " ".join(categories.get("allLocations", []))
                workplace = job.get("workplaceType", "")

                is_india = _is_india_or_remote(location) or _is_india_or_remote(all_locs)
                is_remote = "remote" in workplace.lower()
                if not (is_india or is_remote):
                    continue

                # Date filter (createdAt = epoch ms)
                created_ms = job.get("createdAt")
                if created_ms:
                    try:
                        pub_dt = datetime.datetime.fromtimestamp(created_ms / 1000.0, datetime.timezone.utc).replace(tzinfo=None)
                        if (current_time - pub_dt).days > days:
                            continue
                    except Exception:
                        pass

                # Language check
                if _is_non_english(job.get("description", "")):
                    continue

                job_url = job.get("hostedUrl")
                if job_url:
                    links.append(job_url)
                    added += 1

            print(f"[LEVER] {name}: {added} India/Remote jobs added")
        except Exception as e:
            print(f"[LEVER] Error for {name}: {e}")

    return links


# ─── ASHBY API ───────────────────────────────────────────────────────────────
def get_ashby_links(companies, days=30):
    """Fetches job URLs from Ashby public job board API."""
    links = []
    current_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    for comp in companies:
        name = comp.get("name")
        slug = comp.get("slug")
        print(f"[ASHBY] Fetching {name} ({slug})...", flush=True)
        # Ashby public API endpoint
        url = "https://api.ashbyhq.com/posting-api/job-board/{}".format(slug)
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                print(f"[ASHBY] 404 for slug '{slug}'. Skipping.")
                continue
            r.raise_for_status()
            data = r.json()
            jobs = data.get("jobs", [])
            print(f"[ASHBY] {name}: {len(jobs)} total jobs")

            added = 0
            for job in jobs:
                # Location filter
                location = job.get("location") or ""
                is_remote = job.get("isRemote", False)
                if not (is_remote or _is_india_or_remote(location)):
                    continue

                # Date filter
                pub_str = job.get("publishedAt") or job.get("updatedAt")
                if pub_str:
                    pub_dt = parse_iso_datetime(pub_str)
                    if pub_dt and (current_time - pub_dt).days > days:
                        continue

                job_url = job.get("jobUrl")
                if job_url:
                    links.append(job_url)
                    added += 1

            print(f"[ASHBY] {name}: {added} India/Remote jobs added")
        except Exception as e:
            print(f"[ASHBY] Error for {name}: {e}")

    return links


# ─── REMOTE OK API ────────────────────────────────────────────────────────────
def get_remoteok_links(config):
    """Fetches and filters tech jobs from RemoteOK public API."""
    links = []
    tags_filter = set(t.lower() for t in config.get("tags", []))
    limit = config.get("limit", 15)

    print("[REMOTEOK] Fetching jobs from remoteok.com/api...", flush=True)
    try:
        r = requests.get("https://remoteok.com/api", headers=HEADERS, timeout=15)
        r.raise_for_status()
        data = r.json()

        if not isinstance(data, list) or len(data) <= 1:
            print("[REMOTEOK] No jobs or invalid response.")
            return links

        jobs = data[1:]  # First item is a legal disclaimer
        print(f"[REMOTEOK] Total jobs: {len(jobs)}")

        added = 0
        for job in jobs:
            if _is_non_english(job.get("description", "")):
                continue



            position = job.get("position", "").lower()
            tags = [t.lower() for t in job.get("tags", [])]

            matches = any(t in tags_filter for t in tags)
            if not matches:
                kws = ["engineer", "developer", "programmer", "writer", "designer",
                       "architect", "data", "scrum", "product manager", "devops"]
                matches = any(kw in position for kw in kws)

            if not matches:
                continue

            job_url = job.get("url") or job.get("apply_url")
            if job_url:
                links.append(job_url)
                added += 1
                if added >= limit:
                    break

        print(f"[REMOTEOK] {added} filtered tech remote jobs added")
    except Exception as e:
        print(f"[REMOTEOK] Error: {e}")

    return links


# ─── WE WORK REMOTELY RSS ─────────────────────────────────────────────────────
def get_weworkremotely_links(config):
    """Fetches jobs from We Work Remotely RSS feeds for given categories."""
    if not config.get("enabled", False):
        return []

    links = []
    limit = config.get("limit", 10)
    categories = config.get("categories", ["programming"])

    CATEGORY_FEEDS = {
        "programming":       "https://weworkremotely.com/categories/remote-programming-jobs.rss",
        "devops-sysadmin":   "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
        "design-ui-ux":      "https://weworkremotely.com/categories/remote-design-jobs.rss",
        "product":           "https://weworkremotely.com/categories/remote-product-jobs.rss",
        "data-science":      "https://weworkremotely.com/categories/remote-data-science-jobs.rss",
        "management":        "https://weworkremotely.com/categories/remote-management-jobs.rss",
    }

    try:
        import xml.etree.ElementTree as ET
    except ImportError:
        print("[WWR] xml.etree not available. Skipping.")
        return links

    for cat in categories:
        feed_url = CATEGORY_FEEDS.get(cat)
        if not feed_url:
            continue
        print(f"[WWR] Fetching {cat} feed...", flush=True)
        try:
            r = requests.get(feed_url, headers=HEADERS, timeout=15)
            if r.status_code != 200:
                print(f"[WWR] HTTP {r.status_code} for {cat}. Skipping.")
                continue
            try:
                root = ET.fromstring(r.content)
            except ET.ParseError as pe:
                print(f"[WWR] XML parse error for {cat}: {pe}")
                continue
            added = 0
            for item in root.findall(".//item"):
                link_el = item.find("link")
                guid_el = item.find("guid")
                job_url = (link_el.text if link_el is not None else None) or \
                          (guid_el.text if guid_el is not None else None)
                if job_url and job_url.startswith("http") and job_url not in links:
                    links.append(job_url)
                    added += 1
                    if added >= limit:
                        break
            print(f"[WWR] {cat}: {added} jobs added")
        except Exception as e:
            print(f"[WWR] Error for {cat}: {e}")

    return links


# ─── SMARTRECRUITERS API ─────────────────────────────────────────────────────
def get_smartrecruiters_links(companies, days=30):
    """Fetches job URLs from SmartRecruiters postings API."""
    links = []
    current_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    for comp in companies:
        name = comp.get("name")
        slug = comp.get("slug")
        print(f"[SMARTRECRUITERS] Fetching {name} ({slug})...", flush=True)
        url = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                print(f"[SMARTRECRUITERS] 404 for slug '{slug}'. Skipping.")
                continue
            r.raise_for_status()
            data = r.json()
            jobs = data.get("content", [])
            print(f"[SMARTRECRUITERS] {name}: {len(jobs)} total jobs")

            added = 0
            for job in jobs:
                location_data = job.get("location", {})
                city = location_data.get("city") or ""
                country = location_data.get("country") or ""
                region = location_data.get("region") or ""
                is_remote = location_data.get("remote", False)
                location_str = f"{city} {region} {country}"

                if not (is_remote or _is_india_or_remote(location_str)):
                    continue

                pub_str = job.get("releasedDate")
                if pub_str:
                    pub_dt = parse_iso_datetime(pub_str)
                    if pub_dt and (current_time - pub_dt).days > days:
                        continue

                uuid = job.get("uuid")
                if uuid:
                    job_url = f"https://jobs.smartrecruiters.com/{slug}/{uuid}"
                    links.append(job_url)
                    added += 1

            print(f"[SMARTRECRUITERS] {name}: {added} India/Remote jobs added")
        except Exception as e:
            print(f"[SMARTRECRUITERS] Error for {name}: {e}")

    return links


# ─── JOBVITE RSS ─────────────────────────────────────────────────────────────
def get_jobvite_links(companies, days=30):
    """Fetches job URLs from Jobvite public RSS feed."""
    links = []
    current_time = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)

    try:
        import xml.etree.ElementTree as ET
    except ImportError:
        print("[JOBVITE] xml.etree not available. Skipping.")
        return links

    for comp in companies:
        name = comp.get("name")
        slug = comp.get("slug")
        print(f"[JOBVITE] Fetching {name} ({slug})...", flush=True)
        url = f"https://jobs.jobvite.com/careers/{slug}/jobs/rss"
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            if r.status_code == 404:
                print(f"[JOBVITE] 404 for slug '{slug}'. Skipping.")
                continue
            r.raise_for_status()
            
            try:
                root = ET.fromstring(r.content)
            except ET.ParseError as pe:
                print(f"[JOBVITE] XML parse error for {name}: {pe}")
                continue
            added = 0
            for item in root.findall(".//item"):
                title = item.find("title").text or ""
                link_el = item.find("link")
                job_url = link_el.text if link_el is not None else None
                desc_text = item.find("description").text or ""
                
                if not (_is_india_or_remote(title) or _is_india_or_remote(desc_text)):
                    continue

                pub_date_el = item.find("pubDate")
                if pub_date_el is not None and pub_date_el.text:
                    try:
                        from email.utils import parsedate_to_datetime
                        pub_dt = parsedate_to_datetime(pub_date_el.text).replace(tzinfo=None)
                        if (current_time - pub_dt).days > days:
                            continue
                    except Exception:
                        pass

                if job_url and job_url.startswith("http") and job_url not in links:
                    links.append(job_url)
                    added += 1

            print(f"[JOBVITE] {name}: {added} India/Remote jobs added")
        except Exception as e:
            print(f"[JOBVITE] Error for {name}: {e}")

    return links


# ─── JOBGETHER API ───────────────────────────────────────────────────────────
def get_jobgether_links(config):
    """Fetches job URLs from Jobgether Remote Jobs page."""
    if not config.get("enabled", False):
        return []

    links = []
    limit = config.get("limit", 10)
    
    print("[JOBGETHER] Fetching jobs from jobgether.com/remote-jobs...", flush=True)
    try:
        from bs4 import BeautifulSoup
        url = "https://jobgether.com/remote-jobs"
        r = requests.get(url, headers=HEADERS, timeout=15)
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        
        job_cards = soup.select("a[href^='/offer/']")
        added = 0
        for card in job_cards:
            href = card.get("href")
            if href:
                job_url = "https://jobgether.com" + href
                if job_url not in links:
                    links.append(job_url)
                    added += 1
                    if added >= limit:
                        break
        
        print(f"[JOBGETHER] {added} India/Remote jobs added")
    except Exception as e:
        print(f"[JOBGETHER] Error: {e}")

    return links


# ─── MAIN RUNNER ─────────────────────────────────────────────────────────────
def run_career_automation():
    parser = argparse.ArgumentParser(description="JobsCheck Company Career Runner")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print job URLs without posting to WordPress")
    parser.add_argument("--limit", type=int, default=5,
                        help="Maximum number of jobs to post per run (0 = no limit)")
    parser.add_argument(
        "--source", default="all",
        choices=["all", "greenhouse", "lever", "ashby", "remoteok", "wwr", "smartrecruiters", "jobvite", "jobgether"],
        help="Which career source to pull from (default: all)"
    )
    parser.add_argument("--days", type=int, default=30,
                        help="Only include jobs published within the last N days (default: 30)")
    args = parser.parse_args()

    # Resolve config file
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "career_companies.json")

    if not os.path.exists(config_path):
        print(f"[CRITICAL] Config file not found at {config_path}")
        sys.exit(1)

    with open(config_path, "r") as f:
        config = json.load(f)

    greenhouse_companies      = config.get("greenhouse", [])
    lever_companies           = config.get("lever", [])
    ashby_companies           = config.get("ashby", [])
    remoteok_config           = config.get("remoteok", {})
    wwr_config                = config.get("weworkremotely", {})
    smartrecruiters_companies = config.get("smartrecruiters", [])
    jobvite_companies         = config.get("jobvite", [])
    jobgether_config          = config.get("jobgether", {})

    src = args.source

    print("=" * 54)
    print(f"  COMPANY CAREER AUTOMATION  [source={src.upper()}]")
    print("=" * 54)

    links = []

    if src in ("all", "greenhouse"):
        links.extend(get_greenhouse_links(greenhouse_companies, days=args.days))

    if src in ("all", "lever"):
        links.extend(get_lever_links(lever_companies, days=args.days))

    if src in ("all", "ashby"):
        links.extend(get_ashby_links(ashby_companies, days=args.days))

    if src in ("all", "remoteok"):
        links.extend(get_remoteok_links(remoteok_config))

    if src in ("all", "wwr"):
        links.extend(get_weworkremotely_links(wwr_config))

    if src in ("all", "smartrecruiters"):
        links.extend(get_smartrecruiters_links(smartrecruiters_companies, days=args.days))

    if src in ("all", "jobvite"):
        links.extend(get_jobvite_links(jobvite_companies, days=args.days))

    if src in ("all", "jobgether"):
        links.extend(get_jobgether_links(jobgether_config))

    # Remove duplicates preserving order
    links = list(dict.fromkeys(links))
    print(f"\n[TOTAL] {len(links)} unique job links collected from company career portals.")

    if args.dry_run:
        print("\n--- DRY-RUN: Links found (not posting) ---")
        for i, l in enumerate(links, 1):
            print(f"  {i:3d}. {l}")
        print(f"--- END (total: {len(links)}) ---")
        print("[DRY-RUN] Done. Nothing was posted.")
    else:
        if not links:
            print("[INFO] No new jobs found. Exiting.")
            return
        limit_val = args.limit if args.limit > 0 else None
        print(f"[PROCESS] Passing {len(links)} links to process_links (limit={limit_val or 'Unlimited'})...")
        process_links(links, limit=limit_val)


if __name__ == "__main__":
    run_career_automation()
