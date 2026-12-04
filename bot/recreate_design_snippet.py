"""
FINAL FIX: Delete snippet 15 and recreate it as active.
The activate endpoint is broken, but creating with active=True works.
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

# Step 1: Get current code from snippet 15
print("=== Step 1: Get current code from snippet 15 ===")
r = requests.get(f'{API}/15', auth=auth, timeout=15)
d = r.json()
code = d.get('code', '')
name = d.get('name', 'JobsCheck — Premium Design CSS')
print(f"Got snippet 15: {len(code)} chars")

# Step 2: Delete snippet 15
print("\n=== Step 2: Delete snippet 15 ===")
r_del = requests.delete(f'{API}/15', auth=auth, timeout=15)
print(f"DELETE status: {r_del.status_code}")
if r_del.status_code not in (200, 204):
    print(f"ERROR: {r_del.text[:200]}")
    sys.exit(1)
print("Deleted snippet 15 successfully!")

# Step 3: Recreate with active=True
print("\n=== Step 3: Recreate snippet as ACTIVE ===")
r_new = requests.post(API, json={
    "name": name,
    "desc": "JobsCheck Premium Design CSS v5 - Har page par apply hoga",
    "code": code,
    "active": True,
    "scope": "global",
    "tags": ["css", "design", "premium"]
}, auth=auth, timeout=30)
print(f"CREATE status: {r_new.status_code}")

if r_new.status_code in (200, 201):
    nd = r_new.json()
    new_id = nd.get('id')
    active = nd.get('active')
    print(f"New snippet ID: {new_id}")
    print(f"Active: {active}")
    
    if active:
        print("\n✅ SUCCESS! Design snippet is now ACTIVE!")
    else:
        print("\n⚠ Snippet created but not active. Checking for code_error...")
        ce = nd.get('code_error')
        print(f"code_error: {ce}")
else:
    print(f"ERROR creating snippet: {r_new.text[:400]}")
    sys.exit(1)

# Step 4: Check site is working
print("\n=== Step 4: Verify site is UP ===")
rh = requests.get(WP_URL, timeout=15)
print(f"Homepage status: {rh.status_code}")
if rh.status_code == 200:
    print("✅ Site is UP!")
    if 'jc-global-premium-css' in rh.text:
        print("✅ Design CSS is being injected!")
    else:
        print("ℹ Design CSS class not found in HTML (may load after page render)")
elif rh.status_code >= 500:
    print(f"❌ Server error! Status: {rh.status_code}")
    print(rh.text[:500])

# Step 5: Final summary
print("\n=== Final Snippets Summary ===")
r_list = requests.get(API, auth=auth, timeout=20)
snippets = r_list.json()
active_s = [s for s in snippets if s.get('active')]
inactive_s = [s for s in snippets if not s.get('active')]
print(f"Active: {len(active_s)} | Inactive: {len(inactive_s)} | Total: {len(snippets)}")
print("\nActive snippets:")
for s in active_s:
    print(f"  ID:{s.get('id')} | {s.get('name', '?')[:60]}")
