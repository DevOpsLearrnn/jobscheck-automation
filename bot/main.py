import os
import sys
import time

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

from src.scraper import scrape_url
from src.ai_processor import ai_extract_job_data, generate_html_from_template
from src.wp_publisher import check_duplicate_post, post_to_wordpress, upload_media
from src.pdf_handler import process_pdf_link
from src.utils.normalize_job_data import sanitize_apply_link, is_bad_apply_link, normalize_job_data
from src.post_validator import validate_post   # ✅ QC before publish

def load_visited():
    if os.path.exists("visited_urls.txt"):
        with open("visited_urls.txt", "r") as f:
            return set(f.read().splitlines())
    return set()

def save_visited(url):
    with open("visited_urls.txt", "a") as f:
        f.write(url + "\n")

def load_visited_updates():
    if os.path.exists("visited_updates.txt"):
        with open("visited_updates.txt", "r") as f:
            return set(f.read().splitlines())
    return set()

def save_visited_update(url, content_hash):
    with open("visited_updates.txt", "a") as f:
        f.write(f"{url}|{content_hash}\n")

BLOCK_LIST = [
    "freshersworld.com", "naukri.com", "indeed.com", "shine.com", 
    "foundit.in", "monsterindia.com", "timesjobs.com", "glassdoor.com", 
    "sarkariresult.com", "freejobalert.com", "rojgarresult.com"
]

def is_blocked_link(url, is_private=False):
    if not url or url == "Not Mentioned":
        return False
    from urllib.parse import urlparse
    domain = urlparse(url).netloc.lower()
    
    # LinkedIn Exception
    if "linkedin.com" in domain:
        return False
        
    for blocked in BLOCK_LIST:
        if blocked in domain:
            return True
    return False

import hashlib

def cleanup_old_shorts():
    import os, time
    shorts_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shorts")
    if not os.path.exists(shorts_dir):
        return
    
    # 3 days = 3 * 24 * 60 * 60 seconds
    three_days_ago = time.time() - (3 * 24 * 60 * 60)
    deleted_count = 0
    for filename in os.listdir(shorts_dir):
        filepath = os.path.join(shorts_dir, filename)
        if os.path.isfile(filepath):
            if os.path.getmtime(filepath) < three_days_ago:
                try:
                    os.remove(filepath)
                    deleted_count += 1
                except:
                    pass
    if deleted_count > 0:
        print(f"[CLEANUP] Deleted {deleted_count} old video/GIF files from shorts/ (older than 3 days).")

def process_links(links_to_try, limit=None, is_update_mode=False):
    cleanup_old_shorts()
    visited = load_visited()
    visited_updates = load_visited_updates() if is_update_mode else set()
    posted_count = 0
    
    if not links_to_try:
        print("[X] No links provided to process. Exiting.")
        return
        
    for link in links_to_try:
        if limit is not None and posted_count >= limit:
            print(f"\n[LIMIT] Reached posting limit of {limit} jobs. Exiting run.")
            break
            
        if not is_update_mode and link in visited:
            print(f"[INFO] Skipping: URL already processed: {link[:50]}...")
            continue
            
            
        print(f"\n======================================")
        print(f"[LINK] TARGET LINK: {link}")
        print(f"======================================")

        # 🛡️ PRE-FILTER 1: URL Blacklist & Year Check
        import datetime
        current_year = str(datetime.datetime.now().year) # "2026"
        
        blacklist = [
            "youtube.com", "facebook.com", "twitter.com", "instagram.com",
            "x.com/", "tiktok.com", "snapchat.com", "pinterest.com",
            "news/insight", "video", "sports", "/entertainment/", "google.com/alerts"
        ]
        if any(b in link.lower() for b in blacklist):
            print("[SKIP] URL blocked by Blacklist (News/Social/Alerts).")
            save_visited(link)
            visited.add(link)
            continue
            
        # STRICT YEAR FILTER: Skip old historical links (like 2023, 2022)
        # We only prioritize links that contain the current year
        if "202" in link and current_year not in link:
             print(f"[SKIP] Old Post detected in URL (Not {current_year}). Skipping.")
             save_visited(link)
             visited.add(link)
             continue

        
        # STEP 2: Scrape content
        print("[WEB] Scraping website data...")
        text_content = scrape_url(link)
        if len(text_content) < 150: 
            print("[SKIP] Content too short or blocked. Likely a non-job page.")
            if not is_update_mode:
                save_visited(link)
                visited.add(link)
            continue
            
        content_hash = hashlib.md5(text_content.encode('utf-8', errors='ignore')).hexdigest()
        if is_update_mode:
            cache_key = f"{link}|{content_hash}"
            if cache_key in visited_updates:
                print(f"[INFO] Skipping: Update already processed for this content hash: {link[:50]}...")
                continue
            
        # Expiry Check (Closed or old posts based on page text indicators)
        text_lower = text_content.lower()
        closed_indicators = [
            "no longer accepting applications",
            "this job has expired",
            "this position is closed",
            "no longer active",
            "job is closed",
            "recruitment closed",
            "application closed",
            "vacancy closed",
            "posting has expired"
        ]
        old_indicators = [
            "posted 30+ days ago",
            "posted over 30 days ago",
            "posted 1 month ago",
            "posted 2 months ago",
            "posted 3 months ago",
            "posted 1 year ago",
            # LinkedIn — anything beyond 7 days
            "posted 8 days ago",
            "posted 9 days ago",
            "posted 10 days ago",
            "posted 11 days ago",
            "posted 12 days ago",
            "posted 13 days ago",
            "posted 14 days ago",
            "posted 2 weeks ago",
            "posted 3 weeks ago",
            "posted 4 weeks ago",
        ]
        
        if any(ind in text_lower for ind in closed_indicators):
            print(f"[SKIP] Job is closed/inactive based on content indicators. Skipping.")
            if not is_update_mode:
                save_visited(link)
                visited.add(link)
            continue
            
        if any(ind in text_lower for ind in old_indicators):
            print(f"[SKIP] Job is too old (posted 30+ days ago). Skipping.")
            save_visited(link)
            visited.add(link)
            continue
            
        # PRE-FILTER 2: Keyword Density Check
        # LinkedIn Gulf job pages often show minimal content (login wall), so
        # we lower the threshold to 1 marker for LinkedIn /jobs/view/ URLs.
        quality_keywords = [
            # Standard India job markers
            "notification", "apply online", "application fee", "eligibility",
            "vacancy", "qualification", "last date", "selection process",
            "official website", "experience", "hiring", "skills",
            # Gulf / overseas markers
            "remote", "visa", "gulf", "salary", "dubai", "abu dhabi",
            "riyadh", "doha", "muscat", "kuwait", "bahrain", "oman",
            "uae", "saudi", "gcc", "sponsor", "benefit", "requirement",
            "apply", "position", "opening", "role", "join", "opportunity"
        ]
        found_keywords = [k for k in quality_keywords if k in text_content.lower()]

        is_linkedin_gulf = "linkedin.com/jobs/view" in link.lower()
        required_markers = 1 if is_linkedin_gulf else 2

        if len(found_keywords) < required_markers:
            print(f"[SKIP] Not enough Job Markers found (Found: {', '.join(found_keywords)}). Likely fake/news.")
            save_visited(link)
            visited.add(link)
            continue

        # STEP 3: AI Extraction
        print(f"[AI] Processing with AI (Found Quality Markers: {len(found_keywords)})...")
        job_data_json = ai_extract_job_data(text_content, link)
        
        if job_data_json.get("RATE_LIMIT"):
            print("[CRITICAL] Gemini Free Tier Quota Exceeded!")
            print("Waiting 60 seconds before stopping...")
            time.sleep(60)
            break
            
        if not job_data_json or job_data_json.get("JOB_TITLE") == "Not Mentioned":
            print("[X] AI failed to extract valid Job Data. Skipping.")
            save_visited(link)
            visited.add(link)
            continue

        # Determine source name and normalize job data (maps WFH, Part-time, Gulf flags)
        from urllib.parse import urlparse
        domain = urlparse(link).netloc.lower()
        src_name = "Company Career Page"
        if "linkedin.com" in domain:
            src_name = "LinkedIn"
        elif "parexel.com" in domain:
            src_name = "Parexel"
        elif "sarkariresult" in domain:
            src_name = "Sarkari Result"
        elif "freejobalert" in domain:
            src_name = "FreeJobAlert"
        elif "rojgarresult" in domain:
            src_name = "Rojgar Result"

        job_data_json = normalize_job_data(job_data_json, source_tier=3, source_name=src_name, source_url=link)
            
        # Standardize and auto-detect IS_PRIVATE / IS_GULF status
        link_lower = link.lower()
        private_domains = [
            "parexel.com", "freshersworld.com", "foundit.in", "linkedin.com",
            "tcs.com", "infosys.com", "wipro.com",
            "google.com", "microsoft.com", "amazon.jobs", "amazon.in",
            "bayt.com", "gulftalent.com", "naukrigulf.com", "arabjobs.com",
            "aramco.com", "emiratesgroupcareers.com", "careers.qatarairways.com",
            "adnoc.ae", "neom.com",
            "greenhouse.io", "lever.co", "ashbyhq.com", "smartrecruiters.com",
            "myworkdayjobs.com", "remoteok.com", "careers.airbnb.com",
            "stripe.com/jobs", "gh_jid="
        ]
        gulf_domains = [
            "naukrigulf.com", "gulftalent.com", "bayt.com", "arabjobs.com",
            "gulfcareers.com", "aramco.com", "emiratesgroupcareers.com",
            "careers.qatarairways.com", "adnoc.ae", "neom.com",
            "kuwaitjobshere.com",   # Direct Gulf job board for Kuwait
        ]
        wfh_domains = ["remote.co", "weworkremotely.com", "remoteok.com"]
        
        if any(dom in link_lower for dom in private_domains):
            job_data_json["IS_PRIVATE"] = "True"
        if any(dom in link_lower for dom in gulf_domains):
            job_data_json["IS_GULF"] = "True"
            job_data_json["IS_PRIVATE"] = "True"
        if any(dom in link_lower for dom in wfh_domains):
            job_data_json["IS_WFH"] = "True"

        # Normalize flags to clean string representation
        for key in ["IS_PRIVATE", "IS_GULF"]:
            val = str(job_data_json.get(key, "False")).strip().lower()
            job_data_json[key] = "True" if val in ["true", "1", "yes"] else "False"
            
        job_title = job_data_json.get("JOB_TITLE", "Untitled Job").strip()
        job_year = str(job_data_json.get("RECRUITMENT_YEAR", ""))
        
        # LOG PREFIX HELPER
        def log(msg):
            print(f"[{job_title[:25]}...] {msg}", flush=True)

        log(f"Extracted Job: {job_title} ({job_year})")

        # 🛡️ STRICT YEAR CROSS-CHECK
        # If the AI finds an old year in the content, skip it
        if job_year != "Not Mentioned" and current_year not in job_year:
             print(f"[SKIP] AI detected old year inside content: {job_year}. Skipping.")
             save_visited(link)
             visited.add(link)
             continue

        
        # STEP 4: Duplicate Check
        print("[SEARCH] Checking WordPress for duplicates...")
        if check_duplicate_post(job_title, job_data_json):
            print("[!] Skipping: A post with this data already exists.")
            save_visited(link)
            visited.add(link)
            continue

        # STEP 4.5: Expiry Guard (Skip if recruitment is expired)
        last_date_str = job_data_json.get("LAST_DATE", "Not Mentioned")
        post_type = job_data_json.get("POST_TYPE", "RECRUITMENT")
        
        if post_type == "RECRUITMENT" and last_date_str != "Not Mentioned":
            try:
                from datetime import datetime
                import re
                # Try to find a date pattern in the string (DD-MM-YYYY or DD/MM/YYYY)
                match = re.search(r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})', last_date_str)
                if match:
                    d, m, y = map(int, match.groups())
                    expiry_date = datetime(y, m, d)
                    if expiry_date < datetime.now().replace(hour=0, minute=0, second=0, microsecond=0):
                        print(f"[!] Skipping: Recruitment expired on {last_date_str}")
                        save_visited(link)
                        visited.add(link)
                        continue
            except Exception as e:
                print(f"[WARN] Date parsing failed for '{last_date_str}': {e}")
            
        # STEP 5: PDF Link Re-hosting & apply-link sanitization
        WP_URL = os.getenv("WP_URL", "").rstrip("/")
        job_data_json = process_pdf_link(job_data_json, WP_URL)

        # Apply-link sanitation via shared utility (handles all login walls)
        apply_link = job_data_json.get("APPLY_ONLINE_LINK", "")
        apply_link = sanitize_apply_link(apply_link, link)
        if not apply_link:
            print(f"[LINK] No direct apply link available. Using public job URL: {link}")
            apply_link = link
        job_data_json["APPLY_ONLINE_LINK"] = apply_link
            
        # 🛡️ LINK GUARD: Filter out Job Board links for Private Jobs
        is_private = str(job_data_json.get("IS_PRIVATE", "False")).lower() == "true"
        if is_private and is_blocked_link(apply_link, is_private):
            print(f"[SKIP] Post uses a blocked 3rd-party job board link: {apply_link}")
            if not is_update_mode:
                save_visited(link)
                visited.add(link)
            continue

        # STEP 5.5: Update Categories for Template (Pill Display)
        from src.category_mapper import get_categories
        edu_qual   = job_data_json.get("EDUCATIONAL_QUALIFICATION", "")
        job_type   = job_data_json.get("JOB_TYPE", "")
        is_private = str(job_data_json.get("IS_PRIVATE", "False")).lower() == "true"
        is_gulf    = str(job_data_json.get("IS_GULF", "False")).lower() == "true"
        is_wfh     = str(job_data_json.get("IS_WFH", "False")).lower() == "true"
        is_part_time = str(job_data_json.get("IS_PART_TIME", "False")).lower() == "true"
        post_type  = job_data_json.get("POST_TYPE", "RECRUITMENT")
        cat_list   = get_categories(
            edu_qual, job_title, job_type,
            is_private=is_private, is_gulf=is_gulf,
            post_type=post_type,
            is_wfh=is_wfh, is_part_time=is_part_time
        )
        job_data_json["JOB_CATEGORY"] = ", ".join(cat_list)

        # SOURCE_CREDIT — shown in footer of posts
        source_name = job_data_json.get("source_name", "")
        job_data_json["SOURCE_CREDIT"] = (
            f'<p style="font-size:12px;color:#888;">Source: {source_name}</p>'
            if source_name else ""
        )

        # ── STEP 5.7: Fetch Company Logo (Clearbit → Google Favicon) ──
        logo_local = None
        logo_media_url = ""
        logo_media_id = None
        company_name_for_logo = (
            job_data_json.get("COMPANY_NAME") or
            job_data_json.get("ORGANIZATION_BOARD") or ""
        ).strip()
        if company_name_for_logo and company_name_for_logo.lower() not in ("not mentioned", ""):
            try:
                from src.utils.normalize_job_data import fetch_logo_clearbit
                logo_local = fetch_logo_clearbit(
                    company_name_for_logo,
                    job_data_json.get("APPLY_ONLINE_LINK", "")
                )
                if logo_local and os.path.exists(logo_local):
                    print(f"[LOGO] Uploading logo for {company_name_for_logo}...")
                    logo_media_id = upload_media(logo_local)
                    if logo_media_id:
                        # Get the uploaded URL from WP
                        try:
                            wp_url   = os.getenv("WP_URL", "").rstrip("/")
                            wp_user  = os.getenv("WP_USERNAME", "")
                            wp_pass  = os.getenv("WP_APP_PASSWORD", "")
                            import requests as _req
                            _r = _req.get(
                                f"{wp_url}/wp-json/wp/v2/media/{logo_media_id}",
                                auth=(wp_user, wp_pass), timeout=10
                            )
                            if _r.status_code == 200:
                                logo_media_url = _r.json().get("source_url", "")
                                print(f"[LOGO] ✅ WP URL: {logo_media_url}")
                        except Exception as e:
                            print(f"[LOGO] Failed to get WP media URL: {e}")
            except Exception as e:
                print(f"[LOGO] Logo fetch/upload error: {e}")
        job_data_json["COMPANY_LOGO_URL"] = logo_media_url

        # STEP 6: Generate HTML (Dynamic Template based on IS_GULF / IS_PRIVATE)
        project_root = os.path.dirname(os.path.abspath(__file__))
        if is_private:
            t_path = os.path.join(project_root, "private_template.html")
        else:
            t_path = os.path.join(project_root, "master_premium_v3.html")
        final_html = generate_html_from_template(job_data_json, template_path=t_path)


        # STEP 7: Structure Verification LOG
        faq_count = len(job_data_json.get("RAW_FAQ_LIST", []))
        has_h3 = "<h3>" in (final_html or "")
        log(f"✅ Structure Check: FAQ({faq_count} items), Prep({'Structured' if has_h3 else 'Plain Text'})")

        if not final_html:
            log("[X] HTML Generation failed.")
            continue
    
        media_id = None
        banner_file = None
        is_corporate_or_gulf = is_private or is_gulf
        try:
            from src.banner_gen import create_job_banner
            banner_path = f"banner_{int(time.time())}.webp"
            vacancies = job_data_json.get("TOTAL_POST", "")
            
            if is_corporate_or_gulf:
                comp_name = job_data_json.get("COMPANY_NAME") or job_data_json.get("ORGANIZATION_BOARD") or ""
                banner_file = create_job_banner(job_title, banner_path, logo_path=logo_local, vacancies=vacancies, company_name=comp_name)
            else:
                banner_file = create_job_banner(job_title, banner_path, vacancies=vacancies)
            
            if banner_file and os.path.exists(banner_file):
                print("[UPLOAD] Uploading Banner...")
                media_id = upload_media(banner_file)
        except Exception as e:
            print(f"[!] Banner generation failed: {e}")
            media_id = None

        # ── STEP 7.5: Quality Control — Validate before publishing ──
        print("[QC] Running quality checks...")
        qc_passed, qc_issues = validate_post(job_data_json, source_url=link)

        if not qc_passed:
            print(f"[QC] ❌ BLOCKED from publishing — {len(qc_issues)} issue(s) found.")
            for issue in qc_issues:
                print(f"     {issue}")
            if banner_file and os.path.exists(banner_file):
                try: os.remove(banner_file)
                except: pass
            save_visited(link)
            visited.add(link)
            continue

        print("[QC] ✅ All checks passed — proceeding to publish...")

        # STEP 8: Publish to WordPress (AUTO-PUBLISH — no draft review needed)
        print("[POST] Publishing to WordPress...")

        categories = cat_list
        print(f"[CATS] Assigning categories: {categories}")

        tags_raw = job_data_json.get("SEO_TAGS", "")
        if isinstance(tags_raw, list):
            seo_tags = [str(t).strip() for t in tags_raw]
        elif isinstance(tags_raw, str) and tags_raw and tags_raw != "Not Mentioned":
            seo_tags = [t.strip() for t in tags_raw.split(",")]
        else:
            seo_tags = []

        result = post_to_wordpress(
            title=job_title,
            html_content=final_html,
            status="publish",          # ✅ Auto-publish (not draft)
            category_names=categories,
            tags_list=seo_tags,
            featured_media_id=media_id,
            company_logo_url=logo_media_url,
            job_vacancies=str(job_data_json.get("TOTAL_POST", ""))
        )

        save_visited(link)
        visited.add(link)

        if "link" in result:
            posted_count += 1
            post_url = result['link']
            print(f"")
            print(f"┌─────────────────────────────────────────────────────")
            print(f"│ ✅ PUBLISHED SUCCESSFULLY!")
            print(f"│ 📌 Title   : {job_title}")
            print(f"│ 🔗 Link    : {post_url}")
            print(f"│ 📁 Cats    : {', '.join(categories[:3])}")
            print(f"│ 🏷️  Tags    : {', '.join(seo_tags[:3])}")
            print(f"│ 🔍 Apply   : {job_data_json.get('APPLY_ONLINE_LINK', 'N/A')[:60]}")
            print(f"└─────────────────────────────────────────────────────")
            print(f"")

            # Generate Animated Shorts GIF (crash-safe)
            gif_path = None
            try:
                from src.shorts_gen import create_animated_short
                gif_path = create_animated_short(job_data_json)
                if gif_path:
                    print(f"[SHORTS] GIF saved -> {gif_path}")
            except Exception as se:
                print(f"[SHORTS] Skipped: {se}")

            # Publish to Social Platforms (Facebook, Instagram, etc.)
            try:
                from src.social_publisher import publish_to_social_platforms
                publish_to_social_platforms(job_data_json, post_url, banner_path=banner_file, gif_path=gif_path)
            except Exception as spe:
                print(f"[SOCIAL] Posting skipped due to error: {spe}")

            # Clean up temporary banner file
            if banner_file and os.path.exists(banner_file):
                try: os.remove(banner_file)
                except: pass

            print("Waiting 30s (Free Tier Safety)...")
            time.sleep(30)
        else:
            if banner_file and os.path.exists(banner_file):
                try: os.remove(banner_file)
                except: pass
            print("[X] Failed to publish. WordPress Error:")
            print(f"    {result}")


if __name__ == "__main__":
    print("Run run_email.py or run_competitor.py instead.")
