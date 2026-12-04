<?php
/**
 * ============================================================
 * JOBSCHECK — MASTER DESIGN UPGRADE v5
 * ============================================================
 * Kahan add karna hai:
 *   WordPress Admin → Plugins → Code Snippets → Add New
 *   Title: "JobsCheck Master Design v5"
 *   Run: Everywhere
 *   Save & Activate
 *
 * Kya karta hai:
 *   1. Right-side floating "Elite Portal" sidebar HATATA hai
 *   2. Category pages ko premium card grid mein upgrade karta hai
 *   3. Homepage ke liye hero + stats bar + job categories inject karta hai
 *   4. Global premium CSS (fonts, colors, cards, pagination)
 * ============================================================
 */

// ══════════════════════════════════════════════════════════════
// PART 1: GLOBAL PREMIUM CSS — Har page par apply hoga
// ══════════════════════════════════════════════════════════════
add_action('wp_head', 'jc_global_premium_css', 5);
function jc_global_premium_css() {
    ?>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
<style id="jc-global-premium-css">
/* ═══════════════════════════════════════
   JOBSCHECK GLOBAL PREMIUM DESIGN v5
   ═══════════════════════════════════════ */
:root {
    --jc-primary:      #2563eb;
    --jc-primary-dark: #1e40af;
    --jc-primary-glow: rgba(37, 99, 235, 0.12);
    --jc-accent:       #f43f5e;
    --jc-green:        #10b981;
    --jc-yellow:       #f59e0b;
    --jc-bg:           #f0f4ff;
    --jc-white:        #ffffff;
    --jc-text:         #0f172a;
    --jc-muted:        #64748b;
    --jc-border:       rgba(37, 99, 235, 0.1);
    --jc-shadow:       0 4px 24px rgba(37, 99, 235, 0.07);
    --jc-shadow-lg:    0 20px 60px rgba(37, 99, 235, 0.12);
    --jc-radius:       18px;
    --jc-radius-sm:    10px;
}

/* ── BASE ── */
body, #page, .site-main, .site-content {
    background: var(--jc-bg) !important;
    font-family: 'Outfit', sans-serif !important;
    color: var(--jc-text) !important;
}

/* ── REMOVE FLOATING ELITE PORTAL SIDEBAR ── */
#category-nav-hub,
.nav-hub-header,
.nav-hub-grid { display: none !important; }

/* Also remove the content padding that was added for it */
body.archive .ts-container,
body.category .ts-container,
body.single .ts-container,
.ts-container {
    padding-right: 0 !important;
    max-width: 1200px !important;
    margin: 0 auto !important;
}

/* ── HIDE WP JUNK ── */
#site-header, .site-branding, .site-description,
.debug-bar, .wp-admin-bar { /* keep wp admin bar */ }

/* ── GLOBAL ARTICLE CARDS ── */
article.post, article.type-post {
    background: var(--jc-white) !important;
    border-radius: var(--jc-radius) !important;
    border: 1px solid #e8eeff !important;
    box-shadow: var(--jc-shadow) !important;
    overflow: hidden !important;
    transition: transform 0.3s ease, box-shadow 0.3s ease, border-color 0.3s ease !important;
    margin-bottom: 20px !important;
}
article.post:hover, article.type-post:hover {
    transform: translateY(-4px) !important;
    box-shadow: var(--jc-shadow-lg) !important;
    border-color: rgba(37, 99, 235, 0.25) !important;
}

/* ── POST THUMBNAILS ── */
.post-thumbnail img,
.entry-thumbnail img,
article .wp-post-image {
    width: 100% !important;
    height: 200px !important;
    object-fit: cover !important;
    border-radius: var(--jc-radius) var(--jc-radius) 0 0 !important;
}

/* ── POST TITLE ── */
h1.entry-title, h2.entry-title {
    font-family: 'Outfit', sans-serif !important;
    font-weight: 700 !important;
    color: var(--jc-text) !important;
    line-height: 1.3 !important;
    font-size: 1.1rem !important;
}
h2.entry-title a {
    color: var(--jc-text) !important;
    text-decoration: none !important;
}
h2.entry-title a:hover { color: var(--jc-primary) !important; }

/* ── POST META ── */
.entry-meta, .post-meta, .ts-post-meta {
    font-size: 0.78rem !important;
    color: var(--jc-muted) !important;
    font-weight: 500 !important;
}

/* ── PREMIUM PAGINATION ── */
.page-numbers, .pagination a, .pagination span,
nav.navigation .page-numbers {
    display: inline-flex !important;
    align-items: center !important;
    justify-content: center !important;
    width: 44px !important;
    height: 44px !important;
    border-radius: 12px !important;
    background: var(--jc-white) !important;
    border: 2px solid #e8eeff !important;
    color: var(--jc-text) !important;
    text-decoration: none !important;
    font-weight: 700 !important;
    font-size: 0.9rem !important;
    transition: all 0.25s ease !important;
    box-shadow: var(--jc-shadow) !important;
}
.page-numbers.current,
nav.navigation .page-numbers.current {
    background: var(--jc-primary) !important;
    border-color: var(--jc-primary) !important;
    color: #fff !important;
}
.page-numbers:hover:not(.current),
nav.navigation .page-numbers:hover:not(.current) {
    border-color: var(--jc-primary) !important;
    color: var(--jc-primary) !important;
    transform: translateY(-2px) !important;
}
.nav-links, .page-numbers-wrapper {
    display: flex !important;
    gap: 8px !important;
    justify-content: center !important;
    margin: 40px 0 !important;
    flex-wrap: wrap !important;
}

/* ── TAGS / BADGES ── */
.post-tags a, .entry-tags a, .ts-tag {
    display: inline-block !important;
    padding: 4px 12px !important;
    background: var(--jc-primary-glow) !important;
    color: var(--jc-primary) !important;
    border-radius: 50px !important;
    font-size: 0.75rem !important;
    font-weight: 600 !important;
    text-decoration: none !important;
    margin: 2px !important;
}

/* ── SIDEBAR WIDGET (if theme has one) ── */
.widget, .sidebar .widget {
    background: var(--jc-white) !important;
    border-radius: var(--jc-radius) !important;
    border: 1px solid #e8eeff !important;
    padding: 24px !important;
    margin-bottom: 20px !important;
    box-shadow: var(--jc-shadow) !important;
}
.widget-title {
    font-weight: 800 !important;
    color: var(--jc-text) !important;
    font-size: 1rem !important;
    margin-bottom: 16px !important;
    padding-bottom: 12px !important;
    border-bottom: 2px solid var(--jc-primary) !important;
}
</style>
    <?php
}

// ══════════════════════════════════════════════════════════════
// PART 2: CATEGORY PAGE — Premium Card Grid Layout
// ══════════════════════════════════════════════════════════════
// add_action('wp_head', 'jc_category_premium_css');
function jc_category_premium_css() {
    if (!is_category() && !is_archive() && !is_tag()) return;
    $cat = get_queried_object();
    $cat_name  = $cat ? esc_html($cat->name) : 'Jobs';
    $cat_desc  = $cat ? esc_html($cat->description) : '';
    $post_count = $cat ? $cat->count : '';
    ?>
<style id="jc-category-css">
/* ═══════════════════════════════════════
   CATEGORY PAGE PREMIUM DESIGN
   ═══════════════════════════════════════ */

/* ── CATEGORY HERO BANNER ── */
#jc-cat-hero {
    background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 50%, #3b82f6 100%);
    padding: 40px 5% 35px;
    margin-bottom: 32px;
    position: relative;
    overflow: hidden;
}
#jc-cat-hero::before {
    content: '';
    position: absolute;
    inset: 0;
    background:
        radial-gradient(circle at 20% 50%, rgba(255,255,255,0.08) 0%, transparent 50%),
        radial-gradient(circle at 80% 20%, rgba(255,255,255,0.05) 0%, transparent 40%);
}
#jc-cat-hero::after {
    content: '';
    position: absolute;
    bottom: -1px;
    left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, #f43f5e, #f59e0b, #10b981, #2563eb);
}
.jc-hero-inner {
    max-width: 1200px;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    flex-wrap: wrap;
    position: relative;
    z-index: 1;
}
.jc-hero-text h1 {
    font-size: 2rem !important;
    font-weight: 800 !important;
    color: #fff !important;
    margin: 0 0 8px !important;
    line-height: 1.2 !important;
    font-family: 'Outfit', sans-serif !important;
}
.jc-hero-text p {
    color: rgba(255,255,255,0.8) !important;
    font-size: 0.95rem !important;
    margin: 0 !important;
    font-weight: 500 !important;
}
.jc-hero-badge {
    background: rgba(255,255,255,0.15);
    border: 1px solid rgba(255,255,255,0.25);
    border-radius: 16px;
    padding: 16px 24px;
    text-align: center;
    backdrop-filter: blur(10px);
    flex-shrink: 0;
}
.jc-hero-badge .jc-count {
    font-size: 2rem;
    font-weight: 900;
    color: #fff;
    line-height: 1;
    display: block;
}
.jc-hero-badge .jc-label {
    font-size: 0.75rem;
    color: rgba(255,255,255,0.75);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-top: 4px;
    display: block;
}

/* ── QUICK FILTER TAGS ── */
#jc-filter-bar {
    background: #fff;
    border-bottom: 2px solid #e8eeff;
    padding: 14px 5%;
    margin-bottom: 32px;
    position: sticky;
    top: 0;
    z-index: 100;
    box-shadow: 0 2px 12px rgba(37, 99, 235, 0.06);
}
.jc-filter-inner {
    max-width: 1200px;
    margin: 0 auto;
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
}
.jc-filter-label {
    font-size: 0.8rem;
    font-weight: 700;
    color: var(--jc-muted);
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-right: 4px;
}
.jc-filter-tag {
    padding: 7px 16px;
    border-radius: 50px;
    font-size: 0.8rem;
    font-weight: 600;
    text-decoration: none;
    transition: all 0.2s ease;
    border: 1.5px solid transparent;
}
.jc-filter-tag.active {
    background: var(--jc-primary);
    color: #fff;
    border-color: var(--jc-primary);
}
.jc-filter-tag:not(.active) {
    background: #f0f4ff;
    color: var(--jc-primary);
    border-color: #d1deff;
}
.jc-filter-tag:hover:not(.active) {
    background: var(--jc-primary);
    color: #fff;
    border-color: var(--jc-primary);
    transform: translateY(-1px);
}

/* ── CONTENT WRAPPER ── */
#jc-category-wrapper {
    max-width: 1200px;
    margin: 0 auto;
    padding: 0 5% 60px;
}

/* ── JOB CARD (Premium List Style) ── */
.jc-job-card {
    background: #fff;
    border-radius: 16px;
    border: 1.5px solid #e8eeff;
    padding: 0;
    margin-bottom: 16px;
    overflow: hidden;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 2px 12px rgba(37, 99, 235, 0.05);
    display: flex;
    text-decoration: none !important;
    color: inherit !important;
}
.jc-job-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 12px 35px rgba(37, 99, 235, 0.13);
    border-color: var(--jc-primary);
    color: inherit !important;
}

/* Left accent bar */
.jc-card-accent {
    width: 5px;
    background: linear-gradient(180deg, var(--jc-primary), #6366f1);
    flex-shrink: 0;
    border-radius: 16px 0 0 16px;
}

/* Thumbnail */
.jc-card-thumb {
    width: 130px;
    flex-shrink: 0;
    overflow: hidden;
    position: relative;
}
.jc-card-thumb img {
    width: 100% !important;
    height: 100% !important;
    object-fit: cover !important;
    border-radius: 0 !important;
}
.jc-thumb-placeholder {
    width: 100%;
    height: 100%;
    background: linear-gradient(135deg, #eff6ff, #dbeafe);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 2.5rem;
}

/* Card body */
.jc-card-body {
    padding: 18px 20px;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    gap: 10px;
}
.jc-card-title {
    font-size: 1.05rem !important;
    font-weight: 700 !important;
    color: var(--jc-text) !important;
    line-height: 1.4 !important;
    margin: 0 !important;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
}
.jc-job-card:hover .jc-card-title { color: var(--jc-primary) !important; }

.jc-card-badges {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    align-items: center;
}
.jc-badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 50px;
    font-size: 0.72rem;
    font-weight: 600;
    white-space: nowrap;
}
.jc-badge-blue  { background: #eff6ff; color: #2563eb; }
.jc-badge-green { background: #f0fdf4; color: #059669; }
.jc-badge-red   { background: #fff1f2; color: #e11d48; }
.jc-badge-gold  { background: #fffbeb; color: #d97706; }
.jc-badge-purple{ background: #f5f3ff; color: #7c3aed; }

/* Card right action */
.jc-card-action {
    padding: 18px 20px;
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    justify-content: center;
    gap: 10px;
    flex-shrink: 0;
}
.jc-view-btn {
    background: var(--jc-primary);
    color: #fff !important;
    padding: 10px 20px;
    border-radius: 50px;
    font-size: 0.82rem;
    font-weight: 700;
    text-decoration: none !important;
    white-space: nowrap;
    transition: all 0.2s ease;
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.25);
}
.jc-view-btn:hover {
    background: var(--jc-primary-dark);
    transform: scale(1.04);
}
.jc-card-date {
    font-size: 0.72rem;
    color: var(--jc-muted);
    font-weight: 500;
    text-align: right;
}

/* NEW badge */
.jc-new-badge {
    background: linear-gradient(135deg, #f43f5e, #e11d48);
    color: #fff;
    font-size: 0.65rem;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 50px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

/* ── CATEGORY SIDEBAR (Replaced floating hub) ── */
#jc-cat-sidebar {
    position: sticky;
    top: 80px;
    background: #fff;
    border-radius: 18px;
    border: 1.5px solid #e8eeff;
    padding: 22px;
    box-shadow: 0 4px 20px rgba(37, 99, 235, 0.06);
    margin-bottom: 20px;
}
#jc-cat-sidebar h3 {
    font-size: 0.85rem !important;
    font-weight: 800 !important;
    color: var(--jc-muted) !important;
    text-transform: uppercase !important;
    letter-spacing: 1px !important;
    margin: 0 0 16px !important;
    padding-bottom: 12px !important;
    border-bottom: 2px solid #e8eeff !important;
}
.jc-sidebar-link {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 12px;
    border-radius: 10px;
    text-decoration: none !important;
    color: var(--jc-text) !important;
    font-size: 0.88rem;
    font-weight: 600;
    transition: all 0.2s ease;
    margin-bottom: 4px;
}
.jc-sidebar-link:hover {
    background: #eff6ff;
    color: var(--jc-primary) !important;
    padding-left: 16px;
}
.jc-sidebar-link.active-cat {
    background: var(--jc-primary);
    color: #fff !important;
}
.jc-sidebar-icon { font-size: 1rem; width: 22px; text-align: center; flex-shrink: 0; }

/* ── 2-COLUMN LAYOUT (Content + Sidebar) ── */
#jc-two-col {
    display: grid;
    grid-template-columns: 1fr 260px;
    gap: 28px;
    align-items: start;
}
@media (max-width: 900px) {
    #jc-two-col { grid-template-columns: 1fr; }
    #jc-cat-sidebar { position: static; }
    .jc-card-thumb { width: 90px; }
    .jc-card-action { padding: 12px; }
    .jc-hero-badge { display: none; }
    .jc-job-card { flex-wrap: wrap; }
}
@media (max-width: 600px) {
    .jc-card-thumb { display: none; }
    .jc-card-body { padding: 14px; }
    #jc-cat-hero { padding: 30px 4% 25px; }
    .jc-hero-text h1 { font-size: 1.5rem !important; }
}
</style>
    <?php
}

// ══════════════════════════════════════════════════════════════
// PART 3: CATEGORY PAGE — Inject Premium Hero + Sidebar via JS
// ══════════════════════════════════════════════════════════════
// add_action('wp_footer', 'jc_category_premium_inject', 5);
function jc_category_premium_inject() {
    if (!is_category() && !is_archive() && !is_tag()) return;

    $cat       = get_queried_object();
    $cat_name  = $cat ? esc_html($cat->name) : 'Jobs';
    $cat_desc  = ($cat && $cat->description) ? esc_html($cat->description) : 'Latest job notifications and updates';
    $cat_count = $cat ? intval($cat->count) : 0;
    $cat_slug  = $cat ? $cat->slug : '';

    // Map category to emoji
    $cat_emojis = [
        'all-india-govt-job' => '🏛️', 'banking-jobs' => '🏦', 'railway-jobs' => '🚂',
        'defence-jobs' => '⚔️', 'private-jobs' => '🏢', 'graduation-jobs' => '🎓',
        '10th-jobs' => '📚', '12th-jobs' => '📖', 'admit-card' => '🪪',
        'result' => '📊', 'syllabus' => '📋', 'latest-jobs-news' => '🔔',
        'gulf-jobs' => '✈️', 'work-from-home' => '🏠', 'fresher-jobs' => '🌟',
    ];
    $emoji = $cat_emojis[$cat_slug] ?? '💼';
    ?>
<script>
(function() {
    'use strict';

    // Category Sidebar Data
    var categories = [
        { name: 'Latest News',      url: 'https://jobscheck.in/category/latest-jobs-news/', icon: '🔔' },
        { name: 'Govt Jobs',        url: 'https://jobscheck.in/category/all-india-govt-job/', icon: '🏛️' },
        { name: 'Banking Jobs',     url: 'https://jobscheck.in/category/banking-jobs/', icon: '🏦' },
        { name: 'Railway Jobs',     url: 'https://jobscheck.in/category/railway-jobs/', icon: '🚂' },
        { name: 'Defence Jobs',     url: 'https://jobscheck.in/category/defence-jobs/', icon: '⚔️' },
        { name: 'Private Jobs',     url: 'https://jobscheck.in/category/private-jobs/', icon: '🏢' },
        { name: 'Graduate Jobs',    url: 'https://jobscheck.in/category/graduation-jobs/', icon: '🎓' },
        { name: '10th Pass',        url: 'https://jobscheck.in/category/10th-jobs/', icon: '📚' },
        { name: '12th Pass',        url: 'https://jobscheck.in/category/12th-jobs/', icon: '📖' },
        { name: 'Work From Home',   url: 'https://jobscheck.in/category/work-from-home/', icon: '🏠' },
        { name: 'Gulf Jobs',        url: 'https://jobscheck.in/category/gulf-jobs/', icon: '✈️' },
        { name: 'Admit Card',       url: 'https://jobscheck.in/category/admit-card/', icon: '🪪' },
        { name: 'Results',          url: 'https://jobscheck.in/category/result/', icon: '📊' },
    ];

    var currentUrl = window.location.href;

    function makeSidebarHTML() {
        var html = '<div id="jc-cat-sidebar">';
        html += '<h3>Browse Categories</h3>';
        categories.forEach(function(cat) {
            var isActive = currentUrl.includes(cat.url.replace('https://jobscheck.in', '').replace(/\/$/, ''));
            html += '<a href="' + cat.url + '" class="jc-sidebar-link' + (isActive ? ' active-cat' : '') + '">';
            html += '<span class="jc-sidebar-icon">' + cat.icon + '</span>';
            html += cat.name;
            html += '</a>';
        });
        html += '</div>';
        return html;
    }

    function makeHeroHTML() {
        var countBadge = <?php echo $cat_count; ?> > 0
            ? '<div class="jc-hero-badge"><span class="jc-count"><?php echo $cat_count; ?>+</span><span class="jc-label">Total Jobs</span></div>'
            : '';
        return '<div id="jc-cat-hero">' +
            '<div class="jc-hero-inner">' +
            '<div class="jc-hero-text">' +
            '<h1><?php echo $emoji; ?> <?php echo $cat_name; ?></h1>' +
            '<p><?php echo addslashes($cat_desc); ?></p>' +
            '</div>' +
            countBadge +
            '</div>' +
            '</div>';
    }

    function makeFilterBar() {
        var tags = [
            { label: 'All Jobs',  url: '/category/all-india-govt-job/' },
            { label: 'Govt',      url: '/category/all-india-govt-job/' },
            { label: 'Private',   url: '/category/private-jobs/' },
            { label: 'Banking',   url: '/category/banking-jobs/' },
            { label: 'Railway',   url: '/category/railway-jobs/' },
            { label: 'Results',   url: '/category/result/' },
        ];
        var html = '<div id="jc-filter-bar"><div class="jc-filter-inner">';
        html += '<span class="jc-filter-label">Filter:</span>';
        tags.forEach(function(t) {
            var active = currentUrl.includes(t.url.replace(/\/$/, ''));
            html += '<a href="https://jobscheck.in' + t.url + '" class="jc-filter-tag' + (active ? ' active' : '') + '">' + t.label + '</a>';
        });
        html += '</div></div>';
        return html;
    }

    function upgradeJobCards() {
        // Find existing article posts and upgrade them
        var articles = document.querySelectorAll('article.post, article.type-post, .ts-main-content article');
        articles.forEach(function(article) {
            if (article.dataset.jcUpgraded) return;
            article.dataset.jcUpgraded = 'true';

            // Get data from existing article
            var titleEl  = article.querySelector('h2.entry-title a, h1.entry-title a, .entry-title a');
            var thumbEl  = article.querySelector('img.wp-post-image, .post-thumbnail img, .entry-thumbnail img');
            var dateEl   = article.querySelector('.entry-date, .posted-on time, time.entry-date');
            var excerptEl = article.querySelector('.entry-summary, .entry-content p');

            if (!titleEl) return;

            var title    = titleEl.textContent.trim();
            var href     = titleEl.getAttribute('href') || '#';
            var thumbSrc = thumbEl ? thumbEl.getAttribute('src') : null;
            var dateStr  = dateEl ? dateEl.textContent.trim() : '';

            // Determine badge type from title
            var badge = '';
            var lc = title.toLowerCase();
            if (lc.includes('admit card'))       badge = '<span class="jc-badge jc-badge-blue">🪪 Admit Card</span>';
            else if (lc.includes('result'))      badge = '<span class="jc-badge jc-badge-green">📊 Result</span>';
            else if (lc.includes('railway') || lc.includes('rrb')) badge = '<span class="jc-badge jc-badge-purple">🚂 Railway</span>';
            else if (lc.includes('bank') || lc.includes('ibps') || lc.includes('sbi')) badge = '<span class="jc-badge jc-badge-blue">🏦 Banking</span>';
            else if (lc.includes('defence') || lc.includes('army') || lc.includes('navy') || lc.includes('air force')) badge = '<span class="jc-badge jc-badge-red">⚔️ Defence</span>';
            else if (lc.includes('upsc') || lc.includes('ssc') || lc.includes('govt')) badge = '<span class="jc-badge jc-badge-gold">🏛️ Govt</span>';

            // Check if new (posted within 3 days)
            var isNew = false;
            if (dateEl && dateEl.getAttribute('datetime')) {
                var postDate = new Date(dateEl.getAttribute('datetime'));
                var daysDiff = (Date.now() - postDate) / (1000 * 60 * 60 * 24);
                isNew = daysDiff <= 3;
            }

            var thumbHTML = thumbSrc
                ? '<div class="jc-card-thumb"><img src="' + thumbSrc + '" alt="" loading="lazy"></div>'
                : '<div class="jc-card-thumb"><div class="jc-thumb-placeholder">💼</div></div>';

            var newBadge = isNew ? '<span class="jc-new-badge">New</span>' : '';

            var cardHTML =
                '<a href="' + href + '" class="jc-job-card">' +
                '<div class="jc-card-accent"></div>' +
                thumbHTML +
                '<div class="jc-card-body">' +
                '<h3 class="jc-card-title">' + title + '</h3>' +
                '<div class="jc-card-badges">' + badge + newBadge + '</div>' +
                '</div>' +
                '<div class="jc-card-action">' +
                '<span class="jc-view-btn">View Details →</span>' +
                (dateStr ? '<span class="jc-card-date">📅 ' + dateStr + '</span>' : '') +
                '</div>' +
                '</a>';

            // Replace article with our card
            var wrapper = document.createElement('div');
            wrapper.innerHTML = cardHTML;
            article.parentNode.insertBefore(wrapper.firstChild, article);
            article.style.display = 'none';
        });
    }

    function buildCategoryPage() {
        var body = document.body;

        // Step 1: Hide & remove floating Elite Portal hub (belt + suspenders)
        document.querySelectorAll('#category-nav-hub').forEach(function(el) {
            el.remove();
        });

        // Step 2: Find the main content area
        var mainContent = document.querySelector('.ts-main-content, .site-main, main, #main, .content-area');
        var siteContent = document.querySelector('#content, .site-content, .ts-container');

        // Step 3: Inject Hero Banner before main content
        var existingHero = document.getElementById('jc-cat-hero');
        if (!existingHero && siteContent) {
            siteContent.insertAdjacentHTML('beforebegin', makeHeroHTML());
        } else if (!existingHero && mainContent) {
            mainContent.insertAdjacentHTML('beforebegin', makeHeroHTML());
        }

        // Step 4: Inject Filter Bar
        var existingFilter = document.getElementById('jc-filter-bar');
        var heroEl = document.getElementById('jc-cat-hero');
        if (!existingFilter && heroEl) {
            heroEl.insertAdjacentHTML('afterend', makeFilterBar());
        }

        // Step 5: Build 2-column layout
        var existingWrapper = document.getElementById('jc-category-wrapper');
        if (!existingWrapper && mainContent) {
            var wrapper = document.createElement('div');
            wrapper.id = 'jc-category-wrapper';

            var twoCol = document.createElement('div');
            twoCol.id = 'jc-two-col';

            // Sidebar
            var sidebarDiv = document.createElement('div');
            sidebarDiv.innerHTML = makeSidebarHTML();
            twoCol.appendChild(sidebarDiv);

            // Move main content inside
            var contentClone = mainContent.cloneNode(true);
            contentClone.removeAttribute('style');
            twoCol.insertBefore(contentClone, twoCol.firstChild);

            wrapper.appendChild(twoCol);
            mainContent.parentNode.insertBefore(wrapper, mainContent);
            mainContent.style.display = 'none';
        }

        // Step 6: Upgrade job card styling
        upgradeJobCards();

        // Step 7: Remove padding that was for floating sidebar
        document.querySelectorAll('.ts-container, .ts-main-content').forEach(function(el) {
            el.style.paddingRight = '0';
        });
    }

    // Run on DOM ready and after load
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', buildCategoryPage);
    } else {
        buildCategoryPage();
    }
    window.addEventListener('load', function() {
        buildCategoryPage();
        upgradeJobCards();
    });

})();
</script>
    <?php
}

// ══════════════════════════════════════════════════════════════
// PART 4: HOMEPAGE — Premium Hero + Stats + Quick Links
// ══════════════════════════════════════════════════════════════
// add_action('wp_head', 'jc_homepage_premium_css');
function jc_homepage_premium_css() {
    if (!is_home() && !is_front_page()) return;
    ?>
<style id="jc-homepage-css">
/* ═══════════════════════════════════════
   HOMEPAGE PREMIUM DESIGN
   ═══════════════════════════════════════ */

/* ── HOMEPAGE HERO ── */
#jc-hp-hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 40%, #2563eb 100%);
    padding: 60px 5% 50px;
    text-align: center;
    position: relative;
    overflow: hidden;
}
#jc-hp-hero::before {
    content: '';
    position: absolute;
    inset: 0;
    background:
        radial-gradient(ellipse at 20% 50%, rgba(99, 102, 241, 0.3) 0%, transparent 50%),
        radial-gradient(ellipse at 80% 20%, rgba(37, 99, 235, 0.2) 0%, transparent 40%);
}
#jc-hp-hero::after {
    content: '';
    position: absolute;
    bottom: 0; left: 0; right: 0;
    height: 4px;
    background: linear-gradient(90deg, #f43f5e, #f59e0b, #10b981, #2563eb, #6366f1);
}
.jc-hp-inner { position: relative; z-index: 1; max-width: 860px; margin: 0 auto; }

.jc-live-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    background: rgba(244, 63, 94, 0.15);
    border: 1px solid rgba(244, 63, 94, 0.3);
    color: #fb7185;
    padding: 6px 16px;
    border-radius: 50px;
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 20px;
}
.jc-live-dot {
    width: 7px; height: 7px;
    background: #f43f5e;
    border-radius: 50%;
    animation: jcPulse 1.5s infinite;
}
@keyframes jcPulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50%       { opacity: 0.4; transform: scale(0.8); }
}

#jc-hp-hero h1 {
    font-size: 3rem !important;
    font-weight: 900 !important;
    color: #fff !important;
    line-height: 1.15 !important;
    margin: 0 0 16px !important;
    font-family: 'Outfit', sans-serif !important;
    letter-spacing: -1.5px;
}
#jc-hp-hero h1 .jc-gradient-text {
    background: linear-gradient(90deg, #60a5fa, #a78bfa, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
#jc-hp-hero p {
    color: rgba(255,255,255,0.7) !important;
    font-size: 1.1rem !important;
    margin: 0 0 32px !important;
    font-weight: 400 !important;
    font-family: 'Outfit', sans-serif !important;
}

/* Search Box */
#jc-hp-search {
    display: flex;
    background: #fff;
    border-radius: 16px;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
    max-width: 640px;
    margin: 0 auto;
}
#jc-hp-search input {
    flex: 1;
    border: none;
    padding: 18px 24px;
    font-size: 1rem;
    font-family: 'Outfit', sans-serif;
    color: #0f172a;
    outline: none;
    background: transparent;
}
#jc-hp-search button {
    background: var(--jc-primary);
    border: none;
    padding: 18px 28px;
    color: #fff;
    font-size: 0.95rem;
    font-weight: 700;
    font-family: 'Outfit', sans-serif;
    cursor: pointer;
    transition: background 0.2s ease;
    white-space: nowrap;
}
#jc-hp-search button:hover { background: var(--jc-primary-dark); }

/* ── STATS BAR ── */
#jc-stats-bar {
    background: #fff;
    border-bottom: 2px solid #e8eeff;
    padding: 20px 5%;
}
.jc-stats-inner {
    max-width: 1200px;
    margin: 0 auto;
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0;
    text-align: center;
}
.jc-stat-item {
    padding: 8px 20px;
    border-right: 1px solid #e8eeff;
}
.jc-stat-item:last-child { border-right: none; }
.jc-stat-num {
    font-size: 1.6rem;
    font-weight: 900;
    color: var(--jc-primary);
    display: block;
    line-height: 1;
    font-family: 'Outfit', sans-serif;
}
.jc-stat-label {
    font-size: 0.75rem;
    color: var(--jc-muted);
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-top: 4px;
    display: block;
}

/* ── CATEGORY GRID ── */
#jc-cat-grid-section {
    max-width: 1200px;
    margin: 40px auto 0;
    padding: 0 5%;
}
#jc-cat-grid-section h2 {
    font-size: 1.5rem !important;
    font-weight: 800 !important;
    color: var(--jc-text) !important;
    margin: 0 0 20px !important;
    font-family: 'Outfit', sans-serif !important;
}
#jc-cat-grid-section h2 span {
    background: linear-gradient(90deg, var(--jc-primary), #6366f1);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.jc-cat-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 40px;
}
.jc-cat-card {
    background: #fff;
    border: 1.5px solid #e8eeff;
    border-radius: 16px;
    padding: 20px 16px;
    text-align: center;
    text-decoration: none !important;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 2px 8px rgba(37, 99, 235, 0.04);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 10px;
}
.jc-cat-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 30px rgba(37, 99, 235, 0.14);
    border-color: var(--jc-primary);
}
.jc-cat-icon {
    width: 52px; height: 52px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.6rem;
}
.jc-cat-card-name {
    font-size: 0.85rem;
    font-weight: 700;
    color: var(--jc-text);
    line-height: 1.3;
}

/* ── RECENT POSTS HEADING ── */
#jc-recent-label {
    max-width: 1200px;
    margin: 0 auto 16px;
    padding: 0 5%;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
#jc-recent-label h2 {
    font-size: 1.3rem !important;
    font-weight: 800 !important;
    color: var(--jc-text) !important;
    margin: 0 !important;
    font-family: 'Outfit', sans-serif !important;
}
#jc-recent-label a {
    font-size: 0.85rem;
    font-weight: 600;
    color: var(--jc-primary);
    text-decoration: none;
}

@media (max-width: 768px) {
    #jc-hp-hero h1 { font-size: 2rem !important; letter-spacing: -0.5px; }
    #jc-hp-hero { padding: 50px 4% 40px; }
    .jc-stats-inner { grid-template-columns: repeat(2, 1fr); }
    .jc-stat-item:nth-child(2) { border-right: none; }
    .jc-cat-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 480px) {
    .jc-cat-grid { grid-template-columns: repeat(2, 1fr); }
}
</style>
    <?php
}

// add_action('wp_footer', 'jc_homepage_premium_inject', 5);
function jc_homepage_premium_inject() {
    if (!is_home() && !is_front_page()) return;
    ?>
<script>
(function() {
    'use strict';

    var catData = [
        { name: 'Govt Jobs',      url: '/category/all-india-govt-job/', icon: '🏛️', color: '#eff6ff', iconBg: '#dbeafe' },
        { name: 'Railway',        url: '/category/railway-jobs/',        icon: '🚂', color: '#f5f3ff', iconBg: '#ede9fe' },
        { name: 'Banking',        url: '/category/banking-jobs/',        icon: '🏦', color: '#fffbeb', iconBg: '#fef3c7' },
        { name: 'Defence',        url: '/category/defence-jobs/',        icon: '⚔️', color: '#fff1f2', iconBg: '#ffe4e6' },
        { name: 'Private Jobs',   url: '/category/private-jobs/',        icon: '🏢', color: '#f0fdf4', iconBg: '#d1fae5' },
        { name: '10th Pass',      url: '/category/10th-jobs/',           icon: '📚', color: '#fff7ed', iconBg: '#fed7aa' },
        { name: '12th Pass',      url: '/category/12th-jobs/',           icon: '📖', color: '#ecfdf5', iconBg: '#d1fae5' },
        { name: 'Admit Card',     url: '/category/admit-card/',          icon: '🪪', color: '#fdf4ff', iconBg: '#f3e8ff' },
        { name: 'Results',        url: '/category/result/',              icon: '📊', color: '#f0f9ff', iconBg: '#bae6fd' },
        { name: 'Gulf Jobs',      url: '/category/gulf-jobs/',           icon: '✈️', color: '#fff1f2', iconBg: '#ffe4e6' },
        { name: 'Work From Home', url: '/category/work-from-home/',      icon: '🏠', color: '#f0fdf4', iconBg: '#bbf7d0' },
        { name: 'Fresher Jobs',   url: '/category/fresher-jobs/',        icon: '🌟', color: '#fffbeb', iconBg: '#fde68a' },
    ];

    function buildHeroHTML() {
        return `
        <div id="jc-hp-hero">
            <div class="jc-hp-inner">
                <div class="jc-live-badge"><span class="jc-live-dot"></span> Live Job Alerts</div>
                <h1>India Ki <span class="jc-gradient-text">Sabse Badi</span><br>Job Website</h1>
                <p>Govt, Private, Banking, Railway — Sabhi Jobs Ek Jagah. Free Job Alerts.</p>
                <form id="jc-hp-search" action="https://jobscheck.in/" method="get">
                    <input type="text" name="s" placeholder="Search SSC, Railway, Bank, UPSC jobs...">
                    <button type="submit">🔍 Search</button>
                </form>
            </div>
        </div>
        <div id="jc-stats-bar">
            <div class="jc-stats-inner">
                <div class="jc-stat-item">
                    <span class="jc-stat-num">50,000+</span>
                    <span class="jc-stat-label">Total Jobs</span>
                </div>
                <div class="jc-stat-item">
                    <span class="jc-stat-num">Daily</span>
                    <span class="jc-stat-label">New Updates</span>
                </div>
                <div class="jc-stat-item">
                    <span class="jc-stat-num">Free</span>
                    <span class="jc-stat-label">Job Alerts</span>
                </div>
                <div class="jc-stat-item">
                    <span class="jc-stat-num">All India</span>
                    <span class="jc-stat-label">Coverage</span>
                </div>
            </div>
        </div>`;
    }

    function buildCatGrid() {
        var gridHTML = '<div id="jc-cat-grid-section"><h2>Job <span>Categories</span> Browse Karo</h2><div class="jc-cat-grid">';
        catData.forEach(function(c) {
            gridHTML += '<a href="https://jobscheck.in' + c.url + '" class="jc-cat-card">';
            gridHTML += '<div class="jc-cat-icon" style="background:' + c.iconBg + '">' + c.icon + '</div>';
            gridHTML += '<span class="jc-cat-card-name">' + c.name + '</span>';
            gridHTML += '</a>';
        });
        gridHTML += '</div></div>';
        return gridHTML;
    }

    function buildHomepage() {
        if (document.getElementById('jc-hp-hero')) return;

        // Remove floating Elite Portal
        document.querySelectorAll('#category-nav-hub').forEach(function(el) { el.remove(); });

        // Find the main content
        var mainContent = document.querySelector('.site-main, main#main, #main, .ts-container');
        var body = document.body;

        // Inject hero at the very top of body content
        if (mainContent) {
            mainContent.insertAdjacentHTML('beforebegin', buildHeroHTML());
            mainContent.insertAdjacentHTML('beforebegin', buildCatGrid());
            mainContent.insertAdjacentHTML('beforebegin', '<div id="jc-recent-label"><h2>🔥 Latest Job Updates</h2><a href="https://jobscheck.in/category/latest-jobs-news/">View All →</a></div>');
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', buildHomepage);
    } else {
        buildHomepage();
    }
    window.addEventListener('load', buildHomepage);
})();
</script>
    <?php
}

// ══════════════════════════════════════════════════════════════
// PART 5: REMOVE OLD ELITE PORTAL — belt + suspenders approach
// ══════════════════════════════════════════════════════════════
add_action('wp_head', 'jc_kill_floating_sidebar', 1);
function jc_kill_floating_sidebar() {
    ?>
<style>
/* NUCLEAR OPTION: Kill floating Elite Portal completely */
#category-nav-hub { display: none !important; visibility: hidden !important; pointer-events: none !important; }
body.archive .ts-container,
body.category .ts-container,
body.single .ts-container { padding-right: 0 !important; }
</style>
    <?php
}

// ══════════════════════════════════════════════════════════════
// PART 6: AUTO-CLEANER FOR DEBUG MESSAGES
// ══════════════════════════════════════════════════════════════
add_action('wp_footer', 'jc_auto_cleaner_js', 99);
function jc_auto_cleaner_js() {
    ?>
<script>
/* ── AUTO-CLEANER FOR DEBUG MESSAGES ── */
(function() {
    function clean() {
        const forbidden = ["CHILD CONTENT-SINGLE LOADED", "LATEST JOBS NEWS"];
        document.querySelectorAll('div, span, section').forEach(el => {
            // Check for strict text match or partial including hyphen
            if (forbidden.some(text => el.innerText && el.innerText.trim() === text)) {
                el.style.setProperty('display', 'none', 'important');
            }
        });
    }
    document.addEventListener('DOMContentLoaded', clean);
    window.addEventListener('load', clean);
    setInterval(clean, 1000); // Continuous cleanup for dynamic content
})();
</script>
    <?php
}