import requests
import os
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL").rstrip("/")
WP_USER = os.getenv("WP_USER") or os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")

def upload_media(file_path, mime_type="application/pdf", filename=None):
    """
    Upload a file to WordPress media library.
    Returns the media ID on success, None on failure.
    """
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return None

    api_url = f"{WP_URL}/wp-json/wp/v2/media"
    auth = HTTPBasicAuth(WP_USER, WP_APP_PASSWORD)
    
    file_name = filename if filename else os.path.basename(file_path)
    headers = {
        "Content-Disposition": f"attachment; filename={file_name}",
        "Content-Type": mime_type
    }

    try:
        with open(file_path, "rb") as f:
            response = requests.post(
                api_url, 
                headers=headers, 
                data=f, 
                auth=auth,
                timeout=30
            )
            if response.status_code in (200, 201):
                return response.json().get("id")
            else:
                print(f"❌ Media upload failed: {response.status_code} - {response.text[:200]}")
    except Exception as e:
        print(f"❌ Exception during media upload: {e}")
    return None

def get_post_data_by_url(post_url):
    """
    Extracts the slug from the URL and fetches the Post ID and current HTML content from WP.
    """
    # Extract slug (e.g., https://site.com/job-post/ -> job-post)
    slug = post_url.rstrip("/").split("/")[-1]
    
    api_url = f"{WP_URL}/wp-json/wp/v2/posts"
    params = {"slug": slug, "_fields": "id,content,title"}
    
    try:
        response = requests.get(api_url, params=params)
        response.raise_for_status()
        data = response.json()
        
        if not data:
            print(f"❌ No post found with slug: {slug}")
            return None
            
        post = data[0]
        return {
            "id": post["id"],
            "old_html": post["content"]["rendered"],
            "title": post["title"]["rendered"]
        }
    except Exception as e:
        print(f"❌ Error fetching post by URL: {e}")
        return None

def _get_auth_header():
    credentials = f"{WP_USER}:{WP_APP_PASSWORD}"
    import base64
    token = base64.b64encode(credentials.encode()).decode()
    return {"Authorization": f"Basic {token}"}

def _get_or_create_term(name, taxonomy):
    """Create or get an existing WordPress term (category/tag) by name."""
    if not name or name == "Not Mentioned":
        return None
    url = f"{WP_URL}/wp-json/wp/v2/{taxonomy}"
    try:
        resp = requests.post(
            url,
            headers={**_get_auth_header(), "Content-Type": "application/json"},
            json={"name": name},
            auth=HTTPBasicAuth(WP_USER, WP_APP_PASSWORD),
            timeout=10,
        )
        data = resp.json()
        if resp.status_code in (200, 201):
            return data.get("id")
        if "term_exists" in data.get("code", ""):
            return data.get("data", {}).get("term_id")
    except Exception:
        pass
    return None

def update_wp_post(post_id, updated_html, category_names=None, tag_names=None):
    """
    Updates an existing post directly to 'publish' status.
    Now supports category and tag updates.
    """
    api_url = f"{WP_URL}/wp-json/wp/v2/posts/{post_id}"
    
    payload = {
        "content": updated_html,
        "status": "publish"
    }

    if category_names:
        cat_ids = []
        for name in category_names:
            cid = _get_or_create_term(name, "categories")
            if cid:
                cat_ids.append(cid)
        if cat_ids:
            payload["categories"] = cat_ids
            
    if tag_names:
        tag_ids = []
        for name in tag_names:
            tid = _get_or_create_term(name, "tags")
            if tid:
                tag_ids.append(tid)
        if tag_ids:
            payload["tags"] = tag_ids
    
    auth = HTTPBasicAuth(WP_USER, WP_APP_PASSWORD)
    
    try:
        response = requests.post(api_url, json=payload, auth=auth)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        print(f"❌ Error updating WordPress post: {e}")
        return {}
