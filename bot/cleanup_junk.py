"""
CLEANUP SCRIPT:
1. Delete all junk/temp inactive snippets
2. Activate snippet 15 (Premium Design CSS)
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

# Junk snippet IDs to DELETE (all temp + test + useless inactive ones)
JUNK_IDS = [
    1, 2, 3, 4, 8,           # old generic snippets
    36, 37,                   # test snippets
    40, 41, 42, 43, 44, 45,  # Temp Scan/Purge
    46, 47, 48, 49, 50, 51,  # Temp Scan continued
    52, 53, 54, 55, 56, 57,  # Temp Scan continued
    58, 59, 60, 61, 62, 63,  # Temp Inspect
    64, 65, 66, 67, 68, 69,  # Temp Print/Cleanup
    70, 71                    # Temp Purge/Activate
]

print(f"=== CLEANUP SCRIPT ===")
print(f"Will delete {len(JUNK_IDS)} junk snippets: {JUNK_IDS}")
print()

# Step 1: Delete junk snippets
deleted = []
failed = []
for sid in JUNK_IDS:
    try:
        r = requests.delete(f"{API}/{sid}", auth=auth, timeout=15)
        if r.status_code in (200, 204):
            print(f"  [OK] Deleted snippet {sid}")
            deleted.append(sid)
        elif r.status_code == 404:
            print(f"  [SKIP] Snippet {sid} not found (already deleted)")
            deleted.append(sid)
        else:
            print(f"  [FAIL] Snippet {sid}: {r.status_code} - {r.text[:100]}")
            failed.append(sid)
    except Exception as e:
        print(f"  [ERROR] Snippet {sid}: {e}")
        failed.append(sid)

print(f"\nDeleted: {len(deleted)}, Failed: {len(failed)}")
if failed:
    print(f"Failed IDs: {failed}")

# Step 2: Activate snippet 15 (Premium Design CSS)
print("\n=== Activating Snippet 15 (Premium Design CSS) ===")
try:
    r = requests.put(f"{API}/15", json={"active": True}, auth=auth, timeout=15)
    if r.status_code == 200:
        d = r.json()
        print(f"  [OK] Snippet 15 activated! Name: {d.get('name', d.get('title', '?'))}, Active: {d.get('active')}")
    else:
        print(f"  [FAIL] {r.status_code}: {r.text[:200]}")
except Exception as e:
    print(f"  [ERROR] {e}")

# Step 3: Verify final state
print("\n=== Final Active Snippets ===")
try:
    r = requests.get(API, auth=auth, timeout=20)
    if r.status_code == 200:
        snippets = r.json()
        active = [s for s in snippets if s.get('active')]
        inactive = [s for s in snippets if not s.get('active')]
        print(f"Active: {len(active)}, Inactive: {len(inactive)}, Total: {len(snippets)}")
        print("\nActive snippets:")
        for s in active:
            print(f"  ID:{s.get('id')} | {s.get('name', s.get('title', '?'))[:60]}")
except Exception as e:
    print(f"  [ERROR] {e}")

print("\nDone!")
