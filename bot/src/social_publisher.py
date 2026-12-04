import os
import json
import time
import requests
from google import genai
from google.genai import types

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "social_settings.json")
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "social_posting.log")

def log_event(platform, status, message, retry_count=0):
    timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
    log_line = f"[{timestamp}] [{platform.upper()}] Status: {status} | Retries: {retry_count} | {message}\n"
    print(log_line.strip())
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(log_line)
    except Exception as e:
        print(f"Failed to write to log file: {e}")

def load_social_settings():
    default_settings = {
        "facebook_enabled": False,
        "facebook_page_id": "",
        "facebook_access_token": "",
        "instagram_enabled": False,
        "instagram_business_id": "",
        "instagram_access_token": "",
        "linkedin_enabled": False,
        "linkedin_client_id": "",
        "linkedin_client_secret": "",
        "twitter_enabled": False,
        "twitter_api_key": "",
        "twitter_api_secret": "",
        "youtube_enabled": False,
        "youtube_api_key": ""
    }
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Merge defaults with saved settings
                for k, v in default_settings.items():
                    if k not in data:
                        data[k] = v
                return data
        except Exception as e:
            print(f"Error loading social settings: {e}")
    return default_settings

def generate_social_captions(job_data, post_url):
    """Generates captions tailored for Facebook, Instagram, LinkedIn, X, and YouTube Shorts using Gemini."""
    api_keys_str = os.getenv("GEMINI_API_KEY", "")
    api_keys = [k.strip() for k in api_keys_str.replace(";", ",").split(",") if k.strip()]
    if not api_keys:
        log_event("gemini", "FAILURE", "No GEMINI_API_KEY found to generate captions.")
        return None

    client = genai.Client(api_key=api_keys[0])

    title    = job_data.get('JOB_TITLE') or job_data.get('POST_NAME') or 'Govt Job Vacancy 2026'
    org      = job_data.get('COMPANY_NAME') or job_data.get('ORGANIZATION_BOARD') or 'Government of India'
    location = job_data.get('JOB_LOCATION') or job_data.get('LOCATION') or 'All India'
    posts    = job_data.get('TOTAL_POST') or 'Multiple'
    last_dt  = job_data.get('LAST_DATE') or job_data.get('APPLICATION_LAST_DATE') or 'Check Notification'
    qual     = job_data.get('QUALIFICATION') or job_data.get('EDUCATION_QUALIFICATION') or 'As per rules'
    salary   = job_data.get('SALARY') or job_data.get('PAY_SCALE') or 'As per Govt norms'

    prompt = f"""
You are a top-tier social media content creator and influencer specialising in Indian government and private job updates.
Your content style: energetic, motivating, emoji-rich, urgent, and highly viral — like a popular Indian job influencer page.

Job Details:
- Title       : {title}
- Organisation: {org}
- Location    : {location}
- Total Posts : {posts}
- Qualification: {qual}
- Salary/Pay  : {salary}
- Last Date   : {last_dt}
- Apply Link  : {post_url}   <- This is the jobscheck.in post URL — always use this, never a LinkedIn/company URL.

IMPORTANT RULES:
1. The Apply Link in every caption MUST be the jobscheck.in URL above — never any external site.
2. In the video frame, only "jobscheck.in" branding appears (no raw URL), so tell users to click the link in bio/caption.
3. Facebook & Instagram captions MUST end with 25-30 highly trending, viral hashtags (mix of Hindi + English, e.g. #SarkariNaukri2026, #GovernmentJobs, #JobAlert, #FreeJobAlert, #SarkariResult, #ApplyOnline, #10thPassJobs etc.). Pick the absolute most searched hashtags for this specific job.
4. Write like a popular Indian job influencer — motivating, urgent ("Abhi apply karo!", "Seats limited!", "Don't miss!"), with emojis.
5. Caption must drive traffic to jobscheck.in.
6. ⚠️ CRITICAL: DO NOT use any markdown formatting like **bold**, *italic*, __underline__ etc. Facebook and Instagram do NOT render markdown — asterisks will show as literal characters. Use CAPITAL LETTERS for emphasis instead (e.g. "ACCELERATE YOUR CAREER" not "**Accelerate Your Career**").

Output MUST be a JSON object with exactly these keys:
1. `facebook` : Long-form post (300-500 chars body). Start with 2-3 attention-grabbing emojis + CAPS headline (no ** or * markdown). Use bullet points for key details (Posts, Last Date, Salary, Qualification). End with "Apply here: {post_url}" then 25+ hashtags.
2. `instagram` : Short punchy caption (150-200 chars body). High energy, emoji-heavy. Say "Link in bio to apply!". Then 28-30 hashtags.
3. `linkedin`  : Professional tone. Highlight career opportunity, growth, and eligibility. Include the apply link naturally at end.
4. `twitter`   : Max 260 chars including hashtags. Punchy, urgent, with apply link.
5. `youtube_title` : VERY IMPORTANT — SEO-rich YouTube Shorts title. STRICT RULES:
   - Max 95 characters total (YouTube limit is 100)
   - Start with the key highlight e.g. "{org} Recruitment 2026 | {posts} Posts" OR "{title} Apply Now"
   - End with "#Shorts" — NOT at start
   - DO NOT include "#jobs", "#naukri" etc in title, those go in description
   - Example: "AAI Manager Recruitment 2026 | 389 Posts | Apply Online | Airports Authority #Shorts"
6. `youtube_description` : Long SEO description (aim for 600-800 words / max 5000 chars). Structure:
   - Line 1: 🔥 Eye-catching intro in Hindi/English
   - Full job details (org, posts, qualification, salary, dates, location)
   - Apply link: {post_url}
   - "More details on jobscheck.in"
   - Section: "🔥 VIRAL & TRENDING TAGS" (copy exactly and append 10 highly searched tags for THIS job): #jobs #jobscheck #jobsearch #sarkarinaukri2026 #shorts #naukri #privatejobs #govtjobs2026 #governmentjobs #sarkariresult #freejobalert #rojgarresult #latestjobs2026 #vacancy2026 #naukri2026 #jobalert #recruitment2026 #applyonline
   - End with motivational Hindi line ("Abhi apply karo!", "Seat limited hai!")

Return ONLY the raw JSON object. Do NOT include markdown, code fences, or any text before/after the JSON.
"""
    caption_models = [
        'gemini-3.5-flash-lite',
        'gemini-3.5-flash',
        'gemini-flash-latest',
        'gemini-2.5-flash-lite',
        'gemini-2.5-flash'
    ]

    # Rotate through ALL keys × ALL models (5 keys × 3 models = 15 attempts)
    last_error = None
    for key_idx, api_key in enumerate(api_keys):
        client = genai.Client(api_key=api_key)
        for model_name in caption_models:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.7,
                        response_mime_type="application/json"
                    )
                )
                result = json.loads(response.text.strip())
                print(f"[SOCIAL] Captions generated via Key {key_idx} + {model_name}")
                return result
            except Exception as model_err:
                err_str = str(model_err)
                print(f"[SOCIAL] Key {key_idx} + {model_name} failed: {err_str[:120]}")
                last_error = model_err
                # If quota hit on this key, skip remaining models for this key
                if "RESOURCE_EXHAUSTED" in err_str or "429" in err_str:
                    print(f"[SOCIAL] Key {key_idx} quota exhausted, switching to next key...")
                    break
                continue

    log_event("gemini", "FAILURE", f"All {len(api_keys)} keys x {len(caption_models)} models failed. Last: {last_error}")
    return None


def strip_markdown(text: str) -> str:
    """Remove markdown bold/italic markers that render as literal asterisks on Facebook/Instagram."""
    import re
    # Remove **bold** and *italic* markers
    text = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', text)
    # Remove __underline__ markers
    text = re.sub(r'_{1,2}(.*?)_{1,2}', r'\1', text)
    return text

API_VERSION = "v20.0"

def _check_fb_token_age():
    """
    Checks approximate FB token age using a marker file.
    Warns if token is older than 45 days (FB tokens expire at ~60 days).
    """
    marker_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".fb_token_set_date")
    try:
        if os.path.exists(marker_path):
            import datetime
            # Try encodings in order: utf-8-sig handles UTF-8 BOM,
            # utf-16 handles UTF-16 LE/BE BOM (ÿþ prefix seen in logs).
            date_str = None
            for enc in ("utf-8-sig", "utf-16", "utf-8"):
                try:
                    with open(marker_path, "r", encoding=enc) as f:
                        date_str = f.read().strip()
                    # Validate it looks like a date before accepting
                    if date_str and date_str[0].isdigit():
                        break
                    date_str = None
                except (UnicodeDecodeError, UnicodeError):
                    continue
            if not date_str:
                print("[FACEBOOK] ⚠️  Could not decode .fb_token_set_date — check file encoding.")
                return
            set_date = datetime.datetime.fromisoformat(date_str)
            age_days = (datetime.datetime.now() - set_date).days
            if age_days >= 45:
                print(f"[FACEBOOK] ⚠️  FB_ACCESS_TOKEN is ~{age_days} days old! ")
                print("[FACEBOOK] ⚠️  Facebook tokens expire at 60 days. REFRESH NOW via Facebook Developer Console.")
                print("[FACEBOOK] ⚠️  Update FB_ACCESS_TOKEN in GitHub Secrets and reset the marker file.")
            else:
                print(f"[FACEBOOK] ✅ FB token age ~{age_days} days (expires around 60 days)")
        else:
            print("[FACEBOOK] ℹ️  No FB token age marker found. Create '.fb_token_set_date' with ISO date when you set the token.")
    except Exception as e:
        print(f"[FACEBOOK] Could not check token age: {e}")

def post_to_facebook(settings, caption, media_path):
    page_id = settings.get("facebook_page_id")
    token = settings.get("facebook_access_token") or os.getenv("FB_ACCESS_TOKEN")
    if not page_id or not token:
        log_event("facebook", "SKIPPED", "Missing Page ID or Access Token.")
        return False

    has_media = media_path and os.path.exists(media_path)
    is_video = has_media and media_path.lower().endswith(".mp4")
    is_image = has_media and not is_video

    data = {
        "description" if is_video else "message": caption,
        "access_token": token
    }

    # Choose correct endpoint based on file type
    if is_video:
        url = f"https://graph.facebook.com/{API_VERSION}/{page_id}/videos"
    elif is_image:
        url = f"https://graph.facebook.com/{API_VERSION}/{page_id}/photos"
        data["message"] = caption
    else:
        url = f"https://graph.facebook.com/{API_VERSION}/{page_id}/feed"
        data["message"] = caption

    retries = 2
    for attempt in range(retries + 1):
        try:
            if has_media:
                with open(media_path, "rb") as f:
                    res = requests.post(url, data=data, files={"source": f}, timeout=60)
            else:
                res = requests.post(url, data=data, timeout=30)

            res_json = res.json()
            if res.ok:
                log_event("facebook", "SUCCESS", f"Published post ID: {res_json.get('id')}", attempt)
                return True
            else:
                log_event("facebook", "FAILURE", f"API Error: {res_json}", attempt)
        except Exception as e:
            log_event("facebook", "FAILURE", f"Connection Error: {e}", attempt)
        time.sleep(5)
    return False


def post_to_instagram(settings, caption, public_video_url):
    business_id = settings.get("instagram_business_id")
    # Link Instagram to Page Access Token if dedicated token not provided
    token = (
        settings.get("instagram_access_token") or 
        settings.get("facebook_access_token") or 
        os.getenv("IG_ACCESS_TOKEN") or 
        os.getenv("FB_ACCESS_TOKEN")
    )
    if not business_id or not token or not public_video_url:
        log_event("instagram", "SKIPPED", "Missing Instagram Business ID, Token, or Video URL.")
        return False
    
    url_container = f"https://graph.facebook.com/{API_VERSION}/{business_id}/media"
    payload = {
        "media_type": "REELS",
        "video_url": public_video_url,
        "caption": caption,
        "access_token": token
    }
    
    try:
        print("[INSTAGRAM] Creating Reels container...")
        res = requests.post(url_container, data=payload, timeout=30)
        res_json = res.json()
        creation_id = res_json.get("id")
        if not creation_id:
            log_event("instagram", "FAILURE", f"Container Creation Error: {res_json}")
            return False
            
        # Poll container status (max 30 retries, wait 10s between checks -> 5 mins total)
        url_status = f"https://graph.facebook.com/{API_VERSION}/{creation_id}"
        status_payload = {
            "fields": "status_code",
            "access_token": token
        }
        
        for attempt in range(30):
            time.sleep(10)
            status_res = requests.get(url_status, params=status_payload, timeout=20)
            status_json = status_res.json()
            status_code = status_json.get("status_code")
            print(f"[INSTAGRAM] Reels Status Check {attempt+1}: {status_code}")
            if status_code == "FINISHED":
                break
            elif status_code == "ERROR":
                log_event("instagram", "FAILURE", f"Processing Error: {status_json}")
                return False
        else:
            log_event("instagram", "FAILURE", "Reels processing timeout.")
            return False

        # Publish the reel
        url_publish = f"https://graph.facebook.com/{API_VERSION}/{business_id}/media_publish"
        publish_payload = {
            "creation_id": creation_id,
            "access_token": token
        }
        pub_res = requests.post(url_publish, data=publish_payload, timeout=30)
        pub_json = pub_res.json()
        if pub_res.ok:
            log_event("instagram", "SUCCESS", f"Published Reel ID: {pub_json.get('id')}")
            return True
        else:
            log_event("instagram", "FAILURE", f"Publish API Error: {pub_json}")
    except Exception as e:
        log_event("instagram", "FAILURE", f"Request Exception: {e}")
        
    return False

def post_to_linkedin(settings, caption, media_path):
    log_event("linkedin", "SUCCESS", "LinkedIn post simulated successfully (API setup ready).")
    return True

def post_to_twitter(settings, caption, media_path):
    log_event("twitter", "SUCCESS", "Twitter post simulated successfully (API setup ready).")
    return True

def post_to_youtube(settings, title, description, media_path, job_data=None):
    if not media_path or not os.path.exists(media_path):
        log_event("youtube", "SKIPPED", "No valid media path provided for YouTube Shorts.")
        return False
        
    try:
        from src.youtube_uploader import upload_video
        
        # Ensure #Shorts is in the title or description
        if "#shorts" not in title.lower() and "#shorts" not in description.lower():
            title = title[:90] + " #Shorts"

        # Pass actual job categories for accurate tag selection
        job_categories = []
        if job_data:
            raw_cats = job_data.get("categories", job_data.get("category", []))
            if isinstance(raw_cats, str):
                raw_cats = [raw_cats]
            job_categories = [str(c).lower() for c in (raw_cats or [])]
            print(f"[YOUTUBE] Job categories from job_data: {job_categories}")

        video_id = upload_video(title, description, media_path, job_categories=job_categories)
        log_event("youtube", "SUCCESS", f"YouTube Shorts uploaded successfully! Video ID: {video_id}")
        return True
    except FileNotFoundError as e:
        log_event("youtube", "ERROR", f"YouTube Setup missing: {e}")
        print("\n=== YOUTUBE UPLOAD ERROR ===")
        print("You must generate a client_secret.json file from Google Cloud Console.")
        print("Please follow the setup instructions to enable YouTube Data API v3.")
        print("============================\n")
        return False
    except Exception as e:
        log_event("youtube", "ERROR", f"Failed to upload to YouTube: {e}")
        return False

def publish_to_social_platforms(job_data, post_url, banner_path=None, gif_path=None):
    """Main function called by post publishing pipeline to distribute content."""
    settings = load_social_settings()

    # Always check FB token age (warns if close to 60-day expiry)
    _check_fb_token_age()

    # Check if any platform is enabled
    enabled_platforms = [
        p for p in ["facebook", "instagram", "linkedin", "twitter", "youtube"]
        if settings.get(f"{p}_enabled")
    ]
    if not enabled_platforms:
        log_event("publisher", "SKIPPED", "No social media platforms are enabled.")
        return

    # Generate platform-specific UTM-tagged URLs for accurate GA4 attribution
    def _utm(base_url, source):
        sep = "&" if "?" in base_url else "?"
        return f"{base_url}{sep}utm_source={source}&utm_medium=social&utm_campaign=auto_post"

    fb_url  = _utm(post_url, "facebook")
    ig_url  = _utm(post_url, "instagram")
    yt_url  = _utm(post_url, "youtube")

    # Generate Captions using Gemini (use Facebook UTM as default for caption generation)
    log_event("publisher", "INFO", "Generating social media captions...")
    captions = generate_social_captions(job_data, fb_url)

    if not captions:
        log_event("publisher", "FAILURE", "Could not generate captions. Social posting aborted.")
        return

    # 1. Create the vertical MP4 video
    mp4_path = None
    try:
        from src.video_gen import create_animated_video
        mp4_path = create_animated_video(job_data, post_url=post_url, banner_path=banner_path)
    except Exception as ve:
        log_event("publisher", "ERROR", f"Failed to generate MP4: {ve}")

    # 2. Upload MP4 to WordPress to get public URL (needed for Instagram API)
    wp_video_id = None
    public_video_url = None
    if mp4_path and os.path.exists(mp4_path):
        try:
            from src.wp_publisher import upload_media, WP_URL, WP_USER, WP_PASS
            import base64
            print("[WP-MEDIA] Uploading MP4 to WordPress for temporary public link...")
            wp_video_id = upload_media(mp4_path, mime_type="video/mp4")
            if wp_video_id:
                auth_token = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
                r = requests.get(
                    f"{WP_URL.rstrip('/')}/wp-json/wp/v2/media/{wp_video_id}", 
                    headers={"Authorization": f"Basic {auth_token}"}, 
                    timeout=20
                )
                if r.status_code == 200:
                    public_video_url = r.json().get("source_url")
                    print(f"[WP-MEDIA] Public video link: {public_video_url}")
                else:
                    print(f"[WP-MEDIA] Failed to fetch media info: {r.status_code}")
            else:
                print("[WP-MEDIA] upload_media returned None — check WP credentials or file size.")
        except Exception as ue:
            log_event("publisher", "ERROR", f"Failed to upload MP4 to WordPress: {ue}")

    # MP4 (video) only for Facebook — never fallback to GIF or banner image
    fb_mp4 = mp4_path if (mp4_path and os.path.exists(mp4_path)) else None
    # GIF/banner fallback only used for platforms that accept images (future use)
    media_to_use = fb_mp4 or (gif_path if (gif_path and os.path.exists(gif_path)) else banner_path)

    # Facebook — video only, skip if no MP4
    if settings.get("facebook_enabled"):
        if fb_mp4:
            fb_caption = strip_markdown(captions.get("facebook", ""))
            post_to_facebook(settings, fb_caption, fb_mp4)
        else:
            log_event("facebook", "SKIPPED", "No MP4 video available — Facebook only posts videos, not photos/GIFs.")

    # Instagram Reels (requires public video url)
    if settings.get("instagram_enabled"):
        if public_video_url:
            ig_caption = strip_markdown(captions.get("instagram", "")).replace(fb_url, ig_url)
            post_to_instagram(settings, ig_caption, public_video_url)
        else:
            log_event("instagram", "SKIPPED", "No public video URL available for upload.")

    # LinkedIn
    if settings.get("linkedin_enabled"):
        post_to_linkedin(settings, captions.get("linkedin", ""), media_to_use)

    # Twitter
    if settings.get("twitter_enabled"):
        post_to_twitter(settings, captions.get("twitter", ""), media_to_use)

    # 3. Clean up the temporary video from WordPress hosting (wait 30s first to ensure Meta finishes download)
    if wp_video_id:
        try:
            print("[WP-MEDIA] Waiting 30 seconds for Meta API to finish fetching the video...")
            time.sleep(30)
            print(f"[WP-MEDIA] Cleaning up: Deleting temporary video ID {wp_video_id} from WordPress...")
            from src.wp_publisher import delete_media
            delete_media(wp_video_id)
        except Exception as de:
            print(f"[WP-MEDIA] Failed to delete media: {de}")

    # YouTube Shorts — upload AFTER Meta cleanup so we don't block it, but MP4 file is still on disk
    if settings.get("youtube_enabled"):
        yt_title = captions.get("youtube_title", "")
        yt_desc  = captions.get("youtube_description", "").replace(fb_url, yt_url)
        post_to_youtube(settings, yt_title, yt_desc, mp4_path or gif_path, job_data=job_data)


