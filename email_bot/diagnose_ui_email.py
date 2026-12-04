import sys
import os
import json

# Add project root to sys.path
sys.path.append(r'C:\Users\Afroz\.gemini\antigravity\scratch\email job posting Afr')

from html_builder import build_html

dummy_data = {
    "JOB_TITLE": "EMAIL UI TEST",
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
    "JOB_SUMMARY": "This is a test post.",
    "APPLY_START_DATE": "01/01/2025",
    "EXAM_DATE": "01/06/2026",
    "APPLY_ONLINE_LINK": "#",
    "NOTIFICATION_PDF": "#",
    "OFFICIAL_WEBSITE": "#",
    "IS_PRIVATE": "False",
}

html = build_html(dummy_data)

print("Generated dummy output.")
if "pill" in html:
    print("SUCCESS: Email Bot Template is NEW Version (Pills).")
elif "fact-grid" in html:
    print("FAILURE: Email Bot Template is OLD Version (Grid).")
else:
    print("UNKNOWN mismatch.")
