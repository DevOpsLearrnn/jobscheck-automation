import os
import sys

# Add bot to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from bot.src.utils.normalize_job_data import fetch_logo_clearbit

company = "Deloitte"
apply_link = "https://jobs.deloitte.com/job/deloitte/software-engineer/12345"

print("--- Testing Deloitte Logo ---")
result_deloitte = fetch_logo_clearbit("Deloitte", apply_link)
print(f"Deloitte Local Logo Path: {result_deloitte}")

print("\n--- Testing Zoom Logo ---")
result_zoom = fetch_logo_clearbit("Zoom", "https://zoom.us/jobs/12345")
print(f"Zoom Local Logo Path: {result_zoom}")

if result_deloitte and os.path.exists(result_deloitte) and result_zoom and os.path.exists(result_zoom):
    print("\nSUCCESS: All logos fetched successfully!")
else:
    print("\nFAILED: One or more logos could not be fetched.")
