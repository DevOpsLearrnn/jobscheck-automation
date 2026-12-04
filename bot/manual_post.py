import os
import json
from src.ai_processor import generate_html_from_template
from src.wp_publisher import check_duplicate_post, post_to_wordpress

def run_manual_automation():
    print("🚀 Starting JobsCheck MANUAL Bot (Zero AI Cost)...")
    
    json_path = "manual_data.json"
    
    if not os.path.exists(json_path):
        print("❌ 'manual_data.json' file missing! Please create it.")
        return
        
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            job_data = json.load(f)
    except Exception as e:
        print(f"❌ Error reading 'manual_data.json'. Ensure it is valid JSON. Error: {e}")
        return
        
    job_title = job_data.get("JOB_TITLE", "").strip()
    if not job_title:
        print("❌ JOB_TITLE is missing in manual_data.json. Cannot proceed.")
        return

    print(f"🎯 Loaded Job Title: {job_title}")
    
    # Duplicate Check
    print("🔍 Checking WordPress for duplicates...")
    if check_duplicate_post(job_title):
        print("⚠️ Warning: A post with this title already exists. Skipping.")
        return
        
    # Generate HTML
    print("🧱 Injecting your manual data into HTML template...")
    final_html = generate_html_from_template(job_data, template_path="template.html")
    
    if not final_html:
        print("❌ HTML Generation failed.")
        return

    # Publish to WP
    print("🚀 Publishing to WordPress directly...")
    
    job_category = job_data.get("JOB_CATEGORY")
    tags_raw = job_data.get("SEO_TAGS", "")
    seo_tags = [t.strip() for t in tags_raw.split(",")] if tags_raw and tags_raw != "Not Mentioned" else []

    result = post_to_wordpress(
        title=job_title, 
        html_content=final_html, 
        status="draft",
        category_name=job_category,
        tags_list=seo_tags
    ) 
    
    if "link" in result:
        print(f"✅ DONE! View post here: {result['link']}")
    else:
        print("❌ Failed to publish.")

if __name__ == "__main__":
    run_manual_automation()
