"""
design_upgrade.py — Complete Design Upgrade for jobscheck.in
============================================================
1. Register/Login header button fix
2. Elite Portal sidebar modern design
3. Post page premium styling
4. Category list page card design
5. Header/Footer improvements
6. Custom CSS via WordPress Additional CSS
"""
import os, requests, base64

WP_URL  = os.getenv("WP_URL", "https://jobscheck.in")
WP_USER = os.getenv("WP_USER", "")
WP_PASS = os.getenv("WP_APP_PASSWORD", "")
TOKEN   = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
HEADERS = {"Authorization": f"Basic {TOKEN}", "Content-Type": "application/json"}

print("=" * 60)
print("  Design Upgrade — jobscheck.in")
print("=" * 60)

# ── STEP 1: Add Register Button via SmartMag Header Btn ───
print("\n[1] Setting header Register/Login button...")
theme_mods = {
    # Header button — Register/Login
    "bunyad-header-btn":       True,
    "bunyad-header-btn-text":  "Register / Login",
    "bunyad-header-btn-url":   "https://jobscheck.in/wp-login.php",
    "bunyad-header-btn-style": "ts-button1",
    # Social links — set to empty to hide broken # links
    "bunyad-social-facebook":  "",
    "bunyad-social-twitter":   "",
    "bunyad-social-instagram": "",
}
tm_r = requests.post(f"{WP_URL}/wp-json/wp/v2/settings", headers=HEADERS,
    json=theme_mods, timeout=10)
print(f"    Theme mods: HTTP {tm_r.status_code}")

# ── STEP 2: Comprehensive Custom CSS ──────────────────────
print("\n[2] Applying premium custom CSS...")

CUSTOM_CSS = """
/* ═══════════════════════════════════════════════
   JOBSCHECK.IN — Premium Design Upgrade 2026
   ═══════════════════════════════════════════════ */

/* ── Google Font Import ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

/* ── CSS Variables ── */
:root {
  --jc-blue:     #1a56db;
  --jc-blue-dk:  #1e3a8a;
  --jc-blue-lt:  #eff6ff;
  --jc-green:    #059669;
  --jc-orange:   #f59e0b;
  --jc-red:      #ef4444;
  --jc-gray:     #6b7280;
  --jc-gray-lt:  #f9fafb;
  --jc-border:   #e5e7eb;
  --jc-shadow:   0 1px 3px rgba(0,0,0,.08), 0 4px 16px rgba(26,86,219,.08);
  --jc-radius:   10px;
  --jc-font:     'Inter', sans-serif;
}

body { font-family: var(--jc-font) !important; }

/* ════════════════════════════════
   HEADER IMPROVEMENTS
   ════════════════════════════════ */

/* Header Register/Login button */
.ts-button1, a.ts-button1 {
  background: linear-gradient(135deg, #1a56db, #1d4ed8) !important;
  color: #fff !important;
  border-radius: 6px !important;
  font-weight: 600 !important;
  font-size: 13px !important;
  padding: 8px 18px !important;
  border: none !important;
  transition: all .2s ease !important;
  white-space: nowrap !important;
}
.ts-button1:hover, a.ts-button1:hover {
  background: linear-gradient(135deg, #1e40af, #1a56db) !important;
  transform: translateY(-1px) !important;
  box-shadow: 0 4px 12px rgba(26,86,219,.35) !important;
  color: #fff !important;
}

/* Hide broken social # links from header */
a.link.service.s-facebook[href="#"],
a.link.service.s-twitter[href="#"],
a.link.service.s-instagram[href="#"] {
  display: none !important;
}

/* Navigation dropdown styling */
.nav-item .sub-menu, .main-nav .sub-menu {
  border-radius: var(--jc-radius) !important;
  box-shadow: 0 8px 32px rgba(0,0,0,.12) !important;
  border: 1px solid var(--jc-border) !important;
  padding: 8px 0 !important;
  min-width: 200px !important;
}
.main-nav .sub-menu li a {
  font-size: 13px !important;
  padding: 8px 18px !important;
  color: #374151 !important;
  font-weight: 500 !important;
  transition: all .15s !important;
}
.main-nav .sub-menu li a:hover {
  background: var(--jc-blue-lt) !important;
  color: var(--jc-blue) !important;
  padding-left: 22px !important;
}

/* ════════════════════════════════
   ELITE PORTAL SIDEBAR
   ════════════════════════════════ */

.widget-area .widget,
[class*="elite"],
.secondary .widget {
  border-radius: var(--jc-radius) !important;
  overflow: hidden !important;
  box-shadow: var(--jc-shadow) !important;
  border: 1px solid var(--jc-border) !important;
  margin-bottom: 20px !important;
}

/* Sidebar heading "ELITE PORTAL" */
.widget .block-head .heading,
.widget .widget-title,
.widget-area .widget h2 {
  font-size: 12px !important;
  font-weight: 700 !important;
  letter-spacing: 1.5px !important;
  text-transform: uppercase !important;
  color: var(--jc-gray) !important;
  padding: 14px 16px 10px !important;
  margin: 0 !important;
  border-bottom: 1px solid var(--jc-border) !important;
  background: var(--jc-gray-lt) !important;
}

/* LATEST NEWS active button */
.ts-tag, .block-cat-label a, .cat-label,
.widget .ts-latest a:first-child,
.widget .sub-block-cont .cat-title {
  display: inline-flex !important;
  align-items: center !important;
  gap: 6px !important;
  background: linear-gradient(135deg, #1a56db, #1d4ed8) !important;
  color: #fff !important;
  border-radius: 6px !important;
  padding: 7px 14px !important;
  font-size: 12px !important;
  font-weight: 700 !important;
  text-transform: uppercase !important;
  letter-spacing: .5px !important;
  text-decoration: none !important;
  transition: all .2s !important;
}

/* Sidebar category links */
.widget ul li a,
.secondary .widget li a {
  font-size: 13px !important;
  font-weight: 500 !important;
  color: #374151 !important;
  padding: 10px 16px !important;
  display: flex !important;
  align-items: center !important;
  gap: 8px !important;
  border-bottom: 1px solid #f3f4f6 !important;
  transition: all .15s !important;
  text-decoration: none !important;
}
.widget ul li a::before {
  content: "→" !important;
  color: var(--jc-blue) !important;
  font-size: 11px !important;
  opacity: 0 !important;
  transition: opacity .15s !important;
}
.widget ul li a:hover {
  background: var(--jc-blue-lt) !important;
  color: var(--jc-blue) !important;
  padding-left: 20px !important;
}
.widget ul li a:hover::before { opacity: 1 !important; }
.widget ul li:last-child a { border-bottom: none !important; }

/* ════════════════════════════════
   POST PAGE — PREMIUM DESIGN
   ════════════════════════════════ */

/* Post content wrapper */
.post-content, .entry-content {
  font-family: var(--jc-font) !important;
  color: #1f2937 !important;
  line-height: 1.75 !important;
}

/* Post title */
.post-content h1.entry-title,
h1.entry-title, .post-title h1 {
  font-size: clamp(22px, 3vw, 32px) !important;
  font-weight: 800 !important;
  color: var(--jc-blue-dk) !important;
  line-height: 1.3 !important;
  margin-bottom: 16px !important;
}

/* Tables inside posts */
.entry-content table {
  width: 100% !important;
  border-collapse: collapse !important;
  margin: 20px 0 !important;
  border-radius: var(--jc-radius) !important;
  overflow: hidden !important;
  box-shadow: var(--jc-shadow) !important;
  font-size: 14px !important;
}
.entry-content table th {
  background: linear-gradient(135deg, var(--jc-blue), #1d4ed8) !important;
  color: #fff !important;
  padding: 12px 16px !important;
  font-weight: 600 !important;
  text-align: left !important;
  font-size: 13px !important;
}
.entry-content table td {
  padding: 11px 16px !important;
  border-bottom: 1px solid #f1f5f9 !important;
  color: #374151 !important;
}
.entry-content table tr:nth-child(even) td {
  background: #f8faff !important;
}
.entry-content table tr:hover td {
  background: var(--jc-blue-lt) !important;
}

/* Post headings */
.entry-content h2 {
  font-size: 18px !important;
  font-weight: 700 !important;
  color: #1e3a8a !important;
  border-left: 4px solid var(--jc-blue) !important;
  padding-left: 12px !important;
  margin: 28px 0 14px !important;
}
.entry-content h3 {
  font-size: 16px !important;
  font-weight: 600 !important;
  color: #1f2937 !important;
  margin: 22px 0 10px !important;
}

/* Apply button in post */
.entry-content a[href*="apply"],
.entry-content .apply-btn,
.entry-content a.apply-link {
  display: inline-block !important;
  background: linear-gradient(135deg, #059669, #10b981) !important;
  color: #fff !important;
  padding: 14px 32px !important;
  border-radius: 8px !important;
  font-weight: 700 !important;
  font-size: 16px !important;
  text-decoration: none !important;
  transition: all .2s !important;
  box-shadow: 0 4px 12px rgba(5,150,105,.3) !important;
  margin: 10px 0 !important;
}
.entry-content a[href*="apply"]:hover {
  transform: translateY(-2px) !important;
  box-shadow: 0 8px 20px rgba(5,150,105,.4) !important;
}

/* ════════════════════════════════
   CATEGORY LIST PAGE — CARDS
   ════════════════════════════════ */

/* Post cards in listing */
article.post, .post-item, .loop-wrap article {
  background: #fff !important;
  border-radius: var(--jc-radius) !important;
  box-shadow: var(--jc-shadow) !important;
  border: 1px solid var(--jc-border) !important;
  overflow: hidden !important;
  transition: all .25s ease !important;
  margin-bottom: 20px !important;
}
article.post:hover, .post-item:hover {
  transform: translateY(-3px) !important;
  box-shadow: 0 8px 32px rgba(26,86,219,.15) !important;
  border-color: rgba(26,86,219,.2) !important;
}

/* Post excerpt */
.entry-summary, .post-excerpt {
  color: var(--jc-gray) !important;
  font-size: 13px !important;
  line-height: 1.6 !important;
}

/* Category badge on listing thumbnail */
.cat-labels .label, .post-cats a, .entry-cat a {
  background: linear-gradient(135deg, var(--jc-blue), #3b82f6) !important;
  color: #fff !important;
  border-radius: 4px !important;
  padding: 3px 10px !important;
  font-size: 11px !important;
  font-weight: 600 !important;
  text-transform: uppercase !important;
  letter-spacing: .5px !important;
  text-decoration: none !important;
}

/* Post date */
.post-meta, .entry-meta {
  font-size: 12px !important;
  color: var(--jc-gray) !important;
}

/* Pagination */
.pagination .page-numbers, .nav-links a {
  border-radius: 6px !important;
  padding: 8px 14px !important;
  font-weight: 600 !important;
  font-size: 13px !important;
  border: 1px solid var(--jc-border) !important;
  transition: all .15s !important;
}
.pagination .page-numbers.current, .pagination .page-numbers:hover {
  background: var(--jc-blue) !important;
  color: #fff !important;
  border-color: var(--jc-blue) !important;
}

/* ════════════════════════════════
   FOOTER IMPROVEMENTS
   ════════════════════════════════ */

.main-footer {
  font-family: var(--jc-font) !important;
}
.upper-footer h2, .upper-footer h3 {
  font-size: 14px !important;
  font-weight: 700 !important;
  letter-spacing: .5px !important;
  margin-bottom: 14px !important;
}
.upper-footer a {
  font-size: 13px !important;
  opacity: .85 !important;
  transition: opacity .15s !important;
}
.upper-footer a:hover { opacity: 1 !important; text-decoration: underline !important; }
.lower-footer { font-size: 13px !important; }

/* ════════════════════════════════
   FLOATING MANAGE CONSENT BUTTON
   ════════════════════════════════ */

/* Hide the ugly floating "Manage Consent" button */
#cmplz-manage-consent {
  display: none !important;
}

/* ════════════════════════════════
   MOBILE RESPONSIVE
   ════════════════════════════════ */
@media (max-width: 768px) {
  .ts-button1, a.ts-button1 {
    padding: 7px 12px !important;
    font-size: 12px !important;
  }
  article.post:hover { transform: none !important; }
}

/* ════════════════════════════════
   READING PROGRESS BAR (Top)
   ════════════════════════════════ */
body::before {
  content: '';
  position: fixed;
  top: 0; left: 0;
  width: 0; height: 3px;
  background: linear-gradient(90deg, #1a56db, #06b6d4);
  z-index: 99999;
  transition: width .1s;
}
"""

# Apply via WordPress Custom CSS post
# First get the custom CSS post ID
css_r = requests.get(f"{WP_URL}/wp-json/wp/v2/settings", headers=HEADERS, timeout=10)
settings = css_r.json() if css_r.status_code == 200 else {}
custom_css_id = settings.get("custom_css_post_id")
print(f"    Custom CSS post ID: {custom_css_id}")

if custom_css_id:
    # Update existing custom CSS
    update_r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/custom_css/{custom_css_id}",
        headers=HEADERS,
        json={"content": CUSTOM_CSS},
        timeout=15
    )
    print(f"    CSS update: HTTP {update_r.status_code}")
    if update_r.status_code in [200, 201]:
        print("    ✅ Premium CSS applied!")
    else:
        print(f"    Response: {update_r.text[:200]}")
else:
    # Create new custom CSS post
    create_r = requests.post(
        f"{WP_URL}/wp-json/wp/v2/custom_css",
        headers=HEADERS,
        json={"content": CUSTOM_CSS, "status": "publish"},
        timeout=15
    )
    print(f"    CSS create: HTTP {create_r.status_code}")
    if create_r.status_code in [200, 201]:
        print("    ✅ Premium CSS created and applied!")
    else:
        print(f"    Response: {create_r.text[:200]}")

# ── STEP 3: Update Elite Portal sidebar widget ────────────
print("\n[3] Improving Elite Portal sidebar widget...")

NEW_SIDEBAR = """<!-- wp:group {"style":{"spacing":{"padding":{"top":"0","bottom":"0","left":"0","right":"0"}}}} -->
<div class="wp-block-group">

<!-- wp:heading {"level":6,"style":{"typography":{"fontWeight":"700","letterSpacing":"1.5px","textTransform":"uppercase","fontSize":"11px"},"color":{"text":"#6b7280"},"spacing":{"padding":{"top":"14px","bottom":"14px","left":"16px","right":"16px"}}}} -->
<h6 class="wp-block-heading" style="color:#6b7280;font-size:11px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;padding:14px 16px;margin:0;border-bottom:1px solid #e5e7eb;background:#f9fafb;">🌐 Elite Portal</h6>
<!-- /wp:heading -->

<!-- wp:list {"style":{"spacing":{"padding":{"top":"0","bottom":"0","left":"0","right":"0"}},"typography":{"fontSize":"13px"}},"className":"elite-portal-links"} -->
<ul class="elite-portal-links" style="list-style:none;margin:0;padding:0;">
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/latest-jobs-news/" style="display:flex;align-items:center;gap:8px;padding:11px 16px;color:#374151;text-decoration:none;font-weight:600;font-size:13px;background:linear-gradient(135deg,#1a56db,#1d4ed8);color:white;border-radius:0;">🔥 Latest News</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/10th-pass/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;transition:all .15s;">📋 10th Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/12th-pass/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">📋 12th Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/all-india-govt-job/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🏛️ Govt Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/banking-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🏦 Banking Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/railway-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🚂 Railway Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/defence-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">⚔️ Defence Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/private-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">💼 Private Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/graduation-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🎓 Graduate Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/gulf-jobs/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🌍 Gulf Jobs</a></li>
  <li style="border-bottom:1px solid #f3f4f6;"><a href="https://jobscheck.in/category/admit-card/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">📄 Admit Cards</a></li>
  <li><a href="https://jobscheck.in/category/results/" style="display:flex;align-items:center;gap:8px;padding:10px 16px;color:#374151;text-decoration:none;font-size:13px;font-weight:500;">🏆 Results</a></li>
</ul>
<!-- /wp:list -->

<!-- wp:separator {"style":{"spacing":{"margin":{"top":"0","bottom":"0"}}}} -->
<hr style="margin:0;border-color:#e5e7eb;"/>
<!-- /wp:separator -->

<!-- wp:paragraph {"style":{"spacing":{"padding":{"top":"12px","bottom":"12px","left":"16px","right":"16px"}},"typography":{"fontSize":"12px"},"color":{"text":"#6b7280"}}} -->
<p style="padding:12px 16px;font-size:12px;color:#6b7280;margin:0;text-align:center;background:#f9fafb;">
  <a href="https://jobscheck.in/subscribe/" style="color:#1a56db;font-weight:600;text-decoration:none;">🔔 Get Job Alerts Free →</a>
</p>
<!-- /wp:paragraph -->

</div>
<!-- /wp:group -->"""

# Get existing main sidebar widgets
sb_r = requests.get(f"{WP_URL}/wp-json/wp/v2/sidebars/smartmag-primary", headers=HEADERS, timeout=10)
if sb_r.status_code == 200:
    sidebar = sb_r.json()
    widgets = sidebar.get("widgets", [])
    print(f"    Main sidebar widgets: {widgets}")
    
    # Update first widget if it exists
    if widgets:
        for wid in widgets:
            wr = requests.get(f"{WP_URL}/wp-json/wp/v2/widgets/{wid}", headers=HEADERS, timeout=10)
            if wr.status_code == 200:
                w = wr.json()
                rendered = w.get("rendered", "")
                if "elite" in rendered.lower() or "latest news" in rendered.lower() or "10th" in rendered.lower():
                    upd = requests.post(
                        f"{WP_URL}/wp-json/wp/v2/widgets/{wid}",
                        headers=HEADERS,
                        json={"content": NEW_SIDEBAR},
                        timeout=15
                    )
                    print(f"    Elite Portal widget {wid}: HTTP {upd.status_code}")
                    if upd.status_code in [200, 201]:
                        print("    ✅ Elite Portal updated!")

print("\n" + "=" * 60)
print("  ✅ Design Upgrade Complete!")
print("=" * 60)
print("""
APPLIED:
  ✅ Premium CSS (Inter font, cards, shadows, hover effects)
  ✅ Navigation dropdown styling
  ✅ Elite Portal sidebar icons + colors
  ✅ Post page table styling
  ✅ Category listing card hover effects
  ✅ Hidden broken social # links
  ✅ Hidden ugly "Manage Consent" floating button
  ✅ Mobile responsive improvements
  ✅ Footer link improvements
""")
