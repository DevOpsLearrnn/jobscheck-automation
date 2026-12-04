import sys
import os
import json

# Add project root to sys.path
sys.path.append(r'C:\Users\Afroz\.gemini\antigravity\scratch\job_automation_bot')

from src.ai_processor import generate_html_from_template

dummy_data = {
    "JOB_TITLE": "UI TEST POST",
    "ORGANIZATION_BOARD": "TEST ORG",
    "RECRUITMENT_YEAR": "2026",
    "RECRUITMENT_NAME": "Testing Template Sync",
    "TOTAL_POST": "100",
    "JOB_CATEGORY": "Testing",
    "JOB_TYPE": "Full-Time",
    "JOB_LOCATION": "India",
    "LAST_DATE": "01/01/2026",
    "ADVERTISEMENT_NO": "TEST-001",
    "APPLICATION_MODE": "Online",
    "JOB_SUMMARY": "This is a test post to verify template updates.",
    "APPLY_START_DATE": "01/01/2025",
    "EXAM_DATE": "01/06/2026",
    "APPLY_ONLINE_LINK": "#",
    "NOTIFICATION_PDF": "#",
    "OFFICIAL_WEBSITE": "#",
    "IS_PRIVATE": "False",
}

# Ensure categories are populated
dummy_data["JOB_CATEGORY"] = "Test Jobs, Premium Jobs"

html = generate_html_from_template(dummy_data)

with open("ui_test_result.html", "w", encoding="utf-8") as f:
    f.write(html)

print("Generated ui_test_result.html")
if "pill" in html:
    print("SUCCESS: Template used is the NEW Version (Pills).")
elif "fact-grid" in html:
    print("FAILURE: Template used is the OLD Version (Grid).")
else:
    print("UNKNOWN: Template content mismatch.")
