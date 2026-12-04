"""
run_emigrate.py — eMigrate Copy-Paste Job Poster

eMigrate.gov.in shows jobs in card/box format with NO apply links.
This script lets you copy-paste the text from those cards and
automatically creates WordPress posts for each job.

USAGE:
  1. Go to https://emigrate.gov.in/#/emigrate/emigrant/view-overseas-job-opportunites/posted-by-ra
  2. Select all job cards text (Ctrl+A or select boxes manually)
  3. Paste into emigrate_jobs.txt  (one or more jobs)
  4. Run: python run_emigrate.py
  5. Or run with a file: python run_emigrate.py --file my_jobs.txt
  6. Or run with limit: python run_emigrate.py --limit 3

TEXT FORMAT (each job separated by blank lines):
    Helper (to skilled workers)- BAHRAIN
    Recruiting Agent- KAMAKHYA ENTERPRISES (RA5858966)
    Country of Employment- BAHRAIN
    Minimum Monthly Salary- BHD120
    Designation- Helper (to skilled workers)
    Number of Vacancies Approved- 15
    Interview Date- 09/06/2026 to 16/06/2026
    Contact details of Recruiting Agent- ARUN MOURYE | +91-9999999999 | email@example.com
    Interview Location- ADDRESS HERE
"""

# Force IPv4 socket resolution
try:
    import src.utils.ipv4_patch
except ImportError:
    try:
        import ipv4_patch
    except ImportError:
        pass

import sys
import os
import re
import time
import argparse
import socket

# Force IPv4 socket resolution to avoid GitHub Runner IPv6 routing issues
try:
    _old_getaddrinfo = socket.getaddrinfo
    def _new_getaddrinfo(*args, **kwargs):
        return [r for r in _old_getaddrinfo(*args, **kwargs) if r[0] == socket.AF_INET]
    socket.getaddrinfo = _new_getaddrinfo
except Exception:
    pass

# Reconfigure stdout/stderr to support Unicode (UTF-8) on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

from src.ai_processor import ai_extract_job_data, generate_html_from_template
from src.wp_publisher import check_duplicate_post, post_to_wordpress, upload_media
from src.category_mapper import get_categories
from src.post_validator import validate_post

# ─────────────────────────────────────────────────────────────────
# PARSER: Convert pasted eMigrate text → structured job dicts
# ─────────────────────────────────────────────────────────────────

def parse_emigrate_text(raw_text: str) -> list:
    """
    Parses copy-pasted eMigrate job card text into a list of job dicts.
    
    Each job card typically has (fields may be separated by blank lines):
      - Header line: "Designation- COUNTRY"
      - Recruiting Agent- NAME (RAID)
      - Country of Employment- COUNTRY
      - Minimum Monthly Salary- CURRENCYAMOUNT
      - Designation- DESIGNATION
      - Number of Vacancies Approved- NUMBER
      - Interview Date- DD/MM/YYYY to DD/MM/YYYY
      - Contact details of Recruiting Agent- NAME | PHONE | EMAIL
      - Interview Location- FULL ADDRESS
    """
    jobs = []
    
    # Strategy: collect all non-empty lines, then split into job blocks.
    # Each job card starts with a header line like "Designation- COUNTRY"
    # followed by "Recruiting Agent-" line.
    # We split whenever we see a line that looks like a header
    # (word(s) followed by "- COUNTRY_NAME") AND is not a known field label.
    
    known_prefixes = [
        'recruiting agent-', 'country of employment-', 'minimum monthly salary-',
        'designation-', 'number of vacancies approved-', 'interview date-',
        'contact details of recruiting agent-', 'interview location-'
    ]
    
    lines = [l.strip() for l in raw_text.strip().split('\n') if l.strip()]
    
    blocks = []
    current_block = []
    
    for line in lines:
        line_lower = line.lower()
        
        # Check if this is a known field line
        is_known = any(line_lower.startswith(p) for p in known_prefixes)
        
        if not is_known and current_block:
            # Check if this looks like a header: "Something- COUNTRY"
            # Pattern: text followed by "- " and then uppercase country name
            header_match = re.match(r'^.+\s*-\s*[A-Z]{2,}', line)
            if header_match:
                # This is a new job card header — save current block and start new
                if any('recruiting agent' in bl.lower() for bl in current_block):
                    blocks.append('\n'.join(current_block))
                current_block = []
        
        current_block.append(line)
    
    # Don't forget the last block
    if current_block and any('recruiting agent' in bl.lower() for bl in current_block):
        blocks.append('\n'.join(current_block))
    
    for block in blocks:
        job = parse_single_job_block(block)
        if job:
            jobs.append(job)
    
    return jobs


def parse_single_job_block(block: str) -> dict:
    """Parse a single eMigrate job card text block into a dict."""
    lines = [l.strip() for l in block.strip().split('\n') if l.strip()]
    
    job = {}
    
    for line in lines:
        line_lower = line.lower()
        
        # Header: "Helper (to skilled workers)- BAHRAIN"
        if 'recruiting agent-' in line_lower:
            match = re.match(r'Recruiting Agent-\s*(.+?)(?:\s*\(([A-Z0-9]+)\))?$', line, re.IGNORECASE)
            if match:
                job['ra_name'] = match.group(1).strip()
                job['ra_id'] = match.group(2) if match.group(2) else ''
                
        elif 'country of employment-' in line_lower:
            job['country'] = re.sub(r'^Country of Employment-\s*', '', line, flags=re.IGNORECASE).strip()
            
        elif 'minimum monthly salary-' in line_lower:
            salary_raw = re.sub(r'^Minimum Monthly Salary-\s*', '', line, flags=re.IGNORECASE).strip()
            job['salary_raw'] = salary_raw
            # Parse currency and amount
            match = re.match(r'([A-Z]+)(\d+[\d,.]*)', salary_raw)
            if match:
                job['salary_currency'] = match.group(1)
                job['salary_amount'] = match.group(2)
            else:
                job['salary_currency'] = ''
                job['salary_amount'] = salary_raw
                
        elif 'designation-' in line_lower and 'job' not in line_lower:
            job['designation'] = re.sub(r'^Designation-\s*', '', line, flags=re.IGNORECASE).strip()
            
        elif 'number of vacancies approved-' in line_lower:
            job['vacancies'] = re.sub(r'^Number of Vacancies Approved-\s*', '', line, flags=re.IGNORECASE).strip()
            
        elif 'interview date-' in line_lower:
            job['interview_date'] = re.sub(r'^Interview Date-\s*', '', line, flags=re.IGNORECASE).strip()
            
        elif 'contact details of recruiting agent-' in line_lower:
            contact_raw = re.sub(r'^Contact details of Recruiting Agent-\s*', '', line, flags=re.IGNORECASE).strip()
            parts = [p.strip() for p in contact_raw.split('|')]
            job['contact_name'] = parts[0] if len(parts) > 0 else ''
            job['contact_phone'] = parts[1] if len(parts) > 1 else ''
            job['contact_email'] = parts[2] if len(parts) > 2 else ''
            
        elif 'interview location-' in line_lower:
            job['interview_location'] = re.sub(r'^Interview Location-\s*', '', line, flags=re.IGNORECASE).strip()
    
    # Header line (first line) — usually "Designation- COUNTRY"
    if lines:
        header = lines[0]
        if '-' in header and 'Recruiting Agent' not in header:
            parts = header.rsplit('-', 1)
            if len(parts) == 2:
                if 'designation' not in job:
                    job['designation'] = parts[0].strip()
                if 'country' not in job:
                    job['country'] = parts[1].strip()
    
    # Validate minimum required fields
    if not job.get('designation') and not job.get('country'):
        return None
    
    return job


# ─────────────────────────────────────────────────────────────────
# CONVERTER: Job dict → text for AI processing
# ─────────────────────────────────────────────────────────────────

def job_to_scraped_text(job: dict) -> str:
    """Convert a parsed eMigrate job dict into text that the AI processor can understand."""
    country = job.get('country', 'Unknown')
    designation = job.get('designation', 'Unknown')
    ra_name = job.get('ra_name', 'Unknown')
    ra_id = job.get('ra_id', '')
    salary = job.get('salary_raw', 'Not specified')
    vacancies = job.get('vacancies', 'Not specified')
    interview_date = job.get('interview_date', 'Not specified')
    contact_name = job.get('contact_name', '')
    contact_phone = job.get('contact_phone', '')
    contact_email = job.get('contact_email', '')
    location = job.get('interview_location', '')
    
    text = f"""
OVERSEAS JOB OPPORTUNITY — Verified by eMigrate.gov.in (Government of India)

Job Title: {designation} — {country}
Country of Employment: {country}
Designation/Post Name: {designation}
Number of Vacancies: {vacancies}
Minimum Monthly Salary: {salary}

Recruiting Agent: {ra_name} ({ra_id})
This is a verified Recruiting Agent registered with eMigrate.gov.in, Ministry of External Affairs, Government of India.

Interview Date: {interview_date}
Interview Location: {location}

Contact Details:
Name: {contact_name}
Phone: {contact_phone}
Email: {contact_email}

How to Apply:
1. Contact the Recruiting Agent ({ra_name}) at the given phone number or email.
2. Visit the interview location on the scheduled interview date with your documents.
3. Carry your passport, educational certificates, experience certificates, and photographs.
4. Verify the Recruiting Agent's registration on eMigrate.gov.in before proceeding.

Important Notice:
- This job listing is sourced from eMigrate.gov.in, the official Government of India portal for overseas employment.
- Always verify the Recruiting Agent (RA) registration number ({ra_id}) on the eMigrate portal.
- DO NOT pay any processing fee or visa fee to any agent without proper receipt.
- Apply only through government-verified channels.

Official Source: https://emigrate.gov.in/#/emigrate/emigrant/view-overseas-job-opportunites/posted-by-ra
"""
    return text


# ─────────────────────────────────────────────────────────────────
# MAIN RUNNER
# ─────────────────────────────────────────────────────────────────

def run_emigrate_poster():
    parser = argparse.ArgumentParser(description="eMigrate Copy-Paste Job Poster")
    parser.add_argument(
        "--file", type=str, default="emigrate_jobs.txt",
        help="Path to text file with pasted eMigrate job data (default: emigrate_jobs.txt)"
    )
    parser.add_argument(
        "--limit", type=int, default=0,
        help="Max number of jobs to post (0 = no limit)"
    )
    args = parser.parse_args()
    
    # Check if file exists
    file_path = args.file
    if not os.path.isabs(file_path):
        file_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), file_path)
    
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        print(f"")
        print(f"📋 INSTRUCTIONS:")
        print(f"   1. Go to: https://emigrate.gov.in/#/emigrate/emigrant/view-overseas-job-opportunites/posted-by-ra")
        print(f"   2. Copy the job card text from the page")
        print(f"   3. Paste it into: {file_path}")
        print(f"   4. Run this script again: python run_emigrate.py")
        
        # Create an empty sample file
        sample = """Helper (to skilled workers)- BAHRAIN

Recruiting Agent- KAMAKHYA ENTERPRISES (RA5858966)

Country of Employment- BAHRAIN

Minimum Monthly Salary- BHD120

Designation- Helper (to skilled workers)

Number of Vacancies Approved- 15

Interview Date- 09/06/2026 to 16/06/2026

Contact details of Recruiting Agent- ARUN MOURYE | +91-9999999999 | kamakhyaent93@gmail.com

Interview Location- OM SAI TECHNICAL TRAINING TEST, CENTRE KHORA RAM ROAD, NEAR AMETHI MANDIR, DEORIA, UTTAR PRADESH - 274001
"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(sample)
        print(f"\n📝 Created sample file: {file_path}")
        print(f"   Edit it with your actual job data, then run again.")
        return
    
    # Read the file
    with open(file_path, 'r', encoding='utf-8') as f:
        raw_text = f.read()
    
    if not raw_text.strip():
        print("❌ File is empty. Paste eMigrate job data into it first.")
        return
    
    # Parse jobs
    print("🔍 Parsing eMigrate job data...")
    jobs = parse_emigrate_text(raw_text)
    
    if not jobs:
        print("❌ Could not parse any jobs from the text. Check the format.")
        return
    
    print(f"✅ Parsed {len(jobs)} jobs from eMigrate data:")
    for i, job in enumerate(jobs):
        print(f"   {i+1}. {job.get('designation', '?')} — {job.get('country', '?')} ({job.get('vacancies', '?')} vacancies)")
    
    # Process each job
    posted_count = 0
    limit = args.limit if args.limit > 0 else None
    
    for i, job in enumerate(jobs):
        if limit and posted_count >= limit:
            print(f"\n[LIMIT] Reached posting limit of {limit}. Stopping.")
            break
        
        designation = job.get('designation', 'Unknown')
        country = job.get('country', 'Unknown')
        ra_name = job.get('ra_name', 'Unknown')
        
        print(f"\n{'='*60}")
        print(f"[JOB {i+1}/{len(jobs)}] {designation} — {country}")
        print(f"{'='*60}")
        
        # Convert to text for AI
        scraped_text = job_to_scraped_text(job)
        source_url = "https://emigrate.gov.in/#/emigrate/emigrant/view-overseas-job-opportunites/posted-by-ra"
        
        # AI Extraction
        print("[AI] Processing with Gemini AI...")
        job_data = ai_extract_job_data(scraped_text, source_url)
        
        if job_data.get("RATE_LIMIT"):
            print("[CRITICAL] Gemini Free Tier Quota Exceeded!")
            print("Waiting 60 seconds before stopping...")
            time.sleep(60)
            break
        
        if not job_data or job_data.get("JOB_TITLE") == "Not Mentioned":
            print("[X] AI failed to extract valid Job Data. Skipping.")
            continue
        
        # Force Gulf flags
        job_data["IS_GULF"] = "True"
        job_data["IS_PRIVATE"] = "True"
        
        # Set apply link to eMigrate source URL
        job_data["APPLY_ONLINE_LINK"] = source_url
        
        # Override source credit
        job_data["SOURCE_CREDIT"] = '<p style="font-size:12px;color:#888;">Source: eMigrate.gov.in — Ministry of External Affairs, Government of India</p>'
        
        # Force Experience to "Not Mentioned" to hide it (as eMigrate does not specify experience)
        job_data["EXPERIENCE"] = "Not Mentioned"
        
        # Override company name to be the full Recruiting Agent detail
        ra_name = job.get('ra_name', 'Unknown')
        ra_id = job.get('ra_id', '')
        ra_full = f"Recruiting Agent- {ra_name} ({ra_id})" if ra_id else f"Recruiting Agent- {ra_name}"
        job_data["COMPANY_NAME"] = ra_full
        
        # Explicitly construct the title as requested by user
        year = time.strftime("%Y")
        vacancies = job.get('vacancies', '')
        vac_text = f" for {vacancies} Vacancies" if vacancies and vacancies != 'Not specified' else ""
        job_title = f"{designation} Recruitment {year}: Walk-in Interview{vac_text}"
        
        job_data["JOB_TITLE"] = job_title
        
        print(f"[TITLE] {job_title}")
        
        # Duplicate Check
        print("[SEARCH] Checking WordPress for duplicates...")
        if check_duplicate_post(job_title, job_data):
            print("[!] Skipping: A post with this data already exists.")
            continue
        
        # Categories
        edu_qual = job_data.get("EDUCATIONAL_QUALIFICATION", "")
        job_type = job_data.get("JOB_TYPE", "")
        post_type = job_data.get("POST_TYPE", "RECRUITMENT")
        cat_list = get_categories(
            edu_qual, job_title, job_type,
            is_private=True, is_gulf=True,
            post_type=post_type
        )
        job_data["JOB_CATEGORY"] = ", ".join(cat_list)
        
        # Gulf extras
        interview_date = job.get('interview_date', 'Not specified')
        interview_loc = job.get('interview_location', 'Not specified')
        ra_name = job.get('ra_name', 'Unknown')
        ra_id = job.get('ra_id', '')
        contact_phone = job.get('contact_phone', '')
        contact_email = job.get('contact_email', '')
        contact_name = job.get('contact_name', '')
        
        contact_info_html = ""
        if contact_phone or contact_email:
            contact_info_html = f"""
            <div style='margin-top:12px; padding-top:12px; border-top:1px solid rgba(255,255,255,0.15); font-size:13.5px;'>
                <strong style='color:#60a5fa;'>📞 Contact Agent:</strong> {contact_name} {f' | {contact_phone}' if contact_phone else ''} {f' | {contact_email}' if contact_email else ''}
            </div>
            """

        job_data["GULF_BANNER_HTML"] = f"""
        <div style='background: linear-gradient(135deg, #1e3a8a 0%, #1e1b4b 100%); color:#fff; padding:24px; border-radius:16px; margin-bottom:24px; box-shadow: 0 10px 15px -3px rgba(0,0,0,0.1); border: 1px solid rgba(255,255,255,0.1);'>
            <div style='display:flex; align-items:center; gap:8px; margin-bottom:12px;'>
                <span style='background:#f59e0b; color:#1e1b4b; padding:4px 8px; border-radius:4px; font-size:11px; font-weight:800; text-transform:uppercase;'>Walk-in Interview</span>
                <span style='background:rgba(255,255,255,0.1); color:#93c5fd; padding:4px 8px; border-radius:4px; font-size:11px; font-weight:600;'>Verified RA</span>
            </div>
            <h2 style='margin:0 0 10px 0; font-family:"Outfit", sans-serif; font-size:22px; color:#fff;'>🌍 Overseas Job Opportunity (Bahrain/Gulf)</h2>
            
            <div style='background:rgba(255,255,255,0.06); border-radius:8px; padding:15px; margin-top:12px; border:1px solid rgba(255,255,255,0.08);'>
                <div style='font-size:16px; margin-bottom:8px;'>
                    <strong style='color:#f59e0b;'>📅 Interview Date:</strong> <span style='font-weight:700; color:#4ade80;'>{interview_date}</span>
                </div>
                <div style='font-size:14px; margin-bottom:8px; line-height:1.5;'>
                    <strong style='color:#f59e0b;'>📍 Interview Location:</strong> {interview_loc}
                </div>
                <div style='font-size:14px; line-height:1.5;'>
                    <strong style='color:#f59e0b;'>💼 Recruiting Agent:</strong> {ra_name} {f'({ra_id})' if ra_id else ''}
                </div>
            </div>
            {contact_info_html}
        </div>
        """
        
        job_data["GULF_DISCLAIMER_HTML"] = """
        <div style='margin-top:15px;padding:10px;border:1px dashed #d32f2f;background:#fff5f5;font-size:12px;'>
            <strong>Gulf Job Alert:</strong> This listing is sourced from verified Recruiting Agent data. 
            Always verify the Recruiting Agent's registration number on the official eMigrate portal before proceeding. 
            Do NOT pay any processing or visa fee without proper receipt.
        </div>
        """
        
        # Fetch company logo (using Recruiting Agent name)
        logo_local = None
        logo_media_url = ""
        logo_media_id = None
        
        company_name_for_logo = job.get('ra_name', '').strip()
        if company_name_for_logo and company_name_for_logo.lower() not in ("not specified", "unknown", ""):
            try:
                from src.utils.normalize_job_data import fetch_logo_clearbit
                logo_local = fetch_logo_clearbit(
                    company_name_for_logo,
                    job_data.get("APPLY_ONLINE_LINK", "")
                )
                if logo_local and os.path.exists(logo_local):
                    print(f"[LOGO] Uploading logo for {company_name_for_logo}...")
                    logo_media_id = upload_media(logo_local)
                    if logo_media_id:
                        # Get the uploaded URL from WP
                        try:
                            wp_url = os.getenv("WP_URL", "").rstrip("/")
                            wp_user = os.getenv("WP_USERNAME", "")
                            wp_pass = os.getenv("WP_APP_PASSWORD", "")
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
                
        job_data["COMPANY_LOGO_URL"] = logo_media_url
        
        # Generate HTML
        project_root = os.path.dirname(os.path.abspath(__file__))
        template_path = os.path.join(project_root, "private_template.html")
        if not os.path.exists(template_path):
            template_path = os.path.join(project_root, "template.html")
        
        final_html = generate_html_from_template(job_data, template_path=template_path)
        if not final_html:
            print("[X] HTML Generation failed.")
            continue
            
        # Remove Apply Button entirely for eMigrate walk-in jobs
        final_html = re.sub(r'<!-- APPLY CTA -->.*?<div class="priv-apply-block">.*?</div>', '', final_html, flags=re.DOTALL)
        final_html = re.sub(r'<!-- APPLY CTA -->.*?</div>', '', final_html, flags=re.DOTALL) # Fallback if first one misses
        
        # Override Disclaimer text
        final_html = final_html.replace(
            f"official career page of <strong>{job_data.get('COMPANY_NAME')}</strong>",
            "official portal of <strong>Ministry of External Affairs, Government of India (eMigrate)</strong>"
        )
        
        # Banner
        try:
            from src.banner_gen import create_job_banner
            banner_path = f"banner_{int(time.time())}.webp"
            vacancies = job.get('vacancies', '')
            comp_name = job_data.get("COMPANY_NAME", "")
            banner_file = create_job_banner(job_title, banner_path, logo_path=logo_local, vacancies=vacancies, company_name=comp_name)
            media_id = None
            if banner_file:
                print("[UPLOAD] Uploading Banner...")
                media_id = upload_media(banner_file)
                try: os.remove(banner_file)
                except: pass
        except Exception as e:
            print(f"[!] Banner generation failed: {e}")
            media_id = None
        
        # Quality Check
        print("[QC] Running quality checks...")
        qc_passed, qc_issues = validate_post(job_data, source_url=source_url)
        if not qc_passed:
            print(f"[QC] ❌ BLOCKED — {len(qc_issues)} issue(s):")
            for issue in qc_issues:
                print(f"     {issue}")
            continue
        
        print("[QC] ✅ All checks passed — publishing...")
        
        # Publish
        tags_raw = job_data.get("SEO_TAGS", "")
        if isinstance(tags_raw, list):
            seo_tags = [str(t).strip() for t in tags_raw]
        elif isinstance(tags_raw, str) and tags_raw and tags_raw != "Not Mentioned":
            seo_tags = [t.strip() for t in tags_raw.split(",")]
        else:
            seo_tags = []
        
        result = post_to_wordpress(
            title=job_title,
            html_content=final_html,
            status="publish",
            category_names=cat_list,
            tags_list=seo_tags,
            featured_media_id=media_id
        )
        
        if "link" in result:
            posted_count += 1
            post_url = result['link']
            print(f"")
            print(f"┌─────────────────────────────────────────────────────")
            print(f"│ ✅ PUBLISHED SUCCESSFULLY!")
            print(f"│ 📌 Title   : {job_title}")
            print(f"│ 🔗 Link    : {post_url}")
            print(f"│ 📁 Cats    : {', '.join(cat_list[:3])}")
            print(f"│ 🏷️  Tags    : {', '.join(seo_tags[:3])}")
            print(f"│ 🌍 Source  : eMigrate.gov.in")
            print(f"└─────────────────────────────────────────────────────")
            print(f"")
            
            print("Waiting 30s (Free Tier Safety)...")
            time.sleep(30)
        else:
            print("[X] Failed to publish. WordPress Error:")
            print(f"    {result}")
    
    print(f"\n{'='*60}")
    print(f"✅ DONE! Posted {posted_count}/{len(jobs)} jobs from eMigrate.")
    print(f"{'='*60}")


if __name__ == "__main__":
    run_emigrate_poster()
