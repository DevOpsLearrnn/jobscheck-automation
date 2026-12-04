"""
Diagnose why snippet 15 won't activate + check for code_error
"""
import sys, os, requests, json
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

# Get snippet 15 full details
print("=== Full details of Snippet 15 ===")
r = requests.get(f'{API}/15', auth=auth, timeout=15)
d = r.json()
# Print everything EXCEPT the code (to keep output short)
for k, v in d.items():
    if k == 'code':
        print(f"  code: [{len(str(v))} chars]")
    else:
        print(f"  {k}: {v}")

print()
print("=== code_error value ===")
code_err = d.get('code_error')
print(f"code_error: {repr(code_err)}")

if code_err:
    print()
    print("!! There is a code error - this is why snippet won't activate!")
    print("Checking design_upgrade_v5.php for syntax issues...")
    
    # Read the PHP file
    php_file = os.path.join(os.path.dirname(__file__), '..', 'wordpress_theme', 'design_upgrade_v5.php')
    with open(php_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    print(f"PHP file length: {len(content)} chars")
    print(f"Starts with: {repr(content[:100])}")
    print(f"Ends with: {repr(content[-100:])}")
    
    # Check for common issues
    if 'parse error' in str(code_err).lower():
        print("Parse error in PHP code!")
    if 'syntax error' in str(code_err).lower():
        print("Syntax error in PHP code!")

print()
print("=== Trying via activate endpoint ===")
# Some versions of Code Snippets have an explicit activate endpoint
r_act = requests.post(f'{API}/15/activate', auth=auth, timeout=15)
print(f"POST /15/activate status: {r_act.status_code} - {r_act.text[:200]}")

# Try the WP admin-ajax endpoint
print()
print("=== Trying wp-admin/admin-ajax.php ===")
import re
# First get nonce from admin page
r_admin = requests.get(f'{WP_URL}/wp-admin/admin.php?page=snippets', auth=auth, timeout=15)
print(f"Admin snippets page: {r_admin.status_code}")
nonce_match = re.search(r'nonce["\']\s*:\s*["\']([a-f0-9]+)["\']', r_admin.text)
if nonce_match:
    nonce = nonce_match.group(1)
    print(f"Found nonce: {nonce}")
    ajax_data = {
        'action': 'update_code_snippet',
        'nonce': nonce,
        'id': 15,
        'active': 1
    }
    r_ajax = requests.post(f'{WP_URL}/wp-admin/admin-ajax.php', data=ajax_data, auth=auth, timeout=15)
    print(f"AJAX response: {r_ajax.status_code} - {r_ajax.text[:200]}")
else:
    print("Could not find nonce in admin page")
