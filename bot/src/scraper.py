import requests
from bs4 import BeautifulSoup

def scrape_url(url: str) -> str:
    """
    Scrapes the text content from a given URL.
    Returns the combined text of all paragraphs and tables.
    """
    try:
        # Handling Google Redirect Links (commonly found in Google Alerts)
        if "google.com/url" in url:
            from urllib.parse import urlparse, parse_qs
            parsed_url = urlparse(url)
            query_params = parse_qs(parsed_url.query)
            if "url" in query_params:
                url = query_params["url"][0]
                print(f"[REDIRECT] Following to: {url}")
            elif "q" in query_params:
                url = query_params["q"][0]
                print(f"[REDIRECT] Following to: {url}")

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
        
        # Follow redirects manually for tricky sites
        session = requests.Session()
        res = session.get(url, headers=headers, timeout=15, allow_redirects=True)
        res.raise_for_status()
        
        # Final URL might have changed after redirects
        soup = BeautifulSoup(res.text, "html.parser")
        
        # Try to find a direct apply link (e.g. Workday page)
        direct_apply_url = None
        for a in soup.find_all('a'):
            href = a.get('href', '')
            data_apply = a.get('data-apply-url', '')
            target_link = data_apply if data_apply else href
            
            if not target_link or target_link.startswith('javascript:') or target_link.startswith('mailto:'):
                continue
                
            if target_link.startswith('/'):
                from urllib.parse import urljoin
                target_link = urljoin(url, target_link)
                
            classes = a.get('class', [])
            if not classes:
                classes = []
            elif isinstance(classes, str):
                classes = [classes]
            classes_str = ' '.join(classes).lower()
            text_lower = a.get_text().lower()
            
            # Match apply indicators
            if 'job-apply' in classes_str or text_lower.strip() in ['apply', 'apply now', 'apply online', 'apply for this job']:
                direct_apply_url = target_link
                break

        # Expose actual URLs
        for a in soup.find_all('a', href=True):
            href = a['href']
            # Make absolute
            if href.startswith('/'):
                from urllib.parse import urljoin
                href = urljoin(url, href)
                
            label = "[LINK]"
            if href.lower().endswith('.pdf'):
                label = "[DIRECT PDF FILE]"
            elif any(x in href.lower() for x in ['pdf', 'document', 'download', 'manual']):
                label = "[POTENTIAL PDF]"
            elif any(x in href.lower() for x in ['career', 'hiring', 'current-opening', 'jobs', 'apply', 'register', 'workday', 'recruiting', 'job/']) or any(y in a.get_text().lower() for y in ['apply', 'register', 'submission']):
                label = "[APPLY/CAREER LINK]"
            elif any(x in href.lower() for x in ['freshersworld', 'naukri', 'indeed', 'shine', 'monster', 'foundit', 'linkedin', 'timesjobs']):
                label = "[JOB BOARD LINK]"
            else:
                label = "[OUTBOUND SITE]"

            atxt = a.get_text(strip=True)
            a.string = f"{atxt} {label}: {href}"
            
        # We target paragraphs and tables where job details usually reside
        content_elements = soup.find_all(['p', 'table', 'li', 'h1', 'h2', 'h3'])
        text_lines = [element.get_text(separator=' ', strip=True) for element in content_elements]
        
        # Join uniquely to avoid massive duplication
        seen = set()
        unique_lines = []
        for line in text_lines:
            if line and line not in seen:
                seen.add(line)
                unique_lines.append(line)
                
        # NEW: Deep Metadata Extraction Fallback
        description_text = ""
        if len("\n".join(unique_lines)) < 200:
            meta_desc = soup.find("meta", attrs={"name": "description"}) or \
                        soup.find("meta", attrs={"property": "og:description"}) or \
                        soup.find("meta", attrs={"name": "twitter:description"})
            if meta_desc:
                description_text = meta_desc.get("content", "").strip()
                print(f"[INFO] Short content. Recovered description: {description_text[:50]}...")
        
        full_scraped_text = "\n".join(unique_lines)
        if description_text:
            full_scraped_text = f"SUMMARY FROM METADATA: {description_text}\n\nBODY CONTENT:\n{full_scraped_text}"
            
        if direct_apply_url:
            print(f"[SCRAPER] Found direct apply URL: {direct_apply_url}")
            full_scraped_text = f"DIRECT_APPLY_URL: {direct_apply_url}\n\n" + full_scraped_text

        return full_scraped_text
    except Exception as e:
        print(f"[!] Scraping failed for {url}: {str(e)}")
        return ""

def get_competitor_latest_job_links(limit: int = 5) -> list:
    """
    Fallback function: Visits a competitor (e.g., sarkariresult.com) 
    and grabs a list of valid job post links from the 'Latest Jobs' section.
    """
    links = []
    try:
        url = "https://www.sarkariresult.com/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        }
        res = requests.get(url, headers=headers, timeout=15)
        res.raise_for_status()
        
        soup = BeautifulSoup(res.text, "html.parser")
        
        latest_job_section = None
        for div in soup.find_all('div'):
            if div.get_text(strip=True).startswith('Latest Job'):
                latest_job_section = div
                break
        
        source = latest_job_section if latest_job_section else soup
        
        import datetime
        current_year = str(datetime.datetime.now().year)
        
        for a in source.find_all('a', href=True):
            href = a['href']
            # User requested strictly 2026 jobs (the current year)
            if current_year in href and "/latestjob/" not in href and len(href) > 20:
                if "http" not in href:
                    full_url = f"https://www.sarkariresult.com{href}" if href.startswith("/") else f"https://www.sarkariresult.com/{href}"
                else:
                    full_url = href
                
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit:
                    break
                    
        return links
    except Exception as e:
        print(f"[!] Competitor fetch failed: {str(e)}")
        return links

def get_fja_latest_job_links(limit: int = 5) -> list:
    """
    Fallback function: Visits freejobalert.com
    and grabs a list of valid job post links.
    """
    links = []
    try:
        url = "https://www.freejobalert.com/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        res = requests.get(url, headers=headers, timeout=15)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        import datetime
        current_year = str(datetime.datetime.now().year)
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            if current_year in href and len(href) > 20:
                if full_url := href if href.startswith("http") else f"https://www.freejobalert.com{href}" if href.startswith("/") else f"https://www.freejobalert.com/{href}":
                     if full_url not in links:
                         links.append(full_url)
                     if len(links) >= limit:
                         break
        return links
    except Exception as e:
        print(f"[!] FreeJobAlert fetch failed: {str(e)}")
        return links

def get_rr_latest_job_links(limit: int = 5) -> list:
    """
    Fallback function: Visits rojgarresult.com
    and grabs a list of valid job post links.
    """
    links = []
    try:
        url = "https://rojgarresult.com/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        res = requests.get(url, headers=headers, timeout=15)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        import datetime
        current_year = str(datetime.datetime.now().year)
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            if current_year in href and len(href) > 20:
                if full_url := href if href.startswith("http") else f"https://rojgarresult.com{href}" if href.startswith("/") else f"https://rojgarresult.com/{href}":
                     if full_url not in links:
                         links.append(full_url)
                     if len(links) >= limit:
                         break
        return links
    except Exception as e:
        print(f"[!] RojgarResult fetch failed: {str(e)}")
        return links
def get_jagran_josh_links(limit: int = 5) -> list:
    """Visits Jagran Josh latest jobs section."""
    links = []
    try:
        url = "https://www.jagranjosh.com/articles-latest-jobs-1284725026-1"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        import datetime
        current_year = str(datetime.datetime.now().year)
        for a in soup.find_all('a', href=True):
            href = a['href']
            if current_year in a.get_text() and "/articles/" in href and len(href) > 30:
                full_url = f"https://www.jagranjosh.com{href}" if href.startswith("/") else href
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] JagranJosh failed: {e}")
    return links

def get_indgovtjobs_links(limit: int = 5) -> list:
    """Visits IndGovtJobs.in."""
    links = []
    try:
        url = "https://www.indgovtjobs.in/"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        # They have a clear table/list structure
        for a in soup.find_all('a', href=True):
            href = a['href']
            if ".html" in href and "2026" in href and len(href) > 40:
                if href not in links:
                    links.append(href)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] IndGovtJobs failed: {e}")
    return links

def get_adda247_links(limit: int = 5) -> list:
    """Visits Adda247 Jobs section."""
    links = []
    try:
        url = "https://www.adda247.com/jobs/"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all('a', href=True):
            href = a['href']
            if "/jobs/" in href and len(href) > 30 and "2026" in a.get_text():
                full_url = f"https://www.adda247.com{href}" if href.startswith("/") else href
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] Adda247 failed: {e}")
    return links

def get_careerpower_links(limit: int = 5) -> list:
    """Visits Career Power Blog."""
    links = []
    try:
        url = "https://www.careerpower.in/blog/"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        import datetime
        current_year = str(datetime.datetime.now().year)
        
        exclude_words = ["result", "admit-card", "admit card", "answer-key", "answer key", "syllabus", "cut-off", "cutoff", "marksheet"]
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text().lower()
            
            # Skip if it's an update rather than a job post
            if any(word in href.lower() or word in text for word in exclude_words):
                continue
                
            if "/blog/" in href and (current_year in text or current_year in href) and len(href) > 30:
                full_url = f"https://www.careerpower.in{href}" if href.startswith("/") else href
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] CareerPower failed: {e}")
    return links

def get_sarkariexam_links(limit: int = 5) -> list:
    """Visits Sarkari Exam."""
    links = []
    try:
        url = "https://www.sarkariexam.com/"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all('a', href=True):
            href = a['href']
            if "/sarkari-result/" in href and "2026" in a.get_text():
                if href not in links:
                    links.append(href)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] SarkariExam failed: {e}")
    return links

def get_govtjobs_india_links(limit: int = 5) -> list:
    """Visits govtjobs.co.in."""
    links = []
    try:
        url = "https://www.govtjobs.co.in/"
        res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all('a', href=True):
            href = a['href']
            if "/job/" in href and "2026" in href:
                if href not in links:
                    links.append(href)
                if len(links) >= limit: break
    except Exception as e: print(f"[!] GovtJobsIndia failed: {e}")
    return links

def get_private_india_links(limit: int = 5) -> list:
    """Discovers private jobs from Top portals."""
    links = []
    # Targeting easy-to-scrape "Latest" pages of Indian job boards
    sources = [
        "https://www.freshersworld.com/jobs/jobsearch",
        "https://www.freshersworld.com/jobs/category/walkin-job-vacancies",
        "https://www.freshersworld.com/jobs/it-software-jobs",
        "https://www.foundit.in/srp/results?query=jobs"
    ]
    for url in sources:
        try:
            print(f"[DISCOVERY] Scraping {url} for Private Jobs...")
            res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            soup = BeautifulSoup(res.text, "html.parser")
            for a in soup.find_all('a', href=True):
                href = a['href']
                # Target legitimate job post detail pages
                if ("/job/" in href or "/jobs/" in href) and len(href) > 35:
                    if "freshersworld.com" in url:
                        full_url = href if href.startswith("http") else f"https://www.freshersworld.com{href}"
                    else:
                        domain = url.split('.in')[0] + '.in' if '.in' in url else url.split('.com')[0] + '.com'
                        full_url = f"{domain}{href}" if href.startswith("/") else href
                    
                    if full_url not in links:
                        links.append(full_url)
                    if len(links) >= limit: break
            if len(links) >= limit: break
        except Exception as e: print(f"[!] {url} failed: {e}")
    return links

def get_gulf_job_links(limit: int = 5) -> list:
    """Finds latest Middle East / Gulf Jobs."""
    links = []
    print("[DISCOVERY] Searching for Gulf Jobs (NaukriGulf, GulfTalent)...")
    sources = [
        "https://www.naukrigulf.com/jobs-in-middle-east",
        "https://www.naukrigulf.com/jobs-in-dubai",
        "https://www.gulftalent.com/jobs/search"
    ]
    for url in sources:
        try:
            res = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
            soup = BeautifulSoup(res.text, "html.parser")
            for a in soup.find_all('a', href=True):
                href = a['href']
                # Handle Naukrigulf and GulfTalent link styles
                if (("/jobs-in-" in href or "/job-vacancies-" in href) and len(href) > 30) or ("/jobs/" in href and "gulftalent" in url):
                    if "naukrigulf.com" in url:
                        full_url = href if href.startswith("http") else f"https://www.naukrigulf.com{href}"
                    elif "gulftalent.com" in url:
                        full_url = href if href.startswith("http") else f"https://www.gulftalent.com{href}"
                    else:
                        full_url = href
                        
                    if full_url not in links:
                        links.append(full_url)
                    if len(links) >= limit: break
        except: pass
    return links

def get_career_page_links(limit: int = 15) -> list:
    """
    Finds latest hiring on official company career pages.
    Since scraping individual custom SPA portals is fragile, we query LinkedIn Search 
    specifically for the top companies (TCS, Infosys, Wipro, Accenture, Amazon, Google, ICICI, HDFC, Axis).
    This returns their genuine job postings directly.
    """
    links = []
    companies = ["TCS", "Infosys", "Wipro", "Accenture", "Amazon", "Google", "ICICI Bank", "HDFC Bank", "Axis Bank"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    import random
    from urllib.parse import quote
    
    random.shuffle(companies)
    
    for comp in companies:
        if len(links) >= limit:
            break
        # Added f_TPR=r604800 to ensure jobs are from the last 7 days
        url = f"https://www.linkedin.com/jobs/search?keywords={quote(comp)}&location=India&f_TPR=r604800"
        print(f"[SCRAPER] Fetching career jobs for company '{comp}' (Last 7 Days)...")
        try:
            res = requests.get(url, headers=headers, timeout=15)
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                found = 0
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    if '/jobs/view/' in href:
                        clean_href = href.split('?')[0].strip()
                        if clean_href not in links:
                            links.append(clean_href)
                            found += 1
                            if len(links) >= limit:
                                break
                print(f"[SCRAPER] Found {found} new links for '{comp}'.")
            else:
                print(f"[SCRAPER] LinkedIn returned status code {res.status_code} for '{comp}'.")
        except Exception as e:
            print(f"[SCRAPER] LinkedIn career search error for '{comp}': {e}")
            
    # Fallback if nothing found
    if not links:
        links.append("https://www.tcs.com/careers/india")
        
    return links[:limit]

def get_linkedin_job_links(limit: int = 15) -> list:
    """
    Scrapes jobs from public LinkedIn Search based on broad keywords.
    Does not require login. Now filters strictly for the last 7 days.
    """
    links = []
    # Broadened keywords to cover all types of jobs (IT, BPO, Freshers, Admin, Sales, etc.)
    keywords = ["Fresher", "Chat Support", "Customer Service", "Data Entry", "Software", "Executive", "Manager", "HR", "Sales", "Accountant"]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    
    import random
    from urllib.parse import quote
    
    # Add top international locations
    locations = [
        "India", "United States", "United Kingdom", 
        "Canada", "Australia", "Germany", "France", "Netherlands"
    ]
    
    random.shuffle(keywords)
    
    for kw in keywords:
        if len(links) >= limit:
            break
        
        # Pick a random location for this keyword
        loc = random.choice(locations)
        
        # Added f_TPR=r604800 to strictly fetch jobs posted in the last 7 days
        url = f"https://www.linkedin.com/jobs/search?keywords={quote(kw)}&location={quote(loc)}&f_TPR=r604800"
        print(f"[SCRAPER] Fetching recent LinkedIn jobs for '{kw}' in {loc} (Last 7 Days)...")
        try:
            res = requests.get(url, headers=headers, timeout=15)
            if res.status_code == 200:
                soup = BeautifulSoup(res.text, 'html.parser')
                found = 0
                for a in soup.find_all('a', href=True):
                    href = a['href']
                    if '/jobs/view/' in href:
                        clean_href = href.split('?')[0].strip()
                        if clean_href not in links:
                            links.append(clean_href)
                            found += 1
                            if len(links) >= limit:
                                break
                print(f"[SCRAPER] Found {found} new links for '{kw}'.")
            else:
                print(f"[SCRAPER] LinkedIn returned status code {res.status_code} for '{kw}'.")
        except Exception as e:
            print(f"[SCRAPER] LinkedIn error for '{kw}': {e}")
            
    return links[:limit]

def get_parexel_job_links(limit: int = 15) -> list:
    """
    Scrapes jobs from https://jobs.parexel.com/en/search-jobs
    Paginates using ?p=1, ?p=2... until it collects enough unique job links up to limit.
    """
    links = []
    page = 1
    base_url = "https://jobs.parexel.com/en/search-jobs"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
    }
    while len(links) < limit:
        url = f"{base_url}?p={page}"
        print(f"[SCRAPER] Fetching Parexel page {page}: {url}...")
        try:
            res = requests.get(url, headers=headers, timeout=15)
            if res.status_code != 200:
                print(f"[SCRAPER] Parexel page {page} returned status {res.status_code}. Stopping.")
                break
            soup = BeautifulSoup(res.text, 'html.parser')
            found_on_page = 0
            for a in soup.find_all('a', href=True):
                href = a['href']
                if '/job/' in href or '/jobs/' in href:
                    if href.startswith('/'):
                        from urllib.parse import urljoin
                        full_url = urljoin("https://jobs.parexel.com", href)
                    else:
                        full_url = href
                    
                    if '/job/' in full_url and full_url not in links:
                        links.append(full_url)
                        found_on_page += 1
                        if len(links) >= limit:
                            break
            if found_on_page == 0:
                print(f"[SCRAPER] No new jobs found on page {page}. Stopping.")
                break
            page += 1
        except Exception as e:
            print(f"[SCRAPER] Error fetching Parexel page {page}: {e}")
            break
    return links


# ══════════════════════════════════════════════════════════════════
#  GOVT JOB UPDATES: Admit Card, Results, Answer Key, Syllabus
#  Scraped from SarkariResult (homepage sections) + FreeJobAlert
# ══════════════════════════════════════════════════════════════════

def _sarkari_section_links(section_keyword: str, limit: int = 10) -> list:
    """
    Scrapes links from a specific section (Result/Admit Card/Answer Key/Syllabus)
    on sarkariresult.com homepage. Each section is identified by a <span> header.
    """
    links = []
    try:
        url = "https://www.sarkariresult.com/"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        res = requests.get(url, headers=headers, timeout=15)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        # Find the section header span
        target_span = None
        for span in soup.find_all("span"):
            if span.get_text(strip=True).lower() == section_keyword.lower():
                target_span = span
                break

        if not target_span:
            print(f"[SCRAPER] Section '{section_keyword}' not found on SarkariResult.")
            return links

        # Walk up to the parent container and collect links
        section = target_span.find_parent("div") or target_span.find_parent("td")
        if not section:
            section = target_span.parent

        import datetime
        current_year = str(datetime.datetime.now().year)

        # Listing pages to skip (these are index pages, not individual posts)
        _SKIP_LISTING = [
            "/admitcard/", "/result/", "/answerkey/", "/syllabus/",
            "/latestjob/", "/admit-card/", "/answer-key/"
        ]

        for a in section.find_all("a", href=True) if section else []:
            href = a["href"]
            # Accept links that look like individual job pages (not listing pages)
            if len(href) > 20:
                full_url = href if href.startswith("http") else f"https://www.sarkariresult.com{href}" if href.startswith("/") else f"https://www.sarkariresult.com/{href}"
                # Skip listing/index pages
                if any(full_url.rstrip("/").endswith(skip.rstrip("/")) for skip in _SKIP_LISTING):
                    continue
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit:
                    break
    except Exception as e:
        print(f"[SCRAPER] SarkariResult {section_keyword} failed: {e}")
    return links


def _fja_section_links(section_path: str, limit: int = 10) -> list:
    """
    Scrapes links from a specific FreeJobAlert section page.
    e.g. /admit-card/, /answer-key/
    """
    links = []
    try:
        url = f"https://www.freejobalert.com/{section_path}/"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        res = requests.get(url, headers=headers, timeout=15)
        soup = BeautifulSoup(res.text, "html.parser")

        import datetime
        current_year = str(datetime.datetime.now().year)

        for a in soup.find_all("a", href=True):
            href = a["href"]
            text = a.get_text(strip=True).lower()
            # Only current year links with meaningful length
            if current_year in href and len(href) > 30:
                full_url = href if href.startswith("http") else f"https://www.freejobalert.com{href}" if href.startswith("/") else f"https://www.freejobalert.com/{href}"
                if full_url not in links:
                    links.append(full_url)
                if len(links) >= limit:
                    break
    except Exception as e:
        print(f"[SCRAPER] FreeJobAlert {section_path} failed: {e}")
    return links


def get_admit_card_links(limit: int = 10) -> list:
    """Scrapes latest Admit Card links from SarkariResult + FreeJobAlert."""
    links = []
    print(">>> Searching Admit Card links (SarkariResult)...", flush=True)
    links.extend(_sarkari_section_links("Admit Card", limit=limit))
    if len(links) < limit:
        print(">>> Searching Admit Card links (FreeJobAlert)...", flush=True)
        links.extend(_fja_section_links("admit-card", limit=limit - len(links)))
    return list(dict.fromkeys(links))[:limit]


def get_result_links(limit: int = 10) -> list:
    """Scrapes latest Result links from SarkariResult + FreeJobAlert."""
    links = []
    print(">>> Searching Result links (SarkariResult)...", flush=True)
    links.extend(_sarkari_section_links("Result", limit=limit))
    # FreeJobAlert /result/ returns 404, so we search from homepage
    if len(links) < limit:
        print(">>> Searching Result links (FreeJobAlert)...", flush=True)
        try:
            url = "https://www.freejobalert.com/"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            res = requests.get(url, headers=headers, timeout=15)
            soup = BeautifulSoup(res.text, "html.parser")
            import datetime
            current_year = str(datetime.datetime.now().year)
            for a in soup.find_all("a", href=True):
                href = a["href"]
                text = a.get_text(strip=True).lower()
                if current_year in href and ("result" in text or "result" in href.lower()) and len(href) > 30:
                    full_url = href if href.startswith("http") else f"https://www.freejobalert.com{href}"
                    if full_url not in links:
                        links.append(full_url)
                    if len(links) >= limit:
                        break
        except Exception as e:
            print(f"[SCRAPER] FreeJobAlert results failed: {e}")
    return list(dict.fromkeys(links))[:limit]


def get_answer_key_links(limit: int = 10) -> list:
    """Scrapes latest Answer Key links from SarkariResult + FreeJobAlert."""
    links = []
    print(">>> Searching Answer Key links (SarkariResult)...", flush=True)
    links.extend(_sarkari_section_links("Answer Key", limit=limit))
    if len(links) < limit:
        print(">>> Searching Answer Key links (FreeJobAlert)...", flush=True)
        links.extend(_fja_section_links("answer-key", limit=limit - len(links)))
    return list(dict.fromkeys(links))[:limit]


def get_syllabus_links(limit: int = 10) -> list:
    """Scrapes latest Syllabus links from SarkariResult + FreeJobAlert."""
    links = []
    print(">>> Searching Syllabus links (SarkariResult)...", flush=True)
    links.extend(_sarkari_section_links("Syllabus", limit=limit))
    # FreeJobAlert syllabus-exam-pattern returns 404, search from homepage
    if len(links) < limit:
        print(">>> Searching Syllabus links (FreeJobAlert)...", flush=True)
        try:
            url = "https://www.freejobalert.com/"
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
            res = requests.get(url, headers=headers, timeout=15)
            soup = BeautifulSoup(res.text, "html.parser")
            import datetime
            current_year = str(datetime.datetime.now().year)
            for a in soup.find_all("a", href=True):
                href = a["href"]
                text = a.get_text(strip=True).lower()
                if current_year in href and ("syllabus" in text or "exam pattern" in text) and len(href) > 30:
                    full_url = href if href.startswith("http") else f"https://www.freejobalert.com{href}"
                    if full_url not in links:
                        links.append(full_url)
                    if len(links) >= limit:
                        break
        except Exception as e:
            print(f"[SCRAPER] FreeJobAlert syllabus failed: {e}")
    return list(dict.fromkeys(links))[:limit]
