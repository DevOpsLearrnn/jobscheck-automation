"""
update_snippet_final.py -- Code Snippets v1 API se design snippet update karo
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

API = f"{WP_URL}/wp-json/code-snippets/v1/snippets"

# Step 1: List all snippets
print("Fetching snippets from code-snippets/v1...")
r = requests.get(API, auth=auth, timeout=30)
print(f"Status: {r.status_code}")

if r.status_code != 200:
    print(f"ERROR: {r.text[:300]}")
    sys.exit(1)

data = r.json()
# Handle both list and dict with 'snippets' key
snippets = data if isinstance(data, list) else data.get('snippets', [])
print(f"Found {len(snippets)} snippets\n")

# Show list
for s in snippets:
    sid   = s.get('id', '?')
    title = s.get('title', s.get('name', '?'))
    active = s.get('active', s.get('status', '?'))
    print(f"  ID:{sid} | Active:{active} | {title}")

# Step 2: Find the design v5 snippet
# Priority: look for "Premium Design" or "v5" or "Design CSS"
target = None
for s in snippets:
    title = str(s.get('title', s.get('name', ''))).lower()
    if 'premium design' in title or 'design css' in title or 'design v5' in title or 'master design' in title:
        target = s
        break

# Fallback: ID 15
if not target:
    for s in snippets:
        if s.get('id') == 15:
            target = s
            break

if not target:
    print("\nCould not find design snippet. Please look at list above.")
    sys.exit(1)

sid   = target.get('id')
title = target.get('title', target.get('name', '?'))
print(f"\nTargeting: ID={sid} | {title}")

# Step 3: Read new code
snippet_file = os.path.join(os.path.dirname(__file__), '..', 'wordpress_theme', 'design_upgrade_v5.php')
with open(snippet_file, 'r', encoding='utf-8') as f:
    new_code = f.read()

new_code = new_code.strip()
if new_code.startswith('<?php'):
    new_code = new_code[5:].strip()

print(f"New code: {len(new_code)} chars")

# Step 4: Check if snippet 14 (email) got corrupted in previous run
s14 = next((s for s in snippets if s.get('id') == 14), None)
if s14:
    code14 = s14.get('code', '')
    s14_title = s14.get('title', s14.get('name', ''))
    print(f"\nSnippet 14: '{s14_title}'")
    print(f"  Code starts with: {code14[:80]!r}")
    
    # If snippet 14 has design code, restore it from email_notification_snippet.php
    if 'jc_global_premium_css' in code14 or 'jc-global-premium-css' in code14:
        print("  !! Snippet 14 has wrong (design) code - RESTORING...")
        email_file = os.path.join(os.path.dirname(__file__), '..', 'email_notification_snippet.php')
        if os.path.exists(email_file):
            with open(email_file, 'r', encoding='utf-8') as f:
                email_code = f.read().strip()
            if email_code.startswith('<?php'):
                email_code = email_code[5:].strip()
            
            r_restore = requests.put(f"{API}/{sid14}", json={"code": email_code, "title": s14_title}, auth=auth, timeout=30)
            if r_restore.status_code == 200:
                print("  Snippet 14 restored successfully!")
            else:
                print(f"  Restore failed: {r_restore.status_code} {r_restore.text[:100]}")
        else:
            print(f"  ERROR: email_notification_snippet.php not found at {email_file}")
    else:
        print("  Snippet 14 code looks correct (no design code found).")

# Step 5: Update the design snippet (ID:15)
print(f"\nUpdating snippet {sid} with new v5 code...")
update_data = {
    "title": title,
    "code": new_code,
}
ru = requests.put(f"{API}/{sid}", json=update_data, auth=auth, timeout=60)
print(f"PUT status: {ru.status_code}")
if ru.status_code in (200, 201):
    resp = ru.json()
    print(f"SUCCESS! Updated snippet: {resp.get('title', resp.get('name', '?'))}")
else:
    # Try POST
    print(f"PUT failed. Trying POST...")
    rp = requests.post(f"{API}/{sid}", json=update_data, auth=auth, timeout=60)
    print(f"POST status: {rp.status_code}")
    if rp.status_code in (200, 201):
        print("SUCCESS via POST!")
    else:
        print(f"ERROR: {rp.text[:400]}")
        # Try PATCH
        print("Trying PATCH...")
        rpa = requests.patch(f"{API}/{sid}", json=update_data, auth=auth, timeout=60)
        print(f"PATCH status: {rpa.status_code} - {rpa.text[:200]}")

print("\nDone!")
