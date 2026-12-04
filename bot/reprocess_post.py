import sys
import os
import time

# Setup paths
project_path = r"C:\Users\Afroz\.gemini\antigravity\scratch\job_automation_bot"
sys.path.append(os.path.join(project_path, "src"))

from scraper import scrape_url
from ai_processor import ai_extract_job_data, generate_html_from_template
from wp_publisher import post_to_wordpress

target_url = "https://www.adda247.com/jobs/cnp-nashik-apply-online-2026-link/"

def re_process():
    print(f"--- RE-PROCESSING: {target_url} ---")
    
    # 1. Scrape
    text = scrape_url(target_url)
    if not text:
        print("[ERROR] Scrape failed")
        return

    # 2. Extract with NEW prompt logic
    data = ai_extract_job_data(text, target_url)
    if not data:
        print("[ERROR] AI extraction failed")
        return

    job_title = data.get("JOB_TITLE", "Untitled")
    print(f"[AI] Extracted: {job_title}")
    
    # Check table formatting
    vac_details = data.get("CATEGORY_WISE_VACANCY_DETAILS", "")
    if "<table" in vac_details:
        print("SUCCESS: Vacancy Table found!")
    else:
        print("FAIL: Vacancy Details still coming as text.")
        print(f"DEBUG: {vac_details[:100]}...")

    # 3. Generate HTML
    final_html = generate_html_from_template(data)
    
    # 4. Post to WordPress (Status: Draft)
    print("[WP] Posting to WordPress as draft...")
    response = post_to_wordpress(
        title=job_title,
        html_content=final_html,
        status="draft"
    )
    
    if response and not response.get("error"):
        print("DONE: Post updated/created!")
        print(f"Link: {response.get('link')}")
    else:
        print(f"WP Posting failed: {response}")

if __name__ == "__main__":
    try:
        re_process()
    except Exception as e:
        print(f"Process Error: {e}")
