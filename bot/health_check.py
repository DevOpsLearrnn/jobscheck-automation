import os, sys, json, glob, datetime

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=".env")
except ImportError:
    pass

BOT_DIR = os.path.abspath(".")
results = []

def ok(label, detail):              results.append(("OK  ", label, detail, None))
def warn(label, detail, action):    results.append(("WARN", label, detail, action))
def err(label, detail, action):     results.append(("ERR ", label, detail, action))
def skip(label, detail):            results.append(("SKIP", label, detail, None))


def check_facebook():
    marker = os.path.join(BOT_DIR, ".fb_token_set_date")
    token  = os.getenv("FB_ACCESS_TOKEN", "")
    if not token:
        err("Facebook Token", "FB_ACCESS_TOKEN not set in .env",
            "Set FB_ACCESS_TOKEN in .env and social_settings.json")
        return
    date_str = None
    if os.path.exists(marker):
        for enc in ("utf-8-sig", "utf-16", "utf-8"):
            try:
                with open(marker, "r", encoding=enc) as f:
                    date_str = f.read().strip()
                if date_str and date_str[0].isdigit():
                    break
                date_str = None
            except (UnicodeDecodeError, UnicodeError):
                continue
    if date_str:
        try:
            age = (datetime.datetime.now() - datetime.datetime.fromisoformat(date_str)).days
            rem = 60 - age
            if rem <= 0:
                err(f"FB/IG Token ({age}d old)", "TOKEN EXPIRED!",
                    "Renew FB_ACCESS_TOKEN via developers.facebook.com -> Graph API Explorer -> Extend Token")
            elif rem <= 10:
                warn(f"FB/IG Token ({age}d old)", f"~{rem}d left -- URGENT!",
                     "Renew NOW: developers.facebook.com -> Tools -> Access Token Debugger -> Extend")
            elif rem <= 20:
                warn(f"FB/IG Token ({age}d old)", f"~{rem}d left -- renew soon",
                     "Renew via Facebook Developer Console before it expires")
            else:
                ok(f"FB/IG Token ({age}d old)", f"~{rem}d remaining (60d total) -- healthy")
        except ValueError:
            warn("FB Token", f"Bad date in marker: '{date_str}'",
                 "Fix .fb_token_set_date -- must be YYYY-MM-DD")
    else:
        warn("Facebook Token", "Token present but no .fb_token_set_date marker",
             "Create .fb_token_set_date with today's date (YYYY-MM-DD) to track expiry")


def check_youtube_tokens():
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
    except ImportError:
        warn("YouTube Tokens", "google-auth not installed",
             "Run: pip install google-auth google-auth-oauthlib")
        return
    SCOPES = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube"
    ]
    token_files = sorted(glob.glob(os.path.join(BOT_DIR, "token*.json")))
    if not token_files:
        err("YouTube Tokens", "No token*.json files found",
            "Run youtube_login.bat to authenticate each YouTube account")
        return
    for tf in token_files:
        name = os.path.basename(tf)
        try:
            creds = Credentials.from_authorized_user_file(tf, SCOPES)
            if not creds.refresh_token:
                err(f"YouTube [{name}]", "NO refresh_token -- cannot auto-renew",
                    f"Re-run youtube_login.bat and re-login for this account")
                continue
            if creds.valid:
                now  = datetime.datetime.now(datetime.timezone.utc)
                mins = int((creds.expiry.replace(tzinfo=datetime.timezone.utc) - now).total_seconds() // 60) if creds.expiry else "?"
                ok(f"YouTube [{name}]", f"Valid, ~{mins} min left (refresh_token OK)")
            elif creds.expired and creds.refresh_token:
                try:
                    creds.refresh(Request())
                    with open(tf, "w") as f:
                        f.write(creds.to_json())
                    ok(f"YouTube [{name}]", "Was expired -> auto-refreshed and saved")
                except Exception as re_err:
                    err(f"YouTube [{name}]", f"Auto-refresh FAILED: {str(re_err)[:60]}",
                        f"Re-run youtube_login.bat to re-authenticate -- update {name}")
            else:
                warn(f"YouTube [{name}]", "Token state unclear",
                     f"Re-run youtube_login.bat to re-authenticate {name}")
        except Exception as e:
            err(f"YouTube [{name}]", f"Load error: {str(e)[:60]}",
                f"Delete {name} and re-run youtube_login.bat")


def check_gemini_keys():
    raw  = os.getenv("GEMINI_API_KEY", "")
    keys = [k.strip() for k in raw.replace(";", ",").split(",") if k.strip()]
    if not keys:
        err("Gemini API Keys", "GEMINI_API_KEY not set in .env",
            "Add GEMINI_API_KEY to .env (comma-separated for multiple keys)")
        return
    api_keys = [k for k in keys if k.startswith("AIzaSy")]
    aq_keys  = [k for k in keys if k.startswith("AQ.")]
    ok(f"Gemini Keys ({len(keys)} total)",
       f"{len(api_keys)} AIzaSy keys + {len(aq_keys)} AQ. OAuth tokens")
    if api_keys:
        try:
            from google import genai
            resp = genai.Client(api_key=api_keys[0]).models.generate_content(
                model="gemini-2.5-flash-lite", contents="Reply with one word: OK"
            )
            ok("Gemini live ping", f"Key[0] responding: '{resp.text.strip()[:25]}'")
        except Exception as e:
            msg = str(e)
            if "RESOURCE_EXHAUSTED" in msg or "429" in msg:
                warn("Gemini live ping", "Key[0] quota exhausted (bot will auto-rotate)",
                     "Add more Gemini API keys to .env if all exhausted")
            elif "INVALID" in msg or "400" in msg:
                err("Gemini live ping", f"Key[0] INVALID: {msg[:60]}",
                    "Replace first Gemini key in .env -- check aistudio.google.com")
            else:
                warn("Gemini live ping", msg[:60],
                     "Check Gemini API key at aistudio.google.com")


def check_wordpress():
    import requests as req, base64 as b64
    wp_url  = os.getenv("WP_URL", "")
    wp_user = os.getenv("WP_USER", "")
    wp_pass = os.getenv("WP_APP_PASSWORD", "")
    if not (wp_url and wp_user and wp_pass):
        err("WordPress", "WP_URL / WP_USER / WP_APP_PASSWORD not set",
            "Set all three in .env")
        return
    try:
        tok = b64.b64encode(f"{wp_user}:{wp_pass}".encode()).decode()
        r   = req.get(f"{wp_url.rstrip('/')}/wp-json/wp/v2/users/me",
                      headers={"Authorization": f"Basic {tok}"}, timeout=15)
        if r.status_code == 200:
            ok("WordPress", f"Authenticated as '{r.json().get('name','?')}' on {wp_url}")
        elif r.status_code == 401:
            err("WordPress", "Auth FAILED (401 Unauthorized)",
                "Regenerate App Password: WP Admin -> Users -> Profile -> Application Passwords -> update .env")
        else:
            warn("WordPress", f"Unexpected status {r.status_code}",
                 f"Check if {wp_url} is online and WP REST API is enabled")
    except Exception as e:
        err("WordPress", f"Connection failed: {str(e)[:60]}",
            f"Check WP_URL is reachable and WP_APP_PASSWORD is correct")


def check_gmail():
    eu = os.getenv("EMAIL_USER", "")
    ep = os.getenv("EMAIL_PASS", "")
    if not (eu and ep):
        skip("Gmail", "EMAIL_USER / EMAIL_PASS not set (email bot not used)")
        return
    try:
        import imaplib
        m = imaplib.IMAP4_SSL("imap.gmail.com", timeout=10)
        m.login(eu, ep.replace(" ", ""))
        m.logout()
        ok("Gmail (IMAP)", f"Login successful for {eu}")
    except Exception as e:
        msg = str(e).lower()
        if "application-specific" in msg or "invalid" in msg:
            err("Gmail (IMAP)", f"Login FAILED: {str(e)[:60]}",
                "New App Password: myaccount.google.com -> Security -> App passwords -> Mail")
        else:
            warn("Gmail (IMAP)", f"Connection issue: {str(e)[:60]}",
                 "Check IMAP is enabled in Gmail Settings and EMAIL_PASS is correct")


def check_youtube_secrets():
    secrets = sorted(glob.glob(os.path.join(BOT_DIR, "client_secret*.json")))
    if not secrets:
        err("YouTube Client Secrets", "No client_secret*.json found",
            "Download from Google Cloud Console -> APIs & Services -> Credentials -> OAuth 2.0 Client ID")
        return
    for sf in secrets:
        name = os.path.basename(sf)
        try:
            with open(sf, "r", encoding="utf-8") as f:
                data = json.load(f)
            cid = data.get("installed", data.get("web", {})).get("client_id", "?")
            ok(f"YT Client Secret [{name}]", f"Present -- client_id: {cid[:30]}...")
        except Exception as e:
            err(f"YT Client Secret [{name}]", f"Cannot read: {str(e)[:50]}",
                "Re-download from Google Cloud Console -> APIs & Services -> Credentials")


def check_visited_urls():
    path = os.path.join(BOT_DIR, "visited_urls.txt")
    if not os.path.exists(path):
        skip("visited_urls.txt", "Not found (will be created on first run)")
        return
    size_kb = os.path.getsize(path) / 1024
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            lines = sum(1 for _ in f)
    except Exception:
        lines = 0
    if size_kb > 500:
        warn("visited_urls.txt", f"{lines} URLs, {size_kb:.0f} KB -- getting large",
             "Archive old entries: keep last 2000 lines to avoid slowdown")
    else:
        ok("visited_urls.txt", f"{lines} URLs tracked, {size_kb:.0f} KB -- healthy")


def print_summary():
    icons = {"OK  ": "[OK]  ", "WARN": "[WARN]", "ERR ": "[ERR] ", "SKIP": "[SKIP]"}
    print()
    print("=" * 65)
    print("  JOBSCHECK BOT -- HEALTH CHECK SUMMARY")
    print("=" * 65)
    actions = []
    for code, label, detail, action in results:
        tag = icons.get(code, "      ")
        print(f"  {tag}  {label}")
        print(f"           {detail}")
        if action:
            actions.append((label, action))
    print()
    print("=" * 65)
    if not actions:
        print()
        print("  All systems healthy! Nothing to update.")
        print()
    else:
        print()
        print(f"  ACTION NEEDED ({len(actions)} item(s)):")
        print()
        for i, (label, action) in enumerate(actions, 1):
            print(f"  {i}. [{label}]")
            print(f"     -> {action}")
            print()
    print("=" * 65)
    print(f"  Checked at: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 65)
    print()


if __name__ == "__main__":
    print()
    print("JobsCheck Bot -- Running Health Check...")
    print("Checking all credentials, tokens, and API keys...")
    print()
    check_facebook()
    check_youtube_secrets()
    check_youtube_tokens()
    check_gemini_keys()
    check_wordpress()
    check_gmail()
    check_visited_urls()
    print_summary()