"""
Activate Code Snippet 15 via REST API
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

# First fetch snippet 15 to see its full structure
print("Fetching snippet 15...")
r = requests.get(API + '/15', auth=auth, timeout=30)
print(f"GET /15 status: {r.status_code}")
if r.status_code == 200:
    d = r.json()
    print("Keys:", list(d.keys()))
    print("active:", d.get('active'))
    print("status:", d.get('status'))
    print("id:", d.get('id'))
    
    # Try to PUT with active=true using all possible field names
    for field in ['active', 'status']:
        for val in [True, 'active', 1, 'publish']:
            payload = {field: val}
            r2 = requests.put(API + '/15', json=payload, auth=auth, timeout=15)
            result_active = r2.json().get('active', r2.json().get('status', '?')) if r2.status_code == 200 else 'error'
            print(f"  PUT {field}={val!r} => status:{r2.status_code} active:{result_active}")
            if result_active == True or result_active == 'active':
                print("  SUCCESS!")
                break
else:
    print(r.text[:300])
    
    # Try list endpoint to check
    r_list = requests.get(API, auth=auth, timeout=30)
    print(f"\nList status: {r_list.status_code}")
    if r_list.status_code == 200:
        snippets = r_list.json()
        s15 = next((s for s in snippets if s.get('id') == 15), None)
        if s15:
            print("Snippet 15 keys:", list(s15.keys()))
            print("active:", s15.get('active'))
            
            # Try PUT on /activate endpoint
            r_act = requests.put(API + '/15/activate', auth=auth, timeout=15)
            print(f"\nPUT /15/activate: {r_act.status_code} - {r_act.text[:100]}")
            
            r_act2 = requests.post(API + '/15/activate', auth=auth, timeout=15)
            print(f"POST /15/activate: {r_act2.status_code} - {r_act2.text[:100]}")
