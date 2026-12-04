import os
import re
import html
import glob
import datetime
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Scopes needed for uploading a video to YouTube
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube"
]

# ══════════════════════════════════════════════════════════════════
# BASE TAGS — Har YouTube post mein rehenge (fixed, 208 chars with commas)
# User verified: 246 chars (user count), actual: 208 chars comma-joined
# BUDGET: Total 470 chars with commas → remaining ~262 chars for category tags
# ══════════════════════════════════════════════════════════════════
BASE_TAGS = [
    "free job alert", "govt jobs", "india jobs", "job alert", "job search",
    "jobs", "jobscheck", "jobsearch", "latest jobs 2026", "naukri",
    "recruitment 2026", "rojgar result", "sarkari naukri", "sarkari result",
    "shorts", "study motivation", "tips", "vacancy 2026"
]

# ══════════════════════════════════════════════════════════════════
# CATEGORY TAGS — Job type ke hisaab se dynamically add hote hain
# Priority order mein hain — jyada views wale pehle
# Total budget per category: ~262 chars (with commas)
# ══════════════════════════════════════════════════════════════════
CATEGORY_TAGS = {

    "banking": [
        "bank jobs", "ibps", "sbi recruitment", "bank po", "bank clerk",
        "banking exam", "bank vacancy 2026", "ibps po 2026", "sbi po",
        "bank exam 2026", "nabard", "rrb bank", "bank bharti",
        "banking jobs india", "sbi clerk", "bank apply online"
    ],

    "ssc": [
        "ssc", "ssc cgl", "ssc chsl", "ssc mts", "ssc gd",
        "ssc exam 2026", "ssc selection post 2026", "ssc je",
        "ssc cgl 2026", "staff selection commission", "ssc apply",
        "ssc bharti", "ssc result", "ssc admit card", "ssc news 2026"
    ],

    "railway": [
        "railway jobs", "rrb recruitment", "rrb alp", "railway group d",
        "rrb ntpc", "railway vacancy", "indian railway", "railway bharti"
    ],
    "defence": [
        "defence jobs", "indian army", "indian navy", "indian airforce",
        "agniveer", "nda", "crpf", "bsf", "cisf", "defence recruitment"
    ],
    "police": [
        "police jobs", "constable vacancy", "sub inspector", "si vacancy",
        "police bharti", "police recruitment", "daroga", "state police"
    ],
    "teaching": [
        "teaching jobs", "teacher vacancy", "ctet", "kvs", "nvs",
        "dsssb", "professor", "shikshak bharti", "tet exam"
    ],
    "medical": [
        "medical jobs", "nursing jobs", "staff nurse vacancy", "aiims",
        "esic", "pharmacist", "doctor vacancy", "paramedical jobs"
    ],
    "upsc": [
        "upsc", "ias", "ips", "civil services", "upsc recruitment",
        "upsc prelims", "upsc mains", "upsc vacancy"
    ],
    "state": [
        "state psc", "state govt jobs", "vidhan sabha",
        "secretariat jobs", "state public service"
    ],
    "gulf": [
        "gulf jobs", "abroad jobs", "international jobs", "dubai jobs",
        "saudi arabia jobs", "kuwait jobs", "oman jobs", "qatar jobs",
        "gulf vacancy", "overseas jobs", "foreign jobs india",
        "dubai recruitment"
    ],
    "engineering": [
        "engineering jobs", "junior engineer", "assistant engineer",
        "iti jobs", "diploma jobs", "gate", "btech jobs"
    ],
    
    # Qualification based
    "10th_pass": [
        "10th pass jobs", "matric pass vacancy",
        "10th pass sarkari naukri", "after 10th jobs",
        "10th pass govt jobs", "high school jobs"
    ],
    "12th_pass": [
        "12th pass jobs", "inter pass vacancy",
        "12th pass sarkari naukri", "after 12th jobs",
        "12th pass govt jobs", "intermediate jobs"
    ],
    "graduate": [
        "graduate jobs", "graduation vacancy", "ba bsc bcom",
        "degree jobs", "graduate sarkari naukri", "any graduate"
    ],

    # Private company jobs — Indian private sector
    "private": [
        "private jobs", "private company", "private sector",
        "mnc jobs india", "it jobs", "corporate jobs",
        "private job alert", "fresher jobs", "experienced jobs"
    ],

    # International / abroad jobs — non-Gulf foreign countries
    "international": [
        "international jobs", "abroad jobs", "foreign jobs",
        "work abroad", "overseas jobs india", "work from abroad",
        "global jobs", "multinational jobs", "expat jobs"
    ],

    # Default fallback — general high-reach tags
    "general": [
        "job vacancy", "new recruitment", "apply online",
        "latest jobs", "hiring now", "job updates"
    ]
}

# Keywords for auto-detecting job category from title ONLY
# IMPORTANT: Description is NOT used — Gemini adds govt hashtags even for private jobs
# causing false positives. Only YouTube title (clean, short) is used.
CATEGORY_KEYWORDS = {
    "banking":     ["bank", "ibps", "sbi", "nabard", "rbi", "banking", "bank po", "pnb", "bob", "canara", "rrb bank"],
    "ssc":         ["ssc", "staff selection", "cgl", "chsl", "mts", "ssc gd", "ssc je", "ssc cpo", "ssc selection post"],
    "railway":     ["railway", "rrb", "ntpc", "rail", "loco pilot", "station master", "group d"],
    "defence":     ["army", "navy", "airforce", "agniveer", "defence", "military", "sainik", "soldier", "crpf", "bsf", "cisf", "itbp", "nda", "cds"],
    "police":      ["police", "constable", "sub inspector", "si vacancy", "daroga"],
    "teaching":    ["teacher", "tet", "ctet", "kvs", "nvs", "dsssb", "shikshak", "professor", "lecturer"],
    "medical":     ["nurse", "nursing", "doctor", "aiims", "esic", "hospital", "medical", "gnm", "paramedic", "pharmacist"],
    "upsc":        ["upsc", "ias", "ips", "civil services", "collector", "magistrate", "prelims", "mains"],
    "state":       ["psc", "rajya", "vidhan", "secretariat", "state public service"],
    "gulf":        ["gulf", "dubai", "saudi", "kuwait", "oman", "qatar"],
    "international": ["abroad", "overseas", "mexico", "usa", "uk", "singapore", "canada", "australia", "germany", "europe"],
    "engineering": ["engineer", "junior engineer", "ae recruitment", "iti", "diploma", "gate", "electrical", "mechanical"],
    "10th_pass":   ["10th pass", "matric pass", "matriculation", "10 pass"],
    "12th_pass":   ["12th pass", "inter pass", "intermediate pass", "12 pass", "higher secondary"],
    "graduate":    ["graduate", "graduation", "any degree", "degree holder"],
    # Private company detection — matched FIRST if score >= 1
    "private":     ["private", "startup", "mnc", "pvt ltd", "pvt.", "inc.", "corp.", "technologies", "solutions", "services", "limited"],
}

# Playlist name to assign (must exist on the channel)
YOUTUBE_PLAYLIST_NAME = "Vacancy"


# ══════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ══════════════════════════════════════════════════════════════════

def _sanitize_tag(tag):
    """Remove HTML entities and invalid characters from a single tag.
    
    YouTube API rules:
    - No commas (they split the tag array on the API side → invalidTags error)
    - No < > & " \ | / characters
    - Max 100 characters per tag
    """
    tag = html.unescape(tag)
    # Remove characters that YouTube API rejects (commas cause invalidTags!)
    tag = re.sub(r'[<>&"\\|/,]', '', tag)
    tag = tag.strip()
    tag = re.sub(r'\s+', ' ', tag)
    # Hard cap: YouTube rejects individual tags over 100 chars
    tag = tag[:100].strip()
    return tag


def _sanitize_title(title):
    """Remove HTML entities and invalid special characters from a YouTube title."""
    title = html.unescape(title)
    title = re.sub(r'[<>]', '', title)
    title = title.strip()
    return title


def _detect_category(title):
    """
    ONLY YouTube title se category detect karo.
    Description use nahi hogi — Gemini TRENDING TAGS add karta hai
    (jisme #govtjobs, #sarkariresult hote hain) jo private jobs pe bhi
    false positives dete hain.
    """
    text = title.lower()
    best_category = "general"
    best_score = 0

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = sum(1 for kw in keywords if kw in text)
        if score > best_score:
            best_score = score
            best_category = category

    print(f"[YOUTUBE] Category detected from title: '{best_category}' (score: {best_score})")
    return best_category


# WordPress category name → YouTube tag category mapping
_WP_CAT_MAP = {
    # Govt categories
    "all india govt jobs":  "general",
    "central govt jobs":    "general",
    "state govt jobs":      "state",
    "ssc jobs":             "ssc",
    "railway jobs":         "railway",
    "bank jobs":            "banking",
    "defence jobs":         "defence",
    "police jobs":          "police",
    "teaching jobs":        "teaching",
    "medical jobs":         "medical",
    "upsc jobs":            "upsc",
    "engineering jobs":     "engineering",
    # Private / International
    "private jobs":         "private",
    "it jobs":              "private",
    "mnc jobs":             "private",
    "gulf jobs":            "gulf",
    "international jobs":   "international",
    "abroad jobs":          "international",
    "work from home":       "private",
    # Education / qualification
    "10th pass jobs":       "10th_pass",
    "12th pass jobs":       "12th_pass",
    "graduation jobs":      "graduate",
    "diploma jobs":         "engineering",
}


def _extract_dynamic_tags(title):
    """
    Extract company name and position from title to create specific tags.
    Example: 'BEML Officer (Safety) Recruitment 2026 | Apply Online' 
    -> 'beml', 'beml recruitment 2026', 'officer safety'
    """
    import re
    # Remove common filler words and characters
    clean_title = re.sub(r'(?i)(recruitment|vacancy|apply online|notification|out|jobs?|#shorts|\||[-_!:\[\]\(\)])', ' ', title)
    clean_title = re.sub(r'\s+', ' ', clean_title).strip()
    words = [w for w in clean_title.split() if w.lower() not in ['for', 'the', 'and', 'of', 'in', '2026', '2025']]
    
    dynamic_tags = []
    if len(words) >= 1:
        comp = words[0].lower()
        dynamic_tags.append(comp) # Company name
        dynamic_tags.append(f"{comp} recruitment 2026") # Company recruitment
    if len(words) >= 2:
        # Try to get position (word 2 and 3)
        position = " ".join(words[1:min(4, len(words))]).lower()
        dynamic_tags.append(position)
        dynamic_tags.append(f"{words[0].lower()} {position}")
    
    return dynamic_tags

def _build_tags(title, description="", job_categories=None):
    """
    BASE_TAGS + Dynamic Title Tags + category-specific tags build karo.
    Total comma-joined length <= 470 chars rakho.

    Priority order:
    1. Dynamic Tags (Company & Position extracted from title)
    2. job_categories (WordPress categories from job_data) — most accurate
    3. title-only keyword detection — fallback
    4. 'general' — last resort
    """
    TOTAL_BUDGET = 470
    BASE_BUDGET  = len(",".join(BASE_TAGS))

    # Step 1: Extract dynamic tags (Company / Position)
    title_tags = _extract_dynamic_tags(title)

    # Step 2: WordPress categories se category determine karo
    category = None
    if job_categories:
        for wp_cat in job_categories:
            mapped = _WP_CAT_MAP.get(wp_cat.lower())
            if mapped:
                category = mapped
                print(f"[YOUTUBE] Category from WP categories '{wp_cat}': '{mapped}'")
                break

    # Step 3: Fallback to title-only keyword detection
    if not category:
        category = _detect_category(title)

    cat_tags = CATEGORY_TAGS.get(category, CATEGORY_TAGS["general"])

    # Combine Dynamic Tags + Category Tags for selection
    priority_tags = title_tags + cat_tags

    # Fill remaining budget
    remaining = TOTAL_BUDGET - BASE_BUDGET
    selected_extra_tags = []
    for tag in priority_tags:
        clean = _sanitize_tag(tag)
        if not clean or clean.lower() in [t.lower() for t in selected_extra_tags]:
            continue
        cost = 1 + len(clean)  # comma + tag chars
        if remaining - cost >= 0:
            selected_extra_tags.append(clean)
            remaining -= cost
        else:
            break

    # Combine and deduplicate with BASE_TAGS
    all_tags = selected_extra_tags + BASE_TAGS
    seen = set()
    final_tags = []
    for tag in all_tags:
        clean = _sanitize_tag(tag)
        if clean and clean.lower() not in seen:
            seen.add(clean.lower())
            final_tags.append(clean)

    total_chars = len(",".join(final_tags))
    print(f"[YOUTUBE] Category='{category}' | Cat-tags added ({len(selected_extra_tags)}): {selected_extra_tags}")
    print(f"[YOUTUBE] Final tags: {len(final_tags)} tags | {total_chars} chars (limit: 470)")
    return final_tags



def get_authenticated_service(client_secret_path, token_path):
    """
    Authenticate the user and return a youtube service object for a specific client secret.
    Auto-refreshes expired tokens using refresh_token. If refresh_token is missing,
    raises a clear error indicating manual re-login is needed.
    """
    import datetime
    creds = None

    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print(f"[YOUTUBE] ⚠️  Access token expired. Auto-refreshing using refresh_token...")
            try:
                creds.refresh(Request())
                # Save refreshed token back to file
                with open(token_path, "w") as token_file:
                    token_file.write(creds.to_json())
                print(f"[YOUTUBE] ✅ Token refreshed and saved to {os.path.basename(token_path)}")
            except Exception as refresh_err:
                raise Exception(
                    f"🛑 YouTube token refresh FAILED for {os.path.basename(token_path)}.\n"
                    f"Error: {refresh_err}\n"
                    f"⚠️  ACTION NEEDED: Re-run 'python youtube_login.bat' locally and update "
                    f"the YOUTUBE_TOKEN_JSON secret in GitHub."
                )
        elif creds and not creds.refresh_token:
            raise Exception(
                f"🛑 YouTube token for {os.path.basename(token_path)} has NO refresh_token.\n"
                f"⚠️  ACTION NEEDED: Re-run 'python youtube_login.bat' locally and update "
                f"the YOUTUBE_TOKEN_JSON secret in GitHub."
            )
        else:
            if not os.path.exists(client_secret_path):
                raise FileNotFoundError(f"{os.path.basename(client_secret_path)} not found!")

            flow = InstalledAppFlow.from_client_secrets_file(client_secret_path, SCOPES)
            print(f"[YOUTUBE] Need to login for {os.path.basename(client_secret_path)}. Check browser...")
            creds = flow.run_local_server(port=0)

            with open(token_path, "w") as token_file:
                token_file.write(creds.to_json())
    else:
        # Token valid — log expiry time for monitoring
        if creds.expiry:
            now = datetime.datetime.now(datetime.timezone.utc)
            remaining = (creds.expiry.replace(tzinfo=datetime.timezone.utc) - now).total_seconds()
            print(f"[YOUTUBE] ✅ Token valid (expires in {int(remaining//60)} min)")

    return build("youtube", "v3", credentials=creds)


def get_playlist_id(youtube, playlist_name):
    """Finds the playlist ID by name from the channel's playlists."""
    try:
        request = youtube.playlists().list(part="snippet", mine=True, maxResults=50)
        response = request.execute()
        for item in response.get("items", []):
            if item["snippet"]["title"].lower() == playlist_name.lower():
                return item["id"]
    except Exception as e:
        print(f"[YOUTUBE] Could not fetch playlists: {e}")
    return None


def add_to_playlist(youtube, video_id, playlist_id):
    """Adds a video to a specific playlist."""
    try:
        youtube.playlistItems().insert(
            part="snippet",
            body={
                "snippet": {
                    "playlistId": playlist_id,
                    "resourceId": {"kind": "youtube#video", "videoId": video_id}
                }
            }
        ).execute()
        print(f"[YOUTUBE] ✅ Added to playlist '{YOUTUBE_PLAYLIST_NAME}' (ID: {playlist_id})")
    except Exception as e:
        print(f"[YOUTUBE] Could not add to playlist: {e}")


def upload_video(title, description, file_path, tags=None, job_categories=None):
    """
    Uploads a video to YouTube using available client_secret files.
    If one account runs out of quota, it automatically moves to the next.
    Schedules the video to go public 30 minutes after upload.

    Tags are dynamically built:
      - BASE_TAGS (fixed, always present) ~208 chars
      - Category-specific tags: from job_categories (WP) > title detection > general
      - Total comma-joined length capped at 470 chars
    """
    # Sanitize title
    title = _sanitize_title(title)

    # Build dynamic tags (base + category-specific)
    if tags is None:
        final_tags = _build_tags(title, description, job_categories=job_categories)
    else:
        # Custom tags passed — sanitize only
        final_tags = []
        seen = set()
        for tag in tags:
            clean = _sanitize_tag(tag)
            if clean and clean.lower() not in seen:
                seen.add(clean.lower())
                final_tags.append(clean)


    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Video file not found: {file_path}")

    bot_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")

    # Find all client_secret*.json files and sort them
    secret_files = sorted(glob.glob(os.path.join(bot_dir, "client_secret*.json")))

    if not secret_files:
        raise FileNotFoundError(
            "No client_secret.json files found! "
            "Please create an OAuth 2.0 Client ID in Google Cloud Console and save it in the bot/ directory."
        )

    last_error = None

    for secret_path in secret_files:
        filename = os.path.basename(secret_path)
        token_filename = filename.replace("client_secret", "token")
        token_path = os.path.join(bot_dir, token_filename)

        print(f"[YOUTUBE] Trying account using: {filename}")

        try:
            youtube = get_authenticated_service(secret_path, token_path)

            # Schedule: 5 minutes from now
            publish_at = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")

            body = {
                "snippet": {
                    "title": title[:100],
                    "description": description[:5000],
                    "tags": final_tags,
                    "categoryId": "27",              # 27 = Education
                    "defaultLanguage": "hi",
                    "defaultAudioLanguage": "hi"
                },
                "status": {
                    "privacyStatus": "private",
                    "publishAt": publish_at,
                    "selfDeclaredMadeForKids": False,
                    "madeForKids": False,
                    "containsSyntheticMedia": True   # AI-generated content disclosure
                }
            }

            media = MediaFileUpload(file_path, chunksize=-1, resumable=True)

            request = youtube.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            print(f"[YOUTUBE] Uploading '{title}'...")

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status:
                    print(f"[YOUTUBE] Uploaded {int(status.progress() * 100)}%")

            video_id = response.get('id')
            print(f"[YOUTUBE] Upload Complete! Video ID: {video_id} (Using {filename})")
            print(f"[YOUTUBE] ⏰ Scheduled to go public at: {publish_at}")

            # Add to Vacancy playlist
            playlist_id = get_playlist_id(youtube, YOUTUBE_PLAYLIST_NAME)
            if playlist_id:
                add_to_playlist(youtube, video_id, playlist_id)
            else:
                print(f"[YOUTUBE] Playlist '{YOUTUBE_PLAYLIST_NAME}' not found — skipping playlist add.")

            # For YouTube Shorts, the API does NOT support setting custom thumbnails.
            # YouTube will automatically pick a random frame from the video for Shorts uploaded via API.

            return video_id

        except HttpError as e:
            error_reason = ""
            if e.error_details:
                error_reason = e.error_details[0].get("reason", "")

            if "quotaExceeded" in str(e) or "accessNotConfigured" in str(e) or error_reason in ("accessNotConfigured", "quotaExceeded"):
                print(f"[YOUTUBE] WARNING: Quota exceeded or API disabled on {filename}. Switching to next account...")
                last_error = e
                continue
            else:
                raise e
        except Exception as e:
            print(f"[YOUTUBE] WARNING: Failed to use {filename}: {e}. Switching to next account...")
            last_error = e
            continue

    # All accounts failed
    if last_error:
        raise Exception(f"All {len(secret_files)} YouTube accounts failed. Last error: {last_error}")
    else:
        raise Exception("Failed to upload to YouTube. Check your client_secret.json files.")
