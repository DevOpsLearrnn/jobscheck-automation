"""
Create a temporary snippet that activates snippet 15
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

# Create a one-time snippet that activates snippet 15 via DB
activate_code = """
// Temp: Activate snippet 15 (Design v5)
global $wpdb;
$table = $wpdb->prefix . 'snippets';
$result = $wpdb->update($table, ['active' => 1], ['id' => 15]);
// Self-destruct after running
$me = $wpdb->get_var("SELECT id FROM {$table} WHERE code LIKE '%Temp: Activate snippet 15%'");
if ($me) {
    $wpdb->update($table, ['active' => 0], ['id' => $me]);
}
"""

print("Creating temp activation snippet...")
payload = {
    "name": "Temp Activate Design Snippet 15",
    "desc": "One-time activation of snippet 15",
    "code": activate_code,
    "active": True,
    "scope": "global",
    "tags": []
}
r = requests.post(API, json=payload, auth=auth, timeout=30)
print(f"Create status: {r.status_code}")
if r.status_code in (200, 201):
    new_snip = r.json()
    new_id = new_snip.get('id')
    print(f"Created temp snippet ID: {new_id}")
    
    # Now trigger the snippet by making a request to the site
    print("Triggering snippet by visiting site...")
    r_trigger = requests.get(WP_URL, timeout=30)
    print(f"Site visit status: {r_trigger.status_code}")
    
    import time
    time.sleep(2)
    
    # Check if snippet 15 is now active
    r15 = requests.get(f"{API}/15", auth=auth, timeout=30)
    if r15.status_code == 200:
        d15 = r15.json()
        print(f"Snippet 15 active: {d15.get('active')}")
    
    # Clean up temp snippet
    print(f"Deleting temp snippet {new_id}...")
    r_del = requests.delete(f"{API}/{new_id}", auth=auth, timeout=30)
    print(f"Delete status: {r_del.status_code}")
else:
    print(r.text[:400])
