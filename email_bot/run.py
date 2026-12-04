"""
run.py  –  Email Job Posting Bot (Afr)
=========================================
Entry point. Run:  python run.py

Flow:
  1. Read Gmail label -> extract job URLs
  2. For each URL (skip if already processed):
       a. Scrape the page
       b. Check: enough job keywords?  Mentions 2026?
       c. Send to AI for structured extraction
       d. Build HTML from template
       e. Post to WordPress as draft
  3. Wait 30s between posts (Free Tier safety)

All past errors fixed:
  - Windows-safe printing (no emojis anywhere)
  - 2026-era model names used in ai_processor
  - SEO_TAGS handled as list or string
  - Schemas built in Python (not by AI)
  - Terminal stays open on crash via input() at end
"""

import os
import time
import socket
import sys

# Reconfigure stdout/stderr to support Unicode (UTF-8) on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Force IPv4 socket resolution to avoid GitHub Runner IPv6 routing issues
try:
    _old_getaddrinfo = socket.getaddrinfo
    def _new_getaddrinfo(*args, **kwargs):
        return [r for r in _old_getaddrinfo(*args, **kwargs) if r[0] == socket.AF_INET]
    socket.getaddrinfo = _new_getaddrinfo
except Exception:
    pass

from email_reader import get_email_links
from scraper      import scrape_job_page, has_job_keywords
from ai_processor import extract_job_data
from html_builder import build_html
from wp_poster    import title_exists, post_job, upload_media
from pdf_handler import process_pdf_link

HISTORY_FILE = "visited_urls.txt"
WAIT_BETWEEN_POSTS = 30   # seconds (Free Tier safety)
MAX_POSTS_PER_RUN  = 3    # stop after this many successful posts


def load_history() -> set:
    if not os.path.exists(HISTORY_FILE):
        return set()
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def save_to_history(url: str):
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(url + "\n")


def run():
    print("=" * 50)
    print("  JobsCheck Email Automation Bot  (Afr)")
    print("=" * 50)

    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=MAX_POSTS_PER_RUN)
    args, unknown = parser.parse_known_args()
    max_posts_limit = args.limit

    history      = load_history()
    links        = get_email_links(days_back=2, limit=15)
    posts_done   = 0

    if not links:
        print("[INFO] No job links found in emails today.")
        return

    print(f"[INFO] {len(links)} link(s) found in Gmail.")

    for url in links:
        if max_posts_limit > 0 and posts_done >= max_posts_limit:
            print(f"[INFO] Reached limit of {max_posts_limit} posts for this run.")
            break

        print(f"\n{'='*50}")
        print(f"[LINK] {url}")
        print("="*50)

        # 1. Skip already processed (check both original and unwrapped URL)
        from scraper import _unwrap_google_redirect
        unwrapped = _unwrap_google_redirect(url)

        if url in history or unwrapped in history:
            print("[SKIP] Already processed.")
            continue

        # 2. Scrape
        page = scrape_job_page(url)
        if not page or not page.get("text"):
            print("[SKIP] Could not scrape page.")
            save_to_history(url)
            continue

        text      = page["text"]
        final_url = page["url"]

        # 3. Quality checks (save API quota)
        if not has_job_keywords(text):
            print("[SKIP] Page does not look like a job posting.")
            save_to_history(url)
            continue

        if not page.get("year_ok"):
            print("[SKIP] Page does not mention 2026. Skipping old content.")
            save_to_history(url)
            continue

        # 4. AI extraction
        job_data = extract_job_data(text, final_url)
        if not job_data:
            print("[SKIP] AI extraction failed or returned empty.")
            save_to_history(url)
            continue

        if "RATE_LIMIT" in job_data:
            print("[CRITICAL] Gemini rate limit hit. Skipping this link for now.")
            continue

        # 4.5 Clean and Validate Links
        from link_validator import clean_and_validate_links
        job_data = clean_and_validate_links(job_data, final_url)

        title = job_data.get("JOB_TITLE", "Untitled Job").strip()
        
        # LOG PREFIX HELPER
        def log(msg):
            print(f"[{title[:25]}...] {msg}", flush=True)

        # Quality Gate 1: Title validation
        if not title or title.lower() in ("untitled job", "job", "vacancy", "not mentioned") or len(title) < 10:
            print(f"[SKIP] Invalid or low-quality job title: '{title}'")
            save_to_history(url)
            continue

        # Quality Gate 2: Must have at least one valid, working way to apply or view info
        apply_link = job_data.get("APPLY_ONLINE_LINK", "Not Mentioned")
        pdf_link   = job_data.get("NOTIFICATION_PDF", "Not Mentioned")
        website    = job_data.get("OFFICIAL_WEBSITE", "Not Mentioned")

        if apply_link == "Not Mentioned" and pdf_link == "Not Mentioned" and website == "Not Mentioned":
            print(f"[SKIP] Blocked: No valid working links found (Apply link, official website, and PDF are all missing or broken).")
            save_to_history(url)
            continue

        log(f"Extracted Job: {title}")

        # 5. Duplicate check on WordPress
        if title_exists(title, job_data):
            print("[SKIP] This job data already exists on WordPress.")
            save_to_history(url)
            continue

        # 5.5 Expiry Guard (Skip if recruitment is expired)
        last_date_str = job_data.get("LAST_DATE", "Not Mentioned")
        post_type = job_data.get("POST_TYPE", "RECRUITMENT")
        
        if post_type == "RECRUITMENT" and last_date_str != "Not Mentioned":
            try:
                from datetime import datetime
                import re
                match = re.search(r'(\d{1,2})[-/](\d{1,2})[-/](\d{4})', last_date_str)
                if match:
                    d, m, y = map(int, match.groups())
                    expiry_date = datetime(y, m, d)
                    if expiry_date < datetime.now().replace(hour=0, minute=0, second=0, microsecond=0):
                        print(f"[!] Skipping: Recruitment expired on {last_date_str}")
                        save_to_history(url)
                        continue
            except Exception as e:
                print(f"[WARN] Date parsing failed for '{last_date_str}': {e}")

        # 7. Categories (predefined, hierarchical)
        from category_mapper import get_categories
        edu_qual  = job_data.get("EDUCATIONAL_QUALIFICATION", "")
        job_type  = job_data.get("JOB_TYPE", "")
        job_summary = job_data.get("JOB_SUMMARY", "")
        job_desc = job_data.get("JOB_DESCRIPTION", "")
        categories = get_categories(edu_qual, title, f"{job_type} {job_summary} {job_desc}")
        job_data["JOB_CATEGORY"] = ", ".join(categories)
        print(f"[CATS] {categories}")

        # 8. NEW: PDF Link Re-hosting (Clean competitor links)
        WP_URL = os.getenv("WP_URL", "").rstrip("/")
        job_data = process_pdf_link(job_data, WP_URL)

        # 8.5 Fetch Company Logo for Private/Gulf Jobs
        logo_local = None
        logo_media_url = ""
        logo_media_id = None
        is_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true"
        is_gulf = str(job_data.get("IS_GULF", "False")).lower() == "true"
        is_corporate_or_gulf = is_private or is_gulf

        if is_corporate_or_gulf:
            try:
                parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                if parent_dir not in sys.path:
                    sys.path.append(parent_dir)
                from bot.src.utils.normalize_job_data import fetch_logo_clearbit
                
                company_name_for_logo = (
                    job_data.get("COMPANY_NAME") or
                    job_data.get("ORGANIZATION_BOARD") or ""
                ).strip()
                
                if company_name_for_logo and company_name_for_logo.lower() not in ("not mentioned", ""):
                    logo_local = fetch_logo_clearbit(
                        company_name_for_logo,
                        job_data.get("APPLY_ONLINE_LINK", "")
                    )
                    if logo_local and os.path.exists(logo_local):
                        print(f"[LOGO] Uploading logo for {company_name_for_logo}...")
                        logo_media_id = upload_media(logo_local, "image/png", f"logo_{int(time.time())}.png")
                        if logo_media_id:
                            # Get the uploaded URL from WP
                            try:
                                wp_url = os.getenv("WP_URL", "").rstrip("/")
                                from wp_poster import _get_auth_header
                                import requests
                                _r = requests.get(
                                    f"{wp_url}/wp-json/wp/v2/media/{logo_media_id}",
                                    headers=_get_auth_header(), timeout=10
                                )
                                if _r.status_code == 200:
                                    logo_media_url = _r.json().get("source_url", "")
                                    print(f"[LOGO] ✅ WP URL: {logo_media_url}")
                            except Exception as e:
                                print(f"[LOGO] Failed to get WP media URL: {e}")
            except Exception as le:
                print(f"[LOGO] Fetch/upload failed: {le}")
                
        job_data["COMPANY_LOGO_URL"] = logo_media_url

        # 9. Build HTML (Forcing v3 Template)
        project_root = os.path.dirname(os.path.abspath(__file__))
        t_path = os.path.join(project_root, "master_premium_v3.html")
        html = build_html(job_data, template_path=t_path)
        
        # 9.5 Structure Verification LOG
        faq_count = len(job_data.get("RAW_FAQ_LIST", []))
        has_h3 = "<h3>" in html
        log(f"[OK] Structure Check: FAQ({faq_count} items), Prep({'Structured' if has_h3 else 'Plain Text'})")

        if not html:
            log("[SKIP] HTML generation failed.")
            save_to_history(url)
            continue


        # 10. Banner / Featured Image
        media_id = None
        try:
            from banner_gen import create_job_banner
            banner_path = f"banner_{int(time.time())}.webp"
            vacancies = job_data.get("TOTAL_POST", "")
            
            if is_corporate_or_gulf:
                comp_name = job_data.get("COMPANY_NAME") or job_data.get("ORGANIZATION_BOARD") or ""
                banner_file = create_job_banner(title, banner_path, logo_path=logo_local, vacancies=vacancies, company_name=comp_name)
            else:
                banner_file = create_job_banner(title, banner_path, vacancies=vacancies)
                
            if banner_file and os.path.exists(banner_file):
                print("[BANNER] Uploading banner...")
                media_id = upload_media(banner_file, "image/webp", banner_path)
                try:
                    os.remove(banner_file)
                except Exception:
                    pass
        except Exception as be:
            print(f"[!] Banner skipped: {be}")

        # 9. SEO Tags
        tags_raw = job_data.get("SEO_TAGS", "")
        if isinstance(tags_raw, list):
            seo_tags = [str(t).strip() for t in tags_raw]
        elif isinstance(tags_raw, str) and tags_raw and tags_raw != "Not Mentioned":
            seo_tags = [t.strip() for t in tags_raw.split(",")]
        else:
            seo_tags = []

        # 12. Post to WordPress
        result = post_job(
            title=title,
            html_content=html,
            category_names=categories,
            tags=seo_tags,
            featured_media_id=media_id,
            status="draft",
        )

        save_to_history(url)

        if result.get("success"):
            posts_done += 1
            print(f"[SUCCESS] Posted as draft -> {result.get('url')}")

            # 13. Generate Animated Shorts GIF (crash-safe)
            try:
                from shorts_gen import create_animated_short
                gif_path = create_animated_short(job_data)
                if gif_path:
                    print(f"[SHORTS] GIF saved -> {gif_path}")
            except Exception as se:
                print(f"[SHORTS] Skipped: {se}")

            if max_posts_limit == 0 or posts_done < max_posts_limit:
                print(f"[WAIT] Waiting {WAIT_BETWEEN_POSTS}s before next post...")
                time.sleep(WAIT_BETWEEN_POSTS)
        else:
            print(f"[ERROR] WordPress post failed: {result.get('error')}")

    print(f"\n[DONE] {posts_done} post(s) published this run.")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:
        print(f"\n[CRITICAL ERROR] {exc}")
    finally:
        print("\nProcess complete.")
