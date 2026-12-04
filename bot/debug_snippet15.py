"""
Debug: Find what's causing Code Snippets validation failure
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

# Strategy: Try uploading a MINIMAL test snippet to see if activation works
# This will help us verify if the issue is in the code content or something else

print("=== Test 1: Try minimal PHP snippet ===")
minimal_code = "// Test\nadd_action('wp_head', function() { /* ok */ });"
r_test = requests.post(API, json={
    "name": "TEST_MINIMAL_DELETE_ME",
    "code": minimal_code,
    "active": True,
    "scope": "global",
    "tags": []
}, auth=auth, timeout=15)
print(f"Create minimal: {r_test.status_code}")
if r_test.status_code in (200, 201):
    d = r_test.json()
    tid = d.get('id')
    print(f"ID: {tid}, Active: {d.get('active')}")
    # Try to activate it
    r_act = requests.post(f'{API}/{tid}/activate', auth=auth, timeout=15)
    print(f"Activate status: {r_act.status_code} - {r_act.text[:200]}")
    # Clean up
    requests.delete(f'{API}/{tid}', auth=auth, timeout=10)
    print(f"Deleted test snippet {tid}")

print()
print("=== Test 2: Read what code snippet 15 currently has (first 500 chars) ===")
r = requests.get(f'{API}/15', auth=auth, timeout=15)
d = r.json()
code = d.get('code', '')
print(f"Code length in API: {len(code)} chars")
print(f"First 300 chars:")
print(repr(code[:300]))

print()
print("=== Test 3: Check local file vs API code ===")
php_file = os.path.join(os.path.dirname(__file__), '..', 'wordpress_theme', 'design_upgrade_v5.php')
with open(php_file, 'r', encoding='utf-8') as f:
    local_code = f.read().strip()
if local_code.startswith('<?php'):
    local_code_stripped = local_code[5:].strip()
else:
    local_code_stripped = local_code

print(f"Local file: {len(local_code)} chars (stripped: {len(local_code_stripped)})")
print(f"API code: {len(code)} chars")
print(f"Match? {local_code_stripped == code}")
print()
print(f"Local starts with: {repr(local_code_stripped[:100])}")
print(f"API starts with:   {repr(code[:100])}")

print()
print("=== Test 4: Look for problematic constructs in local code ===")
issues = []
# Check for PHP close tag that would break snippet
if '?>' in local_code_stripped:
    # Count them
    count = local_code_stripped.count('?>')
    print(f"Found {count} PHP close tags '?>' in code")
    # Find positions
    pos = 0
    occurrences = []
    while True:
        pos = local_code_stripped.find('?>', pos)
        if pos == -1:
            break
        occurrences.append(pos)
        pos += 2
    print(f"At positions: {occurrences[:10]}")
    issues.append('close_tags')
    
# Check for heredoc/nowdoc (can cause issues)
if 'heredoc' in local_code_stripped.lower() or '<<<' in local_code_stripped:
    print("Found heredoc/nowdoc syntax")
    issues.append('heredoc')

# Check for CDATA or HTML blocks
if '<![CDATA[' in local_code_stripped:
    print("Found CDATA block")
    
if not issues:
    print("No obvious syntax issues found in local code")
