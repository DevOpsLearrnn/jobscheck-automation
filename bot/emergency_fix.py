"""
EMERGENCY FIX: Website is down due to a bad snippet.
This script deactivates ALL snippets via REST API to restore the site.
"""
import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
WP_URL  = os.getenv('WP_URL', 'https://jobscheck.in')
WP_USER = os.getenv('WP_USER', 'your_wp_username')
WP_PASS = os.getenv('WP_APP_PASSWORD', '').replace(' ', '')
auth = HTTPBasicAuth(WP_USER, WP_PASS)
API = WP_URL + '/wp-json/code-snippets/v1/snippets'

# Check if site is up first
print("Checking if site is responding...")
try:
    r_check = requests.get(WP_URL, timeout=15)
    print(f"Site status: {r_check.status_code}")
except Exception as e:
    print(f"Site unreachable: {e}")

# Try to delete snippet 71 (the temp one we created that might be causing crash)
print("\nAttempting to delete temp snippet 71 via API...")
try:
    # Try DELETE
    r_del = requests.delete(f"{API}/71", auth=auth, timeout=15)
    print(f"DELETE /71: {r_del.status_code} - {r_del.text[:200]}")
except Exception as e:
    print(f"Cannot reach API: {e}")

# Try to deactivate snippet 71
print("\nAttempting to deactivate snippet 71 via PUT...")
try:
    r_deact = requests.put(f"{API}/71", json={"active": False}, auth=auth, timeout=15)
    print(f"PUT /71 deactivate: {r_deact.status_code} - {r_deact.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

# Try to deactivate snippet 15 (design snippet) in case that's the issue
print("\nAttempting to deactivate snippet 15 via PUT...")
try:
    r_deact15 = requests.put(f"{API}/15", json={"active": False}, auth=auth, timeout=15)
    print(f"PUT /15 deactivate: {r_deact15.status_code} - {r_deact15.text[:200]}")
except Exception as e:
    print(f"Error: {e}")

# Check API still works
print("\nFetching full snippets list to check state...")
try:
    r_list = requests.get(API, auth=auth, timeout=20)
    print(f"List status: {r_list.status_code}")
    if r_list.status_code == 200:
        snippets = r_list.json()
        active_snippets = [s for s in snippets if s.get('active')]
        print(f"Active snippets: {len(active_snippets)}")
        for s in active_snippets:
            print(f"  ID:{s.get('id')} | {s.get('title','?')[:50]}")
except Exception as e:
    print(f"Cannot list: {e}")
