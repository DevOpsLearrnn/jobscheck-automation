import sys, os
if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
import requests
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv
load_dotenv('.env')
WP_URL = os.getenv('WP_URL', 'https://jobscheck.in')
WP_USER = os.getenv('WP_USER', 'your_wp_username')
WP_PASS = os.getenv('WP_APP_PASSWORD', '').replace(' ', '')
auth = HTTPBasicAuth(WP_USER, WP_PASS)

# Get WP REST API namespace list
r = requests.get(f'{WP_URL}/wp-json/', auth=auth, timeout=30)
if r.status_code == 200:
    data = r.json()
    namespaces = data.get('namespaces', [])
    print("Namespaces:")
    for ns in namespaces:
        print(f"  {ns}")
    
    routes = data.get('routes', {})
    print("\nSnippet-related routes:")
    for k in routes:
        if any(x in k.lower() for x in ['snippet', 'wpcode', 'code-snip', 'snip']):
            methods = list(routes[k].get('methods', {}).keys()) if 'methods' in routes[k] else []
            endpoints = routes[k].get('endpoints', [])
            ep_methods = []
            for ep in endpoints:
                ep_methods += ep.get('methods', [])
            print(f"  {k}  => {ep_methods}")
else:
    print(f"ERROR: {r.status_code}")
    print(r.text[:200])
