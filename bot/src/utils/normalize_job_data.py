"""
src/utils/normalize_job_data.py
Converts raw scrape dicts from any tier into a standardised job dict.
Also handles:
 - apply-link cross-check (detects login/signup walls)
 - source_tier tagging
 - company logo fetch via Clearbit API (fast, no scraping needed)
 - auto-tagging: Gulf / WFH / Part-time
"""
import os
import re
import hashlib
import requests
from datetime import datetime
from typing import Optional
from urllib.parse import urlparse

# Force IPv4 resolution patch at startup
try:
    import src.utils.ipv4_patch
except ImportError:
    try:
        import ipv4_patch
    except ImportError:
        pass

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGOS_DIR = os.path.join(_PROJECT_ROOT, "logos")
os.makedirs(LOGOS_DIR, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

# ------------------------------------------------------------------
# Apply-link health check
# ------------------------------------------------------------------
_BAD_PATTERNS = [
    r"linkedin\.com/(login|signup|authwall|checkpoint)",
    r"linkedin\.com/comm/jobs/view",   # comm/ redirects to login
    r"accounts\.google\.com",
    r"login\.microsoftonline\.com",
    r"glassdoor\.com/member",
    r"naukri\.com/login",
    r"indeed\.com/account",
    r"bayt\.com/login",
    r"naukrigulf\.com/member",
    r"(facebook|twitter|instagram)\.com/(login|signup)",
]
_BAD_RE = re.compile("|".join(_BAD_PATTERNS), re.IGNORECASE)

# LinkedIn public job view URLs ARE valid (no login required for viewing)
_LINKEDIN_JOB_VIEW_RE = re.compile(
    r"linkedin\.com/jobs/view/", re.IGNORECASE
)

def is_bad_apply_link(url: str) -> bool:
    if not url or url in ("Not Mentioned", "javascript:void(0)", "#", ""):
        return True
    # LinkedIn /jobs/view/ URLs are public — NOT a bad link
    if _LINKEDIN_JOB_VIEW_RE.search(url):
        return False
    return bool(_BAD_RE.search(url))


def sanitize_apply_link(apply_url: str, source_url: str) -> str:
    """
    Returns the best available apply link:
    - If apply_url is valid (not a login wall) → use it
    - If source URL is a LinkedIn /jobs/view/ → use source_url directly (it IS the apply page)
    - Otherwise fall back to source_url if valid
    """
    # If source URL is a LinkedIn job view page, it is the canonical apply link
    if source_url and _LINKEDIN_JOB_VIEW_RE.search(source_url):
        # Clean to the canonical URL (remove tracking params)
        clean_source = source_url.split("?")[0].split("&")[0].rstrip("/")
        if not is_bad_apply_link(apply_url):
            # Prefer the extracted direct apply URL if it's from LinkedIn or a company site
            return apply_url.strip()
        print(f"[LINK] LinkedIn job source — using canonical job URL as apply link")
        return clean_source

    if not is_bad_apply_link(apply_url):
        return apply_url.strip()
    print(f"[LINK] Extracted apply link is a login/signup wall. Falling back to Source URL: {source_url}")
    if not is_bad_apply_link(source_url):
        print(f"[LINK] Using public source URL: {source_url}")
        return source_url.strip()
    print("[LINK] Both apply_url and source_url are bad. No apply link available.")
    return ""


# ------------------------------------------------------------------
# Logo fetch — Clearbit API (primary) → Google favicon (fallback)
# ------------------------------------------------------------------
def _company_domain_from_name(company_name: str) -> str:
    """
    Guess a company domain from its name for Clearbit lookup.
    E.g. "RSM Global" → "rsm.global", "Flipkart" → "flipkart.com"
    """
    # Known domain overrides
    KNOWN = {
        # Big Tech
        "google": "google.com",
        "microsoft": "microsoft.com",
        "apple": "apple.com",
        "amazon": "amazon.com",
        "meta": "meta.com",
        "facebook": "facebook.com",
        "netflix": "netflix.com",
        "zoom": "zoom.us",
        "salesforce": "salesforce.com",
        "oracle": "oracle.com",
        "ibm": "ibm.com",
        "intel": "intel.com",
        "nvidia": "nvidia.com",
        "adobe": "adobe.com",
        "sap": "sap.com",
        "servicenow": "servicenow.com",
        "workday": "workday.com",
        "atlassian": "atlassian.com",
        "slack": "slack.com",
        "twitter": "twitter.com",
        "linkedin": "linkedin.com",
        "uber": "uber.com",
        "airbnb": "airbnb.com",
        "spotify": "spotify.com",
        "paypal": "paypal.com",
        "stripe": "stripe.com",
        "shopify": "shopify.com",
        "dropbox": "dropbox.com",
        "hubspot": "hubspot.com",
        # Consulting / Big4
        "deloitte": "deloitte.com",
        "pwc": "pwc.com",
        "price waterhouse": "pwc.com",
        "ernst & young": "ey.com",
        "ey": "ey.com",
        "kpmg": "kpmg.com",
        "bain": "bain.com",
        "mckinsey": "mckinsey.com",
        "bcg": "bcg.com",
        "boston consulting": "bcg.com",
        "accenture": "accenture.com",
        "capgemini": "capgemini.com",
        "cognizant": "cognizant.com",
        "rsm": "rsm.global",
        # Indian IT
        "tcs": "tcs.com",
        "tata consultancy": "tcs.com",
        "infosys": "infosys.com",
        "wipro": "wipro.com",
        "hcl": "hcltech.com",
        "tech mahindra": "techmahindra.com",
        "mphasis": "mphasis.com",
        "hexaware": "hexaware.com",
        "l&t technology": "ltts.com",
        "mindtree": "mindtree.com",
        "persistent": "persistent.com",
        "niit": "niit.com",
        "zensar": "zensar.com",
        # Indian conglomerates / finance
        "reliance": "ril.com",
        "hdfc": "hdfc.com",
        "icici": "icicibank.com",
        "sbi": "sbi.co.in",
        "axis bank": "axisbank.com",
        "kotak": "kotak.com",
        "bajaj": "bajajfinserv.in",
        "adani": "adani.com",
        "tata": "tata.com",
        "mahindra": "mahindra.com",
        "larsen": "lntecc.com",
        "l&t": "larsentoubro.com",
        "godrej": "godrej.com",
        "aditya birla": "adityabirla.com",
        "flipkart": "flipkart.com",
        "zomato": "zomato.com",
        "swiggy": "swiggy.com",
        "byju": "byjus.com",
        "ola": "olacabs.com",
        "paytm": "paytm.com",
        "phonepe": "phonepe.com",
        # Pharma / Healthcare
        "parexel": "parexel.com",
        "iqvia": "iqvia.com",
        "syneos": "syneoshealth.com",
        "covance": "covance.com",
        "icon plc": "iconplc.com",
        "piramal": "piramal.com",
        "sun pharma": "sunpharma.com",
        "cipla": "cipla.com",
        "dr reddy": "drreddys.com",
        "lupin": "lupinpharmaceuticals.com",
        "biocon": "biocon.com",
        "astrazeneca": "astrazeneca.com",
        "pfizer": "pfizer.com",
        "novartis": "novartis.com",
        # Gulf / Middle East
        "adnoc": "adnoc.ae",
        "neom": "neom.com",
        "aramco": "aramco.com",
        "emirates": "emirates.com",
        "qatar airways": "qatarairways.com",
        "etihad": "etihad.com",
        "mered": "mered.com",
        "zaintech": "zaintech.com",
        "penta consulting": "penta.net",
        "naukrigulf": "naukrigulf.com",
    }
    slug = company_name.lower().strip()
    for key, domain in KNOWN.items():
        if key in slug:
            return domain
    # Generic guess: first word + .com
    first_word = re.sub(r"[^a-z0-9]", "", slug.split()[0]) if slug.split() else ""
    return f"{first_word}.com" if first_word else ""


def _generate_initials_logo(company_name: str) -> Optional[str]:
    """
    Last-resort fallback: generate a clean initials-based logo using PIL.
    Always succeeds if PIL is available.
    Returns path to generated PNG.
    """
    try:
        from PIL import Image, ImageDraw, ImageFont
        import hashlib

        # Pick a deterministic but varied color from company name
        hash_val = int(hashlib.md5(company_name.encode()).hexdigest()[:6], 16)
        hue = hash_val % 360
        # Convert HSL-ish to RGB (simplified)
        palette = [
            (41, 128, 185),   # Blue
            (39, 174, 96),    # Green
            (142, 68, 173),   # Purple
            (230, 126, 34),   # Orange
            (231, 76, 60),    # Red
            (26, 188, 156),   # Teal
            (52, 73, 94),     # Dark slate
            (243, 156, 18),   # Yellow
        ]
        bg_color = palette[hash_val % len(palette)]

        # Extract initials (up to 2 chars) - support alphanumeric initials (e.g. 3M)
        company_name_clean = company_name.strip()
        words = [w for w in company_name_clean.upper().split() if w.isalnum()]
        if len(words) >= 2:
            initials = words[0][0] + words[1][0]
        elif words:
            initials = words[0][:2]
        else:
            initials = company_name_clean[:2].upper()

        # Create 200x200 image
        img = Image.new('RGB', (200, 200), color=bg_color)
        draw = ImageDraw.Draw(img)

        # Draw circle background
        draw.ellipse([10, 10, 190, 190], fill=bg_color)

        # Draw initials text - load font dynamically across all OS platforms
        try:
            from src.utils.font_helper import get_best_font
            font = get_best_font(size=80, bold=True)
        except Exception:
            try:
                from font_helper import get_best_font
                font = get_best_font(size=80, bold=True)
            except Exception:
                font = ImageFont.load_default()

        # Center text
        try:
            bbox = draw.textbbox((0, 0), initials, font=font)
            tw = bbox[2] - bbox[0]
            th = bbox[3] - bbox[1]
        except Exception:
            tw, th = len(initials) * 40, 70
        tx = (200 - tw) // 2
        ty = (200 - th) // 2
        draw.text((tx, ty), initials, font=font, fill=(255, 255, 255))

        safe_name = re.sub(r"[^a-zA-Z0-9]", "_", company_name)[:40]
        fname = f"{safe_name}_initials.png"
        fpath = os.path.join(LOGOS_DIR, fname)
        img.save(fpath, "PNG")
        print(f"[LOGO] Generated initials logo: {fname}")
        return fpath
    except Exception as e:
        print(f"[LOGO] Initials logo generation failed: {e}")
        return None


def fetch_logo_clearbit(company_name: str, apply_url: str = "") -> Optional[str]:
    """
    Fetch company logo using a multi-tier fallback chain:
    1. Clearbit Logo API (logo.clearbit.com/{domain}) — best quality
    2. Google Favicon service (sz=128)
    3. Brandfetch CDN (cdn.brandfetch.io)
    4. og:image from company homepage (last web fallback)
    5. PIL-generated initials logo (absolute last resort — always works)
    Returns local file path of saved logo.
    """
    if not company_name:
        return None

    safe_name = re.sub(r"[^a-zA-Z0-9]", "_", company_name)[:40]

    # Try to get domain from apply URL first, then guess from name
    domain = ""
    if apply_url and "linkedin.com" not in apply_url:
        try:
            parsed = urlparse(apply_url)
            domain = parsed.netloc.replace("www.", "").strip()
        except Exception:
            pass

    # Ignore domains that belong to common applicant tracking systems (ATS) or hosting pages
    _ATS_KEYWORDS = [
        "workday", "workdaysite", "greenhouse.io", "lever.co", "smartrecruiters", 
        "icims", "jobvite", "brassring", "taleo", "oraclecloud", "successfactors", 
        "adp.com", "ashbyhq", "bamboohr", "breezy.hr", "recruitee", "workable.com",
        "force.com", "my.site.com", "pageuppeople", "jobdiva", "bullhorn"
    ]
    if domain and any(ats in domain.lower() for ats in _ATS_KEYWORDS):
        print(f"[LOGO] Apply URL contains third-party ATS domain '{domain}' - bypassing for company name lookup.")
        domain = ""

    if not domain:
        domain = _company_domain_from_name(company_name)

    # --- TIER 1: Clearbit Logo API (DEPRECATED/DEAD) ---
    # if domain:
    #     clearbit_url = f"https://logo.clearbit.com/{domain}"
    #     try:
    #         res = requests.get(clearbit_url, timeout=8, headers=HEADERS)
    #         if res.status_code == 200 and len(res.content) > 500:
    #             fname = f"{safe_name}_{hashlib.md5(domain.encode()).hexdigest()[:8]}.png"
    #             fpath = os.path.join(LOGOS_DIR, fname)
    #             if not os.path.exists(fpath):
    #                 with open(fpath, "wb") as f:
    #                     f.write(res.content)
    #                 print(f"[LOGO] ✅ Clearbit logo saved: {fname}")
    #             else:
    #                 print(f"[LOGO] Using cached: {fname}")
    #             return fpath
    #     except Exception as e:
    #         pass # Suppress ugly NameResolutionError

    # --- TIER 2: Google Favicon (sz=128, always works) ---
    if domain:
        try:
            favicon_url = f"https://www.google.com/s2/favicons?domain={domain}&sz=128"
            res2 = requests.get(favicon_url, timeout=8, headers=HEADERS)
            if res2.status_code == 200 and len(res2.content) > 500:  # >500 bytes = real icon
                # Ignore the default blue globe favicon returned when domain doesn't exist
                content_hash = hashlib.md5(res2.content).hexdigest()
                if content_hash == "b8a0bf372c762e966cc99ede8682bc71":
                    print(f"[LOGO] Google favicon returned fallback globe icon for {domain}. Skipping Tier 2.")
                else:
                    fname = f"{safe_name}_fav_{hashlib.md5(domain.encode()).hexdigest()[:8]}.png"
                    fpath = os.path.join(LOGOS_DIR, fname)
                    if not os.path.exists(fpath):
                        with open(fpath, "wb") as f:
                            f.write(res2.content)
                        print(f"[LOGO] ✅ Google favicon saved: {fname}")
                    return fpath
        except Exception as e:
            print(f"[LOGO] Google favicon fallback failed: {e}")

    # --- TIER 3: Brandfetch CDN ---
    if domain:
        try:
            # Brandfetch provides logos via CDN — no API key required
            domain_clean = domain.replace(".", "-")
            brandfetch_url = f"https://cdn.brandfetch.io/{domain}/w/400/h/400?c=1idp92EjDSm_cLuiFO0"
            res3 = requests.get(brandfetch_url, timeout=10, headers=HEADERS)
            if res3.status_code == 200 and len(res3.content) > 500:
                fname = f"{safe_name}_bf_{hashlib.md5(domain.encode()).hexdigest()[:8]}.png"
                fpath = os.path.join(LOGOS_DIR, fname)
                if not os.path.exists(fpath):
                    with open(fpath, "wb") as f:
                        f.write(res3.content)
                    print(f"[LOGO] ✅ Brandfetch logo saved: {fname}")
                return fpath
        except Exception as e:
            print(f"[LOGO] Brandfetch failed for {domain}: {e}")

    # --- TIER 4: og:image from company homepage ---
    if domain:
        try:
            home_url = f"https://{domain}"
            resp4 = requests.get(home_url, timeout=10, headers=HEADERS)
            if resp4.status_code == 200:
                # Look for og:image or apple-touch-icon
                og_match = re.search(
                    r'<meta[^>]+(?:property=["\']og:image["\']|name=["\']twitter:image["\'])[^>]+content=["\']([^"\']+)["\']',
                    resp4.text, re.IGNORECASE
                )
                if not og_match:
                    og_match = re.search(
                        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property=["\']og:image["\']|name=["\']twitter:image["\'])',
                        resp4.text, re.IGNORECASE
                    )
                if not og_match:
                    # Try apple-touch-icon
                    og_match = re.search(
                        r'<link[^>]+rel=["\']apple-touch-icon["\'][^>]+href=["\']([^"\']+)["\']',
                        resp4.text, re.IGNORECASE
                    )
                if og_match:
                    img_url = og_match.group(1).strip()
                    if not img_url.startswith("http"):
                        img_url = f"https://{domain}{img_url}"
                    img_res = requests.get(img_url, timeout=10, headers=HEADERS)
                    if img_res.status_code == 200 and len(img_res.content) > 1000:
                        ext = img_url.rsplit(".", 1)[-1].split("?")[0].lower()
                        if ext not in ("png", "jpg", "jpeg", "webp", "ico"):
                            ext = "png"
                        fname = f"{safe_name}_og_{hashlib.md5(domain.encode()).hexdigest()[:8]}.{ext}"
                        fpath = os.path.join(LOGOS_DIR, fname)
                        if not os.path.exists(fpath):
                            with open(fpath, "wb") as f:
                                f.write(img_res.content)
                            print(f"[LOGO] ✅ og:image saved: {fname}")
                        return fpath
        except Exception as e:
            print(f"[LOGO] og:image fallback failed for {domain}: {e}")

    # --- TIER 5: PIL-generated initials logo (ALWAYS WORKS) ---
    print(f"[LOGO] All web sources failed for '{company_name}' — generating initials logo.")
    return _generate_initials_logo(company_name)


def download_logo(logo_url: str, company_name: str) -> Optional[str]:
    """Download logo from explicit URL."""
    if not logo_url or logo_url.startswith("data:"):
        return None
    try:
        safe_name = re.sub(r"[^a-zA-Z0-9]", "_", company_name)[:40]
        ext = logo_url.rsplit(".", 1)[-1].split("?")[0]
        if ext.lower() not in ("png", "jpg", "jpeg", "svg", "webp", "ico"):
            ext = "png"
        fname = f"{safe_name}_{hashlib.md5(logo_url.encode()).hexdigest()[:8]}.{ext}"
        fpath = os.path.join(LOGOS_DIR, fname)
        if os.path.exists(fpath):
            return fpath
        resp = requests.get(logo_url, timeout=10, headers=HEADERS)
        if resp.status_code == 200:
            with open(fpath, "wb") as f:
                f.write(resp.content)
            print(f"[LOGO] Saved: {fname}")
            return fpath
    except Exception as e:
        print(f"[LOGO] Download failed for {company_name}: {e}")
    return None


# ------------------------------------------------------------------
# Main normalise function
# ------------------------------------------------------------------
def normalize_job_data(raw: dict, source_tier: int, source_name: str, source_url: str) -> dict:
    data = dict(raw)
    data["source_tier"] = source_tier
    data["source_name"] = source_name
    data["source_url"] = source_url

    # Sanitize apply link
    raw_apply = data.get("APPLY_ONLINE_LINK") or data.get("apply_url") or ""
    data["APPLY_ONLINE_LINK"] = sanitize_apply_link(raw_apply, source_url)

    # Gulf flag
    gulf_keywords = [
        "uae", "dubai", "qatar", "doha", "oman", "saudi", "riyadh",
        "kuwait", "bahrain", "manama", "abu dhabi", "gulf", "middle east",
        "neom", "aramco", "adnoc", "emirates", "naukrigulf", "gulftalent",
        "bayt", "arabjobs",
    ]
    combined = " ".join([
        str(data.get("JOB_TITLE", "")),
        str(data.get("JOB_LOCATION", "")),
        str(data.get("country", "")),
        str(data.get("company", "")),
        str(data.get("ORGANIZATION_BOARD", "")),
        str(data.get("COMPANY_NAME", "")),
        str(data.get("JOB_SUMMARY", "")),
        str(data.get("JOB_DESCRIPTION", "")),
        source_name.lower(),
    ]).lower()

    if any(kw in combined for kw in gulf_keywords):
        data.setdefault("IS_GULF", "True")
        data.setdefault("IS_PRIVATE", "True")

    # WFH flag
    wfh_keywords = ["remote", "work from home", "wfh", "telecommute", "home based", "virtual job"]
    data["IS_WFH"] = "True" if any(kw in combined for kw in wfh_keywords) else "False"

    # Part-time flag
    pt_keywords = ["part time", "part-time", "parttime", "freelance", "contract basis", "gig", "internship"]
    data["IS_PART_TIME"] = "True" if any(kw in combined for kw in pt_keywords) else "False"

    # ── Logo fetch via Clearbit (all jobs, not just Gulf) ──
    if not data.get("logo_path"):
        company = (
            data.get("COMPANY_NAME") or
            data.get("company") or
            data.get("ORGANIZATION_BOARD") or ""
        )
        apply_link = data.get("APPLY_ONLINE_LINK", "")
        if company:
            logo_path = fetch_logo_clearbit(company, apply_link)
            if logo_path:
                data["logo_path"] = logo_path

    data["verified_date"] = datetime.utcnow().strftime("%Y-%m-%d")
    return data
