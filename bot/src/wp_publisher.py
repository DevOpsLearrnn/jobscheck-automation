import os
import base64
import requests
from dotenv import load_dotenv

load_dotenv()

WP_URL = os.getenv("WP_URL")
WP_USER = os.getenv("WP_USER") or os.getenv("WP_USERNAME")
WP_PASS = os.getenv("WP_APP_PASSWORD")

def check_duplicate_post(title: str, job_data: dict = None) -> bool:
    """Return True if a similar post already exists on WordPress."""
    if not WP_URL: return False
    try:
        import re
        from urllib.parse import quote
        
        # Prepare Auth
        auth_string = f"{WP_USER}:{WP_PASS}"
        token = base64.b64encode(auth_string.encode()).decode()
        headers = {"Authorization": f"Basic {token}"}
        
        adv_no = job_data.get("ADVERTISEMENT_NO", "Not Mentioned") if job_data else "Not Mentioned"
        vacancies = str(job_data.get("TOTAL_POST", "Not Mentioned")).strip() if job_data else "Not Mentioned"
        last_date = job_data.get("LAST_DATE", "Not Mentioned") if job_data else "Not Mentioned"
        org = job_data.get("ORGANIZATION_BOARD", "").strip() if job_data else ""
        
        is_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true" if job_data else False
        post_type = job_data.get("POST_TYPE", "RECRUITMENT") if job_data else "RECRUITMENT"
        
        # 1. Check by Advertisement Number (Absolute Match) - Govt Jobs only
        if not is_private and adv_no and adv_no != "Not Mentioned" and len(adv_no) > 3:
            url = f"{WP_URL.rstrip('/')}/wp-json/wp/v2/posts?search={quote(adv_no)}&status=any"
            resp = requests.get(url, headers=headers, timeout=60)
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
        
        url = f"{WP_URL.rstrip('/')}/wp-json/wp/v2/posts?search={quote(search_query)}&per_page=15&status=any"
        resp = requests.get(url, headers=headers, timeout=60)
        if resp.status_code == 200:
            posts = resp.json()
            for p in posts:
                wp_title = p.get("title", {}).get("rendered", "").lower()
                wp_content = p.get("content", {}).get("rendered", "").lower()

                # A. Private/Corporate Job Duplicate Logic
                if is_private and job_data:
                    # 1. Check exact apply URL first
                    apply_link = job_data.get("APPLY_ONLINE_LINK", "")
                    if apply_link and apply_link != "Not Mentioned":
                        def normalize_url(u):
                            return u.split('?')[0].lower().replace("https://", "").replace("http://", "").strip().rstrip('/')
                        
                        norm_apply = normalize_url(apply_link)
                        # Avoid treating the generic eMigrate search/job portal URL as a duplicate match since all eMigrate posts share this URL
                        if "emigrate.gov.in" not in norm_apply and norm_apply in wp_content:
                            print(f"[DUP] Private job match (exact apply URL) with: {wp_title}")
                            return True

                    post_name = job_data.get("POST_NAME", "").strip().lower()
                    company_name = job_data.get("COMPANY_NAME", "").strip().lower()
                    if not company_name:
                        company_name = org.lower()
                        
                    # 2. Check title-based match if company matches
                    if company_name and company_name in wp_title:
                        # Normalize helper
                        def clean_text(text):
                            t = re.sub(r'[^a-z0-9]', ' ', text.lower())
                            return re.sub(r'\s+', ' ', t).strip()
                            
                        clean_wp_title = clean_text(wp_title)
                        clean_post_name = clean_text(post_name)
                        
                        # Substring match against title
                        if clean_post_name in clean_wp_title:
                            print(f"[DUP] Private job match (substring in title) with: {wp_title}")
                            return True
                            
                        # Word overlap match against title
                        post_words = clean_post_name.split()
                        if post_words:
                            match_ratio = sum(1 for w in post_words if w in clean_wp_title) / len(post_words)
                            if match_ratio >= 0.85:
                                print(f"[DUP] Private job match (word overlap {match_ratio:.2f} in title) with: {wp_title}")
                                return True
                    continue

                # B. Govt Job Duplicate Logic (Multi-factor check)
                match_count = 0
                # Don't match on generic "Various" or "Not Mentioned" vacancies
                if vacancies != "Not Mentioned" and vacancies != "Various" and vacancies in wp_title: 
                    match_count += 1
                # Don't match on generic "Not Specified" or "Not Mentioned" dates
                if last_date != "Not Mentioned" and last_date != "Not Specified" and last_date.lower() in wp_content: 
                    match_count += 1
                if org and org.lower() in wp_title: 
                    match_count += 1
                
                is_update = post_type in ["RESULT", "ADMIT_CARD", "ANSWER_KEY", "SYLLABUS"]
                kw_map = {
                    "RESULT": "result", 
                    "ADMIT_CARD": "admit card",
                    "ANSWER_KEY": "answer key", 
                    "SYLLABUS": "syllabus"
                }

                if match_count >= 2:
                    if is_update:
                        if kw_map[post_type] not in wp_title:
                            # Not a duplicate of the update! It's just matching the original Recruitment post.
                            pass
                        else:
                            print(f"[DUP] Govt Update matched existing update post ({match_count}/3) with: {wp_title}")
                            return True
                    else:
                        print(f"[DUP] Govt Multi-factor match ({match_count}/3) with: {wp_title}")
                        return True

                # C. Title Word Overlap (Strict 80%)
                def get_words(s):
                    return set(re.findall(r'\w+', s.lower()))
                target_words = get_words(title)
                wp_words = get_words(wp_title)
                overlap = len(target_words.intersection(wp_words))
                union = len(target_words.union(wp_words))
                similarity = overlap / union if union > 0 else 0
                
                if similarity > 0.8:
                    if is_update and kw_map[post_type] not in wp_title:
                        pass
                    else:
                        print(f"[DUP] Ultra-high title similarity ({similarity:.2f})")
                        return True
                    
    except Exception as e:
        print(f"[ERROR] Duplicate check error: {e}")
    return False


def get_or_create_term(name: str, taxonomy: str = "categories") -> int:
    """
    Tries to create a category/tag. If it exists, WordPress returns the existing ID in the error data.
    """
    if not name or name == "Not Mentioned":
        return None
        
    url = f"{WP_URL.rstrip('/')}/wp-json/wp/v2/{taxonomy}"
    auth_string = f"{WP_USER}:{WP_PASS}"
    token = base64.b64encode(auth_string.encode()).decode()
    headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
    
    data = {"name": name}
    try:
        res = requests.post(url, headers=headers, json=data, timeout=60)
        resp_json = res.json()
        if res.status_code in [200, 201]:
            return resp_json.get("id")
        elif "term_exists" in resp_json.get("code", ""):
            return resp_json.get("data", {}).get("term_id")
    except Exception as e:
        print(f"Error fetching/creating {taxonomy} '{name}': {e}")
    return None


def upload_media(file_path: str, mime_type: str = "image/webp", filename: str = None) -> int:
    """
    Uploads a file (banner, PDF, or video) to WordPress media library and returns the Attachment ID.
    Uses a longer timeout for video files since MP4s can be large (10-30 MB).
    """
    if not os.path.exists(file_path):
        return None

    url = f"{WP_URL.rstrip('/')}/wp-json/wp/v2/media"
    auth_string = f"{WP_USER}:{WP_PASS}"
    token = base64.b64encode(auth_string.encode()).decode()

    file_name = filename if filename else os.path.basename(file_path)

    # Guess actual MIME type dynamically from the file extension
    ext = os.path.splitext(file_path)[1].lower()
    if ext == '.webp':
        actual_mime_type = 'image/webp'
    elif ext == '.png':
        actual_mime_type = 'image/png'
    elif ext in ('.jpg', '.jpeg'):
        actual_mime_type = 'image/jpeg'
    elif ext == '.gif':
        actual_mime_type = 'image/gif'
    elif ext == '.pdf':
        actual_mime_type = 'application/pdf'
    elif ext == '.mp4':
        actual_mime_type = 'video/mp4'
    else:
        actual_mime_type = mime_type if mime_type else 'application/octet-stream'

    # Use a much longer timeout for videos — MP4s can be 20-40 MB and a 60s timeout
    # frequently causes a read-timeout on a slower connection.
    is_video = ext == '.mp4'
    upload_timeout = 300 if is_video else 60   # 5 minutes for video, 60s for images/PDFs

    headers = {
        "Authorization": f"Basic {token}",
        "Content-Disposition": f"attachment; filename={file_name}",
        "Content-Type": actual_mime_type
    }

    try:
        file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
        if is_video:
            print(f"[WP-MEDIA] Uploading {file_size_mb:.1f} MB video (timeout: {upload_timeout}s)...")

        with open(file_path, "rb") as f:
            res = requests.post(url, headers=headers, data=f, timeout=upload_timeout)
            if res.status_code in [200, 201]:
                return res.json().get("id")
            else:
                print(f"Media Upload Error: {res.status_code} - {res.text[:200]}")
    except Exception as e:
        print(f"Error uploading media: {e}")
    return None

def delete_media(media_id: int) -> bool:
    """
    Deletes an attachment from WordPress permanently by forcing the delete endpoint.
    """
    if not media_id:
        return False
    url = f"{WP_URL.rstrip('/')}/wp-json/wp/v2/media/{media_id}?force=true"
    auth_string = f"{WP_USER}:{WP_PASS}"
    token = base64.b64encode(auth_string.encode()).decode()
    headers = {
        "Authorization": f"Basic {token}"
    }
    try:
        res = requests.delete(url, headers=headers, timeout=45)
        if res.status_code == 200:
            print(f"[WP-MEDIA] Successfully deleted media ID: {media_id} from WordPress hosting.")
            return True
        else:
            print(f"[WP-MEDIA] Failed to delete media ID {media_id}: {res.status_code} - {res.text[:150]}")
    except Exception as e:
        print(f"[WP-MEDIA] Error deleting media ID {media_id}: {e}")
    return False

def post_to_wordpress(title: str, html_content: str, status: str = "draft", category_names: list = None, tags_list: list = None, featured_media_id: int = None, company_logo_url: str = "", job_vacancies: str = "") -> dict:

    """
    Posts the generated HTML to WordPress. Status can be 'publish' or 'draft'.
    category_names: list of category name strings (fixed predefined list)
    company_logo_url: URL of uploaded company logo (saved as _company_logo_url post meta)
    job_vacancies: vacancy count string (saved as _job_vacancies post meta)
    """
    if not WP_URL or not WP_USER or not WP_PASS:
        print("WordPress credentials missing in .env")
        return {"error": "Missing credentials"}
        
    clean_url = WP_URL.rstrip('/')
    url = f"{clean_url}/wp-json/wp/v2/posts"

    auth_string = f"{WP_USER}:{WP_PASS}"
    token = base64.b64encode(auth_string.encode()).decode()

    headers = {
        "Authorization": f"Basic {token}",
        "Content-Type": "application/json"
    }

    # Generate a clean slug
    import re
    slug = title.lower()
    slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-')
    
    data = {
        "title": title,
        "content": html_content,
        "status": status,
        "slug": slug,
        "meta": {}
    }
    
    if company_logo_url:
        data["meta"]["_company_logo_url"] = company_logo_url
    if job_vacancies:
        data["meta"]["_job_vacancies"] = str(job_vacancies)
    
    if featured_media_id:
        data["featured_media"] = featured_media_id
    
    # Resolve each category name to an ID
    if not category_names:
        category_names = ["Latest Jobs"]
        
    if category_names:
        cat_ids = []
        for name in category_names:
            if name and name != "Not Mentioned":
                cid = get_or_create_term(name, "categories")
                if cid:
                    cat_ids.append(cid)
        if cat_ids:
            data["categories"] = cat_ids
            
    if tags_list:
        tag_ids = []
        for t in tags_list:
            if t.strip() and t.strip() != "Not Mentioned":
                tid = get_or_create_term(t.strip(), "tags")
                if tid: 
                    tag_ids.append(tid)
        if tag_ids:
            data["tags"] = tag_ids


    try:
        res = requests.post(url, headers=headers, json=data, timeout=45)
        response_data = res.json()
        
        if res.status_code in [200, 201]:
            print(f"Success! Job posted as {status}.")
            
            # Ping Sitemaps if published
            if status == "publish":
                try:
                    sitemaps = [
                        "https://jobscheck.in/sitemap_index.xml",
                        "https://jobscheck.in/sitemap.xml"
                    ]
                    for s_url in sitemaps:
                        requests.get(f"https://www.google.com/ping?sitemap={s_url}", timeout=5)
                        requests.get(f"https://www.bing.com/ping?sitemap={s_url}", timeout=5)
                    print("✅ Pinged Google & Bing with updated sitemaps.")
                except Exception as e:
                    print(f"Ping warning: {e}")
                    
            return response_data
        else:
            print(f"WordPress Error: {response_data}")
            return {"error": response_data}
            
    except Exception as e:
        print(f"Error posting to WP: {e}")
        return {"error": str(e)}
