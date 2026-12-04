import os, requests, base64

WP_URL  = os.getenv("WP_URL", "https://jobscheck.in")
WP_USER = os.getenv("WP_USER", "")
WP_PASS = os.getenv("WP_APP_PASSWORD", "")
TOKEN   = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
HEADERS = {"Authorization": f"Basic {TOKEN}", "Content-Type": "application/json"}

# Reactivate the plugins via REST API by updating their status
plugins_to_activate = [
    "code-snippets/code-snippets",
    "wp-job-manager/wp-job-manager"
]

for p in plugins_to_activate:
    r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/plugins/{p}",
        headers=HEADERS,
        json={"status": "active"},
        timeout=10
    )
    if r.status_code == 200:
        print(f"✅ Reactivated {p}")
    else:
        print(f"❌ Failed to reactivate {p}: {r.status_code}")
