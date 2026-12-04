"""
Check and activate snippet 15 properly
"""
import sys, os, requests
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))
WP_URL = os.getenv('WP_URL', 'https://jobscheck.in')
WP_USER = os.getenv('WP_USER', 'your_wp_username')
WP_PASS = os.getenv('WP_APP_PASSWORD', '').replace(' ', '')
auth = HTTPBasicAuth(WP_USER, WP_PASS)
API = WP_URL + '/wp-json/code-snippets/v1/snippets'

# Check snippet 15 current state
print("=== Checking Snippet 15 ===")
r = requests.get(f'{API}/15', auth=auth, timeout=15)
print(f"GET /15 status: {r.status_code}")
if r.status_code == 200:
    d = r.json()
    name = d.get('name', d.get('title', '?'))
    active = d.get('active')
    scope = d.get('scope', 'N/A')
    print(f"Name: {name}")
    print(f"Active: {active}")
    print(f"Scope: {scope}")
    print(f"All keys: {list(d.keys())}")

# Try to activate with full payload
print()
print("=== Trying to activate snippet 15 ===")
r2 = requests.put(f'{API}/15', json={'active': True, 'scope': 'global'}, auth=auth, timeout=15)
print(f"PUT (scope=global) status: {r2.status_code}")
if r2.status_code == 200:
    d2 = r2.json()
    active2 = d2.get('active')
    print(f"Active now: {active2}")
    if not active2:
        # Try the WP REST API route
        print("Still inactive! Trying WP REST API directly...")
        r3 = requests.post(
            f'{WP_URL}/wp-json/wp/v2/snippets',
            json={'status': 'publish'},
            auth=auth,
            timeout=15
        )
        print(f"WP REST status: {r3.status_code} - {r3.text[:200]}")

# Final check - check site homepage
print()
print("=== Checking site homepage ===")
try:
    rh = requests.get(WP_URL, timeout=15)
    print(f"Homepage HTTP status: {rh.status_code}")
    # Check if design is active (look for our CSS class)
    if 'jc-global-premium-css' in rh.text or 'JobsCheck' in rh.text:
        print("Site is loading with WordPress content.")
    if rh.status_code == 200:
        print("Site is UP and responding!")
    elif rh.status_code >= 500:
        print("ERROR: Site has server error!")
except Exception as e:
    print(f"Cannot reach site: {e}")
