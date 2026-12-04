"""
wp_poster.py
Posts job data to WordPress via the REST API.
Lessons Learned:
  - Use Application Passwords (not the main password)
  - Set post status to 'draft' so the user can review before publishing
  - Check for duplicates by searching the title first to avoid double-posts
"""
import os
import base64
import json
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL          = os.getenv("WP_URL", "").rstrip("/")
WP_USER         = os.getenv("WP_USER") or os.getenv("WP_USERNAME")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD")


def _get_auth_header() -> dict:
    credentials = f"{WP_USER}:{WP_APP_PASSWORD}"
    token = base64.b64encode(credentials.encode()).decode()
    return {"Authorization": f"Basic {token}"}


def upload_media(file_path: str, mime_type: str, filename: str) -> int:
    """
    Upload a file to WordPress media library.
    Returns the media ID on success, None on failure.
    """
    if not os.path.exists(file_path):
        print(f"[ERROR] File not found: {file_path}")
        return None

    try:
        with open(file_path, "rb") as f:
            headers = _get_auth_header()
            headers.update({
                "Content-Disposition": f"attachment; filename={filename}",
                "Content-Type": mime_type
            })
            resp = requests.post(
                f"{WP_URL}/wp-json/wp/v2/media",
                headers=headers,
                data=f,
                timeout=30
            )
            if resp.status_code in (200, 201):
                return resp.json().get("id")
            else:
                print(f"[ERROR] Media upload failed: {resp.status_code} - {resp.text[:200]}")
    except Exception as e:
        print(f"[ERROR] Exception during media upload: {e}")
    return None


def _get_or_create_term(name: str, taxonomy: str) -> int:
    """Create or get an existing WordPress term (category/tag) by name."""
    if not name or name == "Not Mentioned":
        return None
    url = f"{WP_URL}/wp-json/wp/v2/{taxonomy}"
    try:
        resp = requests.post(
            url,
            headers={**_get_auth_header(), "Content-Type": "application/json"},
            json={"name": name},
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


def title_exists(title: str, job_data: dict = None) -> bool:
    """Return True if a similar post already exists on WordPress."""
    if not WP_URL: return False
    try:
        import re
        from urllib.parse import quote
        
        adv_no = job_data.get("ADVERTISEMENT_NO", "Not Mentioned") if job_data else "Not Mentioned"
        vacancies = str(job_data.get("TOTAL_POST", "Not Mentioned")).strip() if job_data else "Not Mentioned"
        last_date = job_data.get("LAST_DATE", "Not Mentioned") if job_data else "Not Mentioned"
        org = job_data.get("ORGANIZATION_BOARD", "").strip() if job_data else ""
        is_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true"
        
        # 1. Check by Advertisement Number (Absolute Match)
        if adv_no and adv_no != "Not Mentioned" and len(adv_no) > 3:
            resp = requests.get(f"{WP_URL}/wp-json/wp/v2/posts", headers=_get_auth_header(), params={"search": adv_no, "status": "any"}, timeout=10)
            if resp.status_code == 200:
                for p in resp.json():
                    wp_content = p.get("content", {}).get("rendered", "").lower()
                    wp_title = p.get("title", {}).get("rendered", "").lower()
                    if adv_no.lower() in wp_content or adv_no.lower() in wp_title:
                        print(f"[DUP] Match found by Advt No: {adv_no}")
                        return True

        # 2. Smart search — prioritize Organization Name
        search_query = org if org and len(org) > 4 else title
        words = search_query.split()
        if len(words) > 5: search_query = " ".join(words[:5])
        
        resp = requests.get(f"{WP_URL}/wp-json/wp/v2/posts", headers=_get_auth_header(), params={"search": search_query, "per_page": 15, "status": "any"}, timeout=12)
        if resp.status_code == 200:
            posts = resp.json()
            for p in posts:
                wp_title = p.get("title", {}).get("rendered", "").lower()
                wp_content = p.get("content", {}).get("rendered", "").lower()

                # FACTOR A: Vacancy Count + Last Date + Org match
                match_count = 0
                if vacancies != "Not Mentioned" and vacancies in wp_title: match_count += 1
                if last_date != "Not Mentioned" and last_date.lower() in wp_content: match_count += 1
                if org and org.lower() in wp_title: match_count += 1
                
                # If at least 2 key facts match (e.g. Org + Vacancy), it's a duplicate
                if match_count >= 2:
                    print(f"[DUP] Multi-factor match ({match_count}/3) with: {wp_title}")
                    return True

                # FACTOR B: Title Word Overlap (Strict 80%)
                def get_words(s):
                    return set(re.findall(r'\w+', s.lower()))
                target_words = get_words(title)
                wp_words = get_words(wp_title)
                overlap = len(target_words.intersection(wp_words))
                union = len(target_words.union(wp_words))
                similarity = overlap / union if union > 0 else 0
                
                if similarity > 0.8:
                    print(f"[DUP] Ultra-high title similarity ({similarity:.2f})")
                    return True
                    
    except Exception as e:
        print(f"[ERROR] Duplicate check error: {e}")
    return False




def post_job(title: str, html_content: str, category_names: list = None, tags: list = None, featured_media_id: int = None, status: str = "draft") -> dict:
    """
    Create a new WordPress post.
    """
    if not WP_URL or not WP_USER or not WP_APP_PASSWORD:
        return {"success": False, "error": "WordPress credentials missing in .env"}

    # Generate a clean slug
    import re
    slug = title.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-')
    
    payload = {
        "title":   title,
        "content": html_content,
        "status":  status,
        "slug":    slug,
    }

    # Resolve categories
    if not category_names:
        category_names = ["Latest Jobs"]
        
    cat_ids = []
    for name in category_names:
        cid = _get_or_create_term(name, "categories")
        if cid:
            cat_ids.append(cid)
    if cat_ids:
        payload["categories"] = cat_ids

    # Resolve tags
    if tags:
        tag_ids = []
        for t in tags:
            tid = _get_or_create_term(str(t).strip(), "tags")
            if tid:
                tag_ids.append(tid)
        if tag_ids:
            payload["tags"] = tag_ids

    if featured_media_id:
        payload["featured_media"] = featured_media_id



    try:
        resp = requests.post(
            f"{WP_URL}/wp-json/wp/v2/posts",
            headers={**_get_auth_header(), "Content-Type": "application/json"},
            data=json.dumps(payload),
            timeout=30,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            return {
                "success": True,
                "url":     data.get("link", ""),
                "id":      data.get("id"),
            }
        else:
            return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}
    except Exception as exc:
        return {"success": False, "error": str(exc)}
