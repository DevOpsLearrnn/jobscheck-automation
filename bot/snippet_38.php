<?php
/**
 * ============================================================
 * JOBSCHECK — FULL CUSTOM TEMPLATES (Theme Bypass)
 * ============================================================
 * Code Snippets mein add karo:
 *   Title : "JobsCheck Full Custom Templates"
 *   Run   : Everywhere
 *
 * Yeh kya karta hai:
 *   → Homepage aur Category pages ke liye theme COMPLETELY
 *     bypass ho jata hai. Poora HTML hum output karte hain.
 *   → Single post pages (job details) untouched rahenge.
 *   → WordPress loop real posts load karta hai.
 * ============================================================
 */

// ════════════════════════════════════════════════════════════════
//  MAINTENANCE MODE SAFETY SYSTEM
//  → Stale .maintenance file auto-delete (5 min se zyada purana)
//  → FS_TIMEOUT increase for updates
//  → Bulk update limiter (ek baar mein 1 plugin)
// ════════════════════════════════════════════════════════════════

// 1. Auto-delete stale .maintenance file
add_action('init', 'jc_cleanup_stale_maintenance', 1);
function jc_cleanup_stale_maintenance() {
    $maint = ABSPATH . '.maintenance';
    if (file_exists($maint)) {
        $age = time() - filemtime($maint);
        // Agar 5 minute (300 seconds) se zyada purana hai to delete karo
        if ($age > 300) {
            @unlink($maint);
            // Log karo
            error_log("JC: Stale .maintenance file deleted (age: {$age}s)");
        }
    }
}

// 2. FS_TIMEOUT badhao - file operations ke liye
if (!defined('FS_TIMEOUT')) {
    define('FS_TIMEOUT', 120); // 30s se badhake 120s
}
if (!defined('FS_CONNECT_TIMEOUT')) {
    define('FS_CONNECT_TIMEOUT', 60); // 30s se badhake 60s
}

// 3. Bulk update limiter - ek baar mein sirf 1 plugin update hogi
// Ye WordPress Admin se update karte waqt bhi apply hota hai
add_filter('upgrader_pre_install', 'jc_rate_limit_updates', 10, 2);
function jc_rate_limit_updates($response, $hook_extra) {
    // Sirf plugin updates par apply karo
    if (!isset($hook_extra['plugin'])) return $response;
    
    // Last update ka time check karo
    $last_update = get_transient('jc_last_plugin_update');
    if ($last_update) {
        $wait = 5 - (time() - $last_update); // 5 second gap ensure karo
        if ($wait > 0) {
            sleep($wait);
        }
    }
    return $response;
}

add_action('upgrader_process_complete', 'jc_mark_update_done', 5);
function jc_mark_update_done($upgrader, $hook_extra = []) {
    if (isset($hook_extra['type']) && $hook_extra['type'] === 'plugin') {
        set_transient('jc_last_plugin_update', time(), 60);
    }
}

// 4. Agar update fail ho toh .maintenance file delete karo
add_action('upgrader_process_complete', 'jc_post_update_cleanup', 999, 2);
function jc_post_update_cleanup($upgrader, $hook_extra = []) {
    $maint = ABSPATH . '.maintenance';
    // Update ke baad maintenance file ko delete karo
    if (file_exists($maint)) {
        @unlink($maint);
        error_log("JC: .maintenance file cleaned up after upgrade process.");
    }
}


add_action('wp_enqueue_scripts', 'jc_dequeue_theme_styles_and_scripts', 999);
function jc_dequeue_theme_styles_and_scripts() {
    if (!is_home() && !is_front_page() && !is_category() && !is_archive() && !is_tag()) return;
    global $wp_styles;
    if ($wp_styles) {
        // Registered style handles ko loop karo
        foreach (array_keys($wp_styles->registered) as $handle) {
            // Theme + plugin CSS hatao (sirf WordPress core CSS rakhenge)
            if (
                $handle !== 'admin-bar' &&
                $handle !== 'dashicons' &&
                strpos($handle, 'wp-block') === false
            ) {
                wp_dequeue_style($handle);
                wp_deregister_style($handle);
            }
        }
    }
    global $wp_scripts;
    if ($wp_scripts) {
        foreach (array_keys($wp_scripts->registered) as $handle) {
            if (
                $handle !== 'admin-bar' &&
                $handle !== 'jquery' &&
                $handle !== 'jquery-core' &&
                $handle !== 'jquery-migrate'
            ) {
                wp_dequeue_script($handle);
                wp_deregister_script($handle);
            }
        }
    }
}

// ── Register Custom Post Meta for REST API ───────────────────
add_action('init', 'jc_register_post_meta_fields');
function jc_register_post_meta_fields() {
    register_post_meta('post', '_company_logo_url', [
        'show_in_rest'  => true,
        'single'        => true,
        'type'          => 'string',
        'auth_callback' => function() { return current_user_can('edit_posts'); }
    ]);
    register_post_meta('post', '_job_vacancies', [
        'show_in_rest'  => true,
        'single'        => true,
        'type'          => 'string',
        'auth_callback' => function() { return current_user_can('edit_posts'); }
    ]);
}

// ── Template intercept ────────────────────────────────────────
add_action('template_redirect', 'jc_intercept_templates', 1);
function jc_intercept_templates() {
    $request_uri = $_SERVER['REQUEST_URI'];
    // Handle both "posts" and "static page" front page settings
    $front_page_id = (int) get_option('page_on_front');
    $is_homepage = is_home() || is_front_page() || ($front_page_id && is_page($front_page_id));
    if ($is_homepage) {
        jc_render_homepage();
        exit;
    }
    if (strpos($request_uri, '/all-jobs') !== false) {
        global $paged, $wp_query;
        $paged = (get_query_var('paged')) ? get_query_var('paged') : 1;
        if (get_query_var('page')) {
            $paged = get_query_var('page');
        }
        $args = [
            'post_type'      => 'post',
            'post_status'    => 'publish',
            'paged'          => $paged,
            'posts_per_page' => 12
        ];
        $wp_query = new WP_Query($args);
        $count = wp_count_posts()->publish;
        jc_render_category('All Jobs', 'Browse all government and private job updates', $count, 'all-jobs', '💼');
        exit;
    }
    if (strpos($request_uri, '/all-categories') !== false || strpos($request_uri, '/categories') !== false) {
        jc_render_all_categories_page();
        exit;
    }
    if (is_category() || is_archive() || is_tag()) {
        jc_render_category();
        exit;
    }
}

function jc_get_dynamic_nav_items() {
    $locations = get_nav_menu_locations();
    $menu_id = null;
    if (!empty($locations)) {
        foreach (['main', 'primary', 'header', 'navigation'] as $loc) {
            if (isset($locations[$loc])) {
                $menu_id = $locations[$loc];
                break;
            }
        }
        if (!$menu_id) {
            $menu_id = reset($locations);
        }
    }
    if (!$menu_id) {
        $menus = wp_get_nav_menus();
        if (!empty($menus)) {
            foreach ($menus as $m) {
                if (stripos($m->name, 'main') !== false || stripos($m->name, 'primary') !== false) {
                    $menu_id = $m->term_id;
                    break;
                }
            }
            if (!$menu_id) {
                $menu_id = $menus[0]->term_id;
            }
        }
    }
    if (!$menu_id) {
        return false;
    }
    $items = wp_get_nav_menu_items($menu_id);
    if (empty($items)) {
        return false;
    }
    $menu_tree = [];
    $items_by_id = [];
    foreach ($items as $item) {
        $item->children = [];
        $items_by_id[$item->ID] = $item;
    }
    foreach ($items as $item) {
        if ($item->menu_item_parent && isset($items_by_id[$item->menu_item_parent])) {
            $items_by_id[$item->menu_item_parent]->children[] = $item;
        } else {
            $menu_tree[] = $item;
        }
    }
    $nav_items = [];
    foreach ($menu_tree as $item) {
        $sub = false;
        if (!empty($item->children)) {
            $sub = [];
            foreach ($item->children as $child) {
                $sub[] = [$child->title, $child->url];
            }
        }
        $nav_items[] = [
            'label' => $item->title,
            'url' => $item->url,
            'sub' => $sub
        ];
    }
    return $nav_items;
}

// ════════════════════════════════════════════════════════════════
//  SHARED: Navigation HTML
// ════════════════════════════════════════════════════════════════
function jc_navbar_html($active = '') {
    $nav_items = jc_get_dynamic_nav_items();
    if (!$nav_items) {
        $nav_items = [
            ['label' => 'Home',              'url' => home_url('/'),                                          'sub' => false],
            ['label' => 'Govt Jobs',         'url' => home_url('/category/all-india-govt-job/'),              'sub' => [
                ['Railway Jobs',   home_url('/category/railway-jobs/')],
                ['Banking Jobs',   home_url('/category/banking-jobs/')],
                ['Defence Jobs',   home_url('/category/defence-jobs/')],
                ['SSC / UPSC',     home_url('/category/all-india-govt-job/')],
            ]],
            ['label' => 'By Education',      'url' => '#',                                                    'sub' => [
                ['10th Pass Jobs', home_url('/category/10th-jobs/')],
                ['12th Pass Jobs', home_url('/category/12th-jobs/')],
                ['Graduate Jobs',  home_url('/category/graduation-jobs/')],
                ['Fresher Jobs',   home_url('/category/fresher-jobs/')],
            ]],
            ['label' => 'Private Jobs',      'url' => home_url('/category/private-jobs/'),                   'sub' => false],
            ['label' => 'Gulf Jobs',         'url' => home_url('/category/gulf-jobs/'),                      'sub' => false],
            ['label' => 'Latest Jobs News',  'url' => home_url('/category/latest-jobs-news/'),               'sub' => false],
            ['label' => 'More',              'url' => '#',                                                    'sub' => [
                ['Admit Cards',    home_url('/category/admit-card/')],
                ['Results',        home_url('/category/result/')],
                ['Syllabus',       home_url('/category/syllabus/')],
                ['Work From Home', home_url('/category/work-from-home/')],
            ]],
        ];
    }

    ob_start(); ?>
<nav id="jc-nav">
    <div class="jc-nav-inner">
        <!-- Logo -->
        <a href="<?php echo home_url('/'); ?>" class="jc-logo">
            Jobs<span>Check</span>
        </a>

        <!-- Desktop Menu -->
        <ul class="jc-hdr-menu">
            <?php foreach ($nav_items as $item): ?>
            <li class="jc-hdr-menu-item <?php echo $item['sub'] ? 'has-sub' : ''; ?>">
                <a href="<?php echo esc_url($item['url']); ?>" class="jc-hdr-menu-link">
                    <?php echo esc_html($item['label']); ?>
                    <?php if ($item['sub']): ?><svg width="10" height="6" viewBox="0 0 10 6" fill="none"><path d="M1 1l4 4 4-4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg><?php endif; ?>
                </a>
                <?php if ($item['sub']): ?>
                <ul class="jc-hdr-submenu">
                    <?php foreach ($item['sub'] as $sub): ?>
                    <li><a href="<?php echo esc_url($sub[1]); ?>"><?php echo esc_html($sub[0]); ?></a></li>
                    <?php endforeach; ?>
                </ul>
                <?php endif; ?>
            </li>
            <?php endforeach; ?>
        </ul>

        <!-- Right: Search + Login -->
        <div class="jc-nav-right">
            <button class="jc-search-toggle" id="jcSearchToggle" aria-label="Search">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
            </button>

            <!-- Hamburger (mobile) -->
            <button class="jc-hamburger" id="jcHamburger" aria-label="Menu">
                <span></span><span></span><span></span>
            </button>
        </div>
    </div>

    <!-- Mobile Drawer -->
    <div class="jc-mobile-drawer" id="jcMobileDrawer">
        <div class="jc-drawer-inner">
            <?php foreach ($nav_items as $item): ?>
            <a href="<?php echo esc_url($item['url']); ?>" class="jc-drawer-link"><?php echo esc_html($item['label']); ?></a>
            <?php if ($item['sub']): foreach ($item['sub'] as $sub): ?>
            <a href="<?php echo esc_url($sub[1]); ?>" class="jc-drawer-link sub"><?php echo esc_html($sub[0]); ?></a>
            <?php endforeach; endif; endforeach; ?>
        </div>
    </div>

    <!-- Search Bar -->
    <div class="jc-search-bar" id="jcSearchBar">
        <form action="<?php echo home_url('/'); ?>" method="get" class="jc-search-form">
            <input type="text" name="s" placeholder="SSC, Railway, Banking, UPSC jobs search karo..." autofocus>
            <button type="submit">Search</button>
        </form>
        <button class="jc-search-close" id="jcSearchClose">✕</button>
    </div>
</nav>
    <?php
    return ob_get_clean();
}

// ════════════════════════════════════════════════════════════════
//  SHARED: Footer HTML
// ════════════════════════════════════════════════════════════════
function jc_footer_html() { ob_start(); ?>
<footer class="jc-footer">
    <div class="jc-footer-inner">
        <div class="jc-footer-brand">
            <div class="jc-footer-logo">Jobs<span>Check</span></div>
            <p>India ki sabse tezi se badhne wali job portal. Govt, Private, Banking — sabhi jobs free mein.</p>
            <div class="jc-social">
                <a href="#" aria-label="Facebook">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M18 2h-3a5 5 0 00-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 011-1h3z"/></svg>
                </a>
                <a href="#" aria-label="Twitter/X">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                </a>
                <a href="#" aria-label="Instagram">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>
                </a>
            </div>
        </div>
        <div class="jc-footer-col">
            <h4>Govt Jobs</h4>
            <a href="<?php echo home_url('/category/all-india-govt-job/'); ?>">All India Govt</a>
            <a href="<?php echo home_url('/category/railway-jobs/'); ?>">Railway Jobs</a>
            <a href="<?php echo home_url('/category/banking-jobs/'); ?>">Banking Jobs</a>
            <a href="<?php echo home_url('/category/defence-jobs/'); ?>">Defence Jobs</a>
        </div>
        <div class="jc-footer-col">
            <h4>By Education</h4>
            <a href="<?php echo home_url('/category/10th-jobs/'); ?>">10th Pass Jobs</a>
            <a href="<?php echo home_url('/category/12th-jobs/'); ?>">12th Pass Jobs</a>
            <a href="<?php echo home_url('/category/graduation-jobs/'); ?>">Graduate Jobs</a>
            <a href="<?php echo home_url('/category/fresher-jobs/'); ?>">Fresher Jobs</a>
        </div>
        <div class="jc-footer-col">
            <h4>Resources</h4>
            <a href="<?php echo home_url('/category/admit-card/'); ?>">Admit Cards</a>
            <a href="<?php echo home_url('/category/result/'); ?>">Results</a>
            <a href="<?php echo home_url('/category/syllabus/'); ?>">Syllabus</a>
            <a href="<?php echo home_url('/category/work-from-home/'); ?>">Work From Home</a>
        </div>
    </div>
    <div class="jc-footer-bottom">
        <p>© <?php echo date('Y'); ?> JobsCheck.in — India Ki Job Site | Free Job Alerts</p>
        <div class="jc-footer-links">
            <a href="https://jobscheck.in/privacy-policy/">Privacy Policy</a>
            <a href="https://jobscheck.in/about-us/">About Us</a>
            <a href="https://jobscheck.in/contact-us/">Contact Us</a>
            <a href="https://jobscheck.in/terms-and-conditions/">Terms & Conditions</a>
        </div>
    </div>
</footer>
<?php return ob_get_clean(); }

// ════════════════════════════════════════════════════════════════
//  SHARED: CSS Variables + Nav CSS (used in both pages)
// ════════════════════════════════════════════════════════════════
function jc_base_css() { ?>
<style>
/* ═══════════════════════════════════════════════════════
   JOBSCHECK BASE CSS — v6 Complete Override
   ═══════════════════════════════════════════════════════ */
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
    --p:#2563eb; --pd:#1e40af; --pg:rgba(37,99,235,.1);
    --a:#f43f5e; --g:#10b981; --y:#f59e0b;
    --bg:#f0f4ff; --w:#fff;
    --t:#0f172a; --m:#64748b;
    --br:rgba(37,99,235,.1);
    --sh:0 4px 24px rgba(37,99,235,.07);
    --shl:0 20px 60px rgba(37,99,235,.13);
    --r:16px;
}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--t);font-family:'Outfit',sans-serif;line-height:1.6;overflow-x:hidden}
a{text-decoration:none;color:inherit}
img{max-width:100%;display:block}
button{font-family:inherit;cursor:pointer}

/* ── NAVIGATION ── */
#jc-nav{
    position:sticky;top:0;z-index:9000;
    background:rgba(255,255,255,.96);
    backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
    border-bottom:1px solid #e8eeff;
    box-shadow:0 2px 20px rgba(37,99,235,.06);
}
.jc-nav-inner{
    max-width:1280px;margin:0 auto;padding:0 24px;
    display:flex;align-items:center;gap:32px;
    height:64px;
}
.jc-logo{
    font-size:1.5rem;font-weight:900;color:#0f172a;
    letter-spacing:-1px;flex-shrink:0;
}
.jc-logo span{color:var(--p)}

/* Desktop Menu */
.jc-hdr-menu{list-style:none;display:flex;gap:4px;align-items:center;flex:1}
.jc-hdr-menu-item{position:relative}
.jc-hdr-menu-link{
    display:flex;align-items:center;gap:5px;
    padding:8px 12px;border-radius:10px;
    font-size:.875rem;font-weight:600;color:var(--m);
    transition:all .2s;white-space:nowrap;
}
.jc-hdr-menu-link:hover,.jc-hdr-menu-item:hover .jc-hdr-menu-link{color:var(--p);background:var(--pg)}
.jc-hdr-menu-link svg{transition:transform .2s;flex-shrink:0}
.jc-hdr-menu-item:hover .jc-hdr-menu-link svg{transform:rotate(180deg)}

/* Submenu */
.jc-hdr-submenu{
    position:absolute;top:100%;left:0;
    background:#fff;border-radius:14px;border:1px solid #e8eeff;
    box-shadow:0 20px 60px rgba(37,99,235,.12);
    min-width:220px;padding:8px;
    display:none;
    z-index:99999;list-style:none;
    margin-top:5px;
}
.jc-hdr-menu-item:hover .jc-hdr-submenu{display:block}
.jc-hdr-submenu a{
    display:block;padding:10px 14px;border-radius:10px;
    font-size:.85rem;font-weight:600;color:var(--m);
    transition:all .15s;
}
.jc-hdr-submenu a:hover{background:var(--pg);color:var(--p);padding-left:18px}

/* Nav Right */
.jc-nav-right{display:flex;align-items:center;gap:10px;margin-left:auto;flex-shrink:0}
.jc-nav-btn{
    padding:8px 18px;border-radius:50px;font-size:.82rem;font-weight:700;
    transition:all .2s;display:inline-flex;align-items:center;
}
.jc-nav-btn.outline{color:var(--p);border:1.5px solid var(--p)}
.jc-nav-btn.outline:hover{background:var(--p);color:#fff}
.jc-nav-btn.solid{background:var(--p);color:#fff;box-shadow:0 4px 12px var(--pg)}
.jc-nav-btn.solid:hover{background:var(--pd);transform:translateY(-1px)}
.jc-nav-avatar{
    width:36px;height:36px;border-radius:50%;
    background:linear-gradient(135deg,var(--p),#6366f1);
    color:#fff;font-weight:800;font-size:.9rem;
    display:flex;align-items:center;justify-content:center;
}
.jc-search-toggle{
    background:none;border:none;color:var(--m);
    padding:8px;border-radius:8px;transition:.2s;
    display:flex;align-items:center;
}
.jc-search-toggle:hover{background:var(--pg);color:var(--p)}
.jc-hamburger{
    display:none;background:none;border:none;
    flex-direction:column;gap:5px;padding:6px;
}
.jc-hamburger span{
    display:block;width:22px;height:2px;
    background:var(--t);border-radius:2px;transition:.3s;
}
.jc-hamburger.open span:nth-child(1){transform:rotate(45deg) translate(5px,5px)}
.jc-hamburger.open span:nth-child(2){opacity:0}
.jc-hamburger.open span:nth-child(3){transform:rotate(-45deg) translate(5px,-5px)}

/* Mobile drawer */
.jc-mobile-drawer{
    display:none;
    position:fixed;top:64px;left:0;right:0;bottom:0;
    background:#fff;z-index:8999;
    overflow-y:auto;transform:translateX(-100%);
    transition:transform .3s cubic-bezier(.4,0,.2,1);
}
.jc-mobile-drawer.open{transform:translateX(0)}
.jc-drawer-inner{padding:20px}
.jc-drawer-link{
    display:block;padding:14px 16px;
    font-weight:600;color:var(--t);
    border-bottom:1px solid #f1f5f9;
    transition:.2s;
}
.jc-drawer-link.sub{padding-left:32px;color:var(--m);font-size:.9rem}
.jc-drawer-link:hover{color:var(--p);padding-left:22px}

/* Search bar */
.jc-search-bar{
    position:fixed;top:64px;left:0;right:0;z-index:8998;
    background:#fff;border-bottom:2px solid var(--p);
    padding:14px 24px;
    box-shadow:0 10px 40px rgba(37,99,235,.1);
    display:none;align-items:center;gap:12px;
}
.jc-search-bar.open{display:flex}
.jc-search-form{flex:1;display:flex;gap:0;
    background:#f0f4ff;border-radius:12px;overflow:hidden;border:2px solid #e8eeff}
.jc-search-form:focus-within{border-color:var(--p)}
.jc-search-form input{
    flex:1;padding:12px 16px;border:none;background:transparent;
    font-family:inherit;font-size:.95rem;color:var(--t);outline:none;
}
.jc-search-form button{
    padding:12px 20px;background:var(--p);color:#fff;
    border:none;font-weight:700;font-size:.85rem;
    font-family:inherit;transition:.2s;
}
.jc-search-form button:hover{background:var(--pd)}
.jc-search-close{
    background:none;border:none;color:var(--m);
    font-size:1.2rem;padding:8px;border-radius:8px;
}
.jc-search-close:hover{background:#f1f5f9;color:var(--t)}

/* ── FOOTER ── */
.jc-footer{background:#0f172a;padding:60px 24px 0;margin-top:80px}
.jc-footer-inner{
    max-width:1280px;margin:0 auto;
    display:grid;grid-template-columns:2fr 1fr 1fr 1fr;gap:48px;
    padding-bottom:48px;border-bottom:1px solid rgba(255,255,255,.08);
}
.jc-footer-logo{font-size:1.8rem;font-weight:900;color:#fff;margin-bottom:12px;letter-spacing:-1px}
.jc-footer-logo span{color:#60a5fa}
.jc-footer-brand p{color:#94a3b8;font-size:.9rem;line-height:1.7;margin-bottom:20px}
.jc-social{display:flex;gap:10px}
.jc-social a{
    width:38px;height:38px;border-radius:10px;
    background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.1);
    display:flex;align-items:center;justify-content:center;
    color:#94a3b8;transition:.2s;
}
.jc-social a:hover{background:var(--p);border-color:var(--p);color:#fff;transform:translateY(-2px)}
.jc-footer-col h4{color:#fff;font-size:.85rem;font-weight:800;text-transform:uppercase;letter-spacing:1px;margin-bottom:20px}
.jc-footer-col a{display:block;color:#94a3b8;font-size:.9rem;margin-bottom:10px;transition:.2s;font-weight:500}
.jc-footer-col a:hover{color:#60a5fa;padding-left:4px}
.jc-footer-bottom{
    max-width:1280px;margin:0 auto;
    display:flex;justify-content:space-between;align-items:center;
    padding:20px 0;flex-wrap:wrap;gap:12px;
}
.jc-footer-bottom p{color:#64748b;font-size:.85rem}
.jc-footer-links{display:flex;gap:20px}
.jc-footer-links a{color:#64748b;font-size:.85rem;transition:.2s}
.jc-footer-links a:hover{color:#94a3b8}

/* Responsive */
@media(max-width:1024px){.jc-hdr-menu{display:none}.jc-hamburger{display:flex}.jc-mobile-drawer{display:block}.jc-nav-btn{display:none}}
@media(max-width:768px){.jc-footer-inner{grid-template-columns:1fr 1fr;gap:32px}.jc-footer-bottom{flex-direction:column;text-align:center}}
@media(max-width:480px){.jc-footer-inner{grid-template-columns:1fr}}

/* ── ADMIN BAR FIX ── */
.admin-bar #jc-nav{top:32px}
@media screen and (max-width:782px){.admin-bar #jc-nav{top:46px}}
</style>
<?php }

function jc_render_panel($title, $category_slug, $icon_html, $header_class, $view_all_url) {
    $args = [
        'category_name' => $category_slug,
        'posts_per_page' => 8,
        'post_status' => 'publish',
        'ignore_sticky_posts' => 1
    ];
    $query = new WP_Query($args);
    ?>
    <div class="jc-panel">
        <div class="jc-p-head <?php echo $header_class; ?>"><?php echo $icon_html; ?> <?php echo esc_html($title); ?></div>
        <div class="jc-p-list">
            <?php if ($query->have_posts()): ?>
                <ul>
                    <?php while ($query->have_posts()): $query->the_post(); ?>
                        <li>
                            <a href="<?php the_permalink(); ?>"><?php the_title(); ?></a>
                        </li>
                    <?php endwhile; wp_reset_postdata(); ?>
                </ul>
            <?php else: ?>
                <div class="jc-p-empty">No updates available</div>
            <?php endif; ?>
        </div>
        <div class="jc-p-footer">
            <a href="<?php echo esc_url($view_all_url); ?>" class="jc-p-view-all">View All →</a>
        </div>
    </div>
    <?php
}

// ════════════════════════════════════════════════════════════════
//  PAGE 1: HOMEPAGE
// ════════════════════════════════════════════════════════════════
function jc_render_homepage() {
    // Real posts query with pagination support (5 posts per page)
    $paged = (get_query_var('paged')) ? get_query_var('paged') : 1;
    if (get_query_var('page')) {
        $paged = get_query_var('page');
    }
    $args = [
        'posts_per_page'      => 5, 
        'post_status'         => 'publish', 
        'ignore_sticky_posts' => 1,
        'paged'               => $paged
    ];
    $recent = new WP_Query($args);

    $cats = [
        ['Govt Jobs',       '/category/all-india-govt-job/', '🏛️', '#dbeafe', '#2563eb'],
        ['Railway',         '/category/railway-jobs/',       '🚂', '#ede9fe', '#7c3aed'],
        ['Banking',         '/category/banking-jobs/',       '🏦', '#fef3c7', '#d97706'],
        ['Defence',         '/category/defence-jobs/',       '⚔️', '#ffe4e6', '#e11d48'],
        ['Private Jobs',    '/category/private-jobs/',       '🏢', '#d1fae5', '#059669'],
        ['10th Pass',       '/category/10th-jobs/',          '📚', '#fed7aa', '#ea580c'],
        ['12th Pass',       '/category/12th-jobs/',          '📖', '#bbf7d0', '#16a34a'],
        ['Graduate',        '/category/graduation-jobs/',    '🎓', '#f3e8ff', '#9333ea'],
        ['Admit Card',      '/category/admit-card/',         '🪪', '#bae6fd', '#0284c7'],
        ['Results',         '/category/result/',             '📊', '#fbcfe8', '#db2777'],
        ['Gulf Jobs',       '/category/gulf-jobs/',          '✈️', '#fecdd3', '#be185d'],
        ['Work From Home',  '/category/work-from-home/',     '🏠', '#d9f99d', '#65a30d'],
    ];

    ob_start();
    ?>
<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Latest Govt & Private Jobs 2026 | Free Job Alerts - JobsCheck.in</title>
<meta name="description" content="Find latest Govt Jobs, Private Jobs, Banking, Railway vacancies. Free daily job alerts at JobsCheck.in">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
<?php wp_head(); ?>
<?php jc_base_css(); ?>
<style>
/* ── HOMEPAGE SPECIFIC CSS ── */

/* Hero */
.jc-hero{
    background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 45%,#2563eb 100%);
    padding:72px 24px 64px;text-align:center;position:relative;overflow:hidden;
}
.jc-hero::before{
    content:'';position:absolute;inset:0;
    background:
        radial-gradient(ellipse at 15% 50%,rgba(99,102,241,.25) 0%,transparent 50%),
        radial-gradient(ellipse at 85% 20%,rgba(59,130,246,.2) 0%,transparent 40%),
        url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none'%3E%3Ccircle cx='30' cy='30' r='1' fill='%23ffffff' fill-opacity='0.04'/%3E%3C/g%3E%3C/svg%3E");
}
.jc-hero::after{
    content:'';position:absolute;bottom:0;left:0;right:0;
    height:4px;background:linear-gradient(90deg,#f43f5e,#f59e0b,#10b981,#2563eb,#a855f7);
}
.jc-hero-inner{position:relative;z-index:1;max-width:820px;margin:0 auto}

.jc-live-pill{
    display:inline-flex;align-items:center;gap:8px;
    background:rgba(244,63,94,.12);border:1px solid rgba(244,63,94,.25);
    color:#fb7185;padding:6px 16px;border-radius:50px;
    font-size:.72rem;font-weight:700;text-transform:uppercase;letter-spacing:1.5px;
    margin-bottom:24px;
}
.jc-live-dot{
    width:7px;height:7px;background:#f43f5e;border-radius:50%;
    animation:livePulse 1.5s ease-in-out infinite;
}
@keyframes livePulse{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(.7);opacity:.5}}

.jc-hero h1{
    font-size:clamp(2rem,5vw,3.5rem);font-weight:900;
    color:#fff;line-height:1.1;margin-bottom:16px;letter-spacing:-2px;
}
.jc-hero h1 .gr{
    background:linear-gradient(90deg,#60a5fa,#a78bfa,#f472b6);
    -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;
}
.jc-hero p{
    color:rgba(255,255,255,.7);font-size:1.1rem;
    margin-bottom:36px;font-weight:400;max-width:600px;margin-left:auto;margin-right:auto;
}

/* Hero Search */
.jc-hero-search{
    display:flex;background:#fff;border-radius:16px;
    overflow:hidden;box-shadow:0 25px 60px rgba(0,0,0,.3);
    max-width:620px;margin:0 auto 24px;
}
.jc-hero-search input{
    flex:1;border:none;padding:18px 22px;
    font-size:1rem;font-family:inherit;color:#0f172a;outline:none;
}
.jc-hero-search input::placeholder{color:#94a3b8}
.jc-hero-search button{
    background:var(--p);color:#fff;border:none;
    padding:18px 28px;font-weight:700;font-size:.92rem;
    font-family:inherit;white-space:nowrap;transition:.2s;
    display:flex;align-items:center;gap:8px;
}
.jc-hero-search button:hover{background:var(--pd)}

.jc-hero-tags{display:flex;gap:8px;justify-content:center;flex-wrap:wrap}
.jc-hero-tag{
    background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.2);
    color:rgba(255,255,255,.85);padding:6px 14px;border-radius:50px;
    font-size:.78rem;font-weight:600;transition:.2s;
}
.jc-hero-tag:hover{background:rgba(255,255,255,.2);color:#fff}

/* Stats Bar */
.jc-stats{background:#fff;border-bottom:1px solid #e8eeff;padding:20px 24px}
.jc-stats-inner{
    max-width:1280px;margin:0 auto;
    display:grid;grid-template-columns:repeat(4,1fr);
}
.jc-stat{
    text-align:center;padding:8px 16px;
    border-right:1px solid #e8eeff;
}
.jc-stat:last-child{border-right:none}
.jc-stat-num{font-size:1.7rem;font-weight:900;color:var(--p);display:block;line-height:1}
.jc-stat-lbl{font-size:.72rem;color:var(--m);font-weight:600;text-transform:uppercase;letter-spacing:.5px;margin-top:5px;display:block}

/* Section */
.jc-section{max-width:1280px;margin:0 auto;padding:48px 24px 0}
.jc-sec-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:24px}
.jc-sec-title{font-size:1.4rem;font-weight:800;color:var(--t);display:flex;align-items:center;gap:10px}
.jc-sec-title img, .jc-sec-title .emoji{width:1.4em !important;height:1.4em !important;object-fit:contain;flex-shrink:0}
.jc-sec-link{font-size:.85rem;font-weight:700;color:var(--p);display:flex;align-items:center;gap:4px}
.jc-sec-link:hover{color:var(--pd)}

/* Category Cards */
.jc-cat-grid{
    display:grid;grid-template-columns:repeat(6,1fr);gap:14px;
}
.jc-cat-card{
    background:#fff;border:1.5px solid #e8eeff;border-radius:16px;
    padding:22px 14px;text-align:center;
    transition:all .3s cubic-bezier(.4,0,.2,1);
    box-shadow:0 2px 8px rgba(37,99,235,.04);
    display:flex;flex-direction:column;align-items:center;gap:10px;
}
.jc-cat-card:hover{
    transform:translateY(-6px);
    box-shadow:0 16px 40px rgba(37,99,235,.14);
    border-color:var(--p);
}
.jc-cat-icon{
    width:54px;height:54px;border-radius:15px;
    display:flex;align-items:center;justify-content:center;
    font-size:1.7rem;transition:.3s;
}
.jc-cat-card:hover .jc-cat-icon{transform:scale(1.12)}
.jc-cat-name{font-size:.82rem;font-weight:700;color:var(--t);line-height:1.3}
.jc-cat-card:hover .jc-cat-name{color:var(--p)}

/* Job Feed */
.jc-feed{display:flex;flex-direction:column;gap:14px}

/* Job Card (homepage version) */
.jc-hcard{
    background:#fff;border-radius:16px;border:1.5px solid #e8eeff;
    display:flex;overflow:hidden;
    transition:all .3s cubic-bezier(.4,0,.2,1);
    box-shadow:0 2px 10px rgba(37,99,235,.04);
}
.jc-hcard:hover{
    border-color:var(--p);transform:translateX(4px);
    box-shadow:0 8px 30px rgba(37,99,235,.12);
}
.jc-hcard-bar{width:4px;background:linear-gradient(180deg,var(--p),#6366f1);flex-shrink:0}
.jc-hcard-logo-wrap{
    width:120px;flex-shrink:0;
    display:flex;flex-direction:column;align-items:center;justify-content:center;
    gap:8px;padding:14px 10px;
    background:#fff;border-right:1px solid #eef2ff;
}
.jc-hcard-avatar{
    width:80px;height:80px;border-radius:18px;
    display:flex;align-items:center;justify-content:center;
    font-size:2rem;font-weight:800;
    flex-shrink:0;
}
.jc-hcard-logo-img{
    width:80px;height:80px;object-fit:contain;
    border-radius:14px;
    background:#fff;
    border:1.5px solid #e8eef8;
    padding:8px;
    box-sizing:border-box;
}
.jc-hcard-vacancy{
    font-size:.65rem;font-weight:700;color:#5a6a85;
    text-align:center;line-height:1.3;
    background:#eef2ff;border-radius:50px;
    padding:3px 10px;white-space:nowrap;
    max-width:100px;overflow:hidden;text-overflow:ellipsis;
    border:1px solid #dde4f5;
}
.jc-hcard-body{flex:1;padding:16px 20px;display:flex;flex-direction:column;justify-content:center;gap:8px}
.jc-hcard-title{font-size:1rem;font-weight:700;color:var(--t);line-height:1.4;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.jc-hcard:hover .jc-hcard-title{color:var(--p)}
.jc-hcard-meta{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.jc-tag{display:inline-flex;align-items:center;gap:4px;padding:3px 10px;border-radius:50px;font-size:.7rem;font-weight:700}
.jc-tag-blue{background:#eff6ff;color:#2563eb}
.jc-tag-green{background:#f0fdf4;color:#059669}
.jc-tag-red{background:#fff1f2;color:#e11d48}
.jc-tag-gold{background:#fffbeb;color:#d97706}
.jc-tag-purple{background:#f5f3ff;color:#7c3aed}
.jc-hcard-right{padding:16px 20px;display:flex;flex-direction:column;align-items:flex-end;justify-content:center;gap:8px;flex-shrink:0}
.jc-hcard-btn{
    background:var(--p);color:#fff;padding:9px 18px;
    border-radius:50px;font-size:.78rem;font-weight:700;
    white-space:nowrap;transition:.2s;
    box-shadow:0 4px 12px var(--pg);
}
.jc-hcard:hover .jc-hcard-btn{background:var(--pd)}
.jc-hcard-date{font-size:.7rem;color:var(--m);font-weight:500;text-align:right}

/* No posts */
.jc-empty{text-align:center;padding:60px;color:var(--m);font-size:1rem;background:#fff;border-radius:16px;border:1.5px dashed #e8eeff}

@media(max-width:1024px){.jc-cat-grid{grid-template-columns:repeat(4,1fr)}}
@media(max-width:768px){
    .jc-cat-grid{grid-template-columns:repeat(3,1fr)}
    .jc-stats-inner{grid-template-columns:repeat(2,1fr)}
    .jc-stat:nth-child(2){border-right:none}
    .jc-hcard-logo-wrap{width:90px;padding:10px 6px}
    .jc-hcard-avatar{width:60px;height:60px;font-size:1.5rem;border-radius:14px}
    .jc-hcard-right{padding:12px}
}
@media(max-width:480px){
    .jc-cat-grid{grid-template-columns:repeat(2,1fr)}
    .jc-hcard-logo-wrap{display:none}
    .jc-hcard-body{padding:12px 14px}
}

/* Panels Grid Layout */
.jc-panels-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px;
    margin-top: 30px;
}
.jc-panel {
    background: #fff;
    border: 1.5px solid #e8eeff;
    border-radius: 20px;
    box-shadow: 0 4px 20px rgba(37,99,235,.03);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    height: 480px;
    transition: all 0.3s ease;
}
.jc-panel:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 30px rgba(37,99,235,.1);
    border-color: var(--p);
}
.jc-p-head {
    font-size: 1.1rem;
    font-weight: 800;
    padding: 15px 20px;
    border-bottom: 1.5px solid #e8eeff;
    display: flex;
    align-items: center;
    gap: 10px;
}
.jc-p-head img.emoji, .jc-p-head img {
    width: 24px !important;
    height: 24px !important;
    display: inline-block !important;
    margin: 0 !important;
    vertical-align: middle !important;
}
.jc-p-head.govt { background: #eff6ff; color: #1e40af; }
.jc-p-head.admit { background: #faf5ff; color: #6b21a8; }
.jc-p-head.results { background: #f0fdf4; color: #166534; }
.jc-p-head.private { background: #fffbeb; color: #92400e; }

.jc-p-list {
    flex: 1;
    overflow-y: auto;
    padding: 15px;
}
.jc-p-list::-webkit-scrollbar { width: 4px; }
.jc-p-list::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }

.jc-p-list ul {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 10px;
}
.jc-p-list li {
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid #f1f5f9;
    background: #f8fafc;
    transition: all 0.2s ease;
}
.jc-p-list li:hover {
    background: #eff6ff;
    border-color: #bfdbfe;
    transform: translateX(4px);
}
.jc-p-list a {
    font-size: 0.82rem;
    font-weight: 600;
    color: #1e293b;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    line-height: 1.4;
}
.jc-p-list a:hover {
    color: var(--p);
}
.jc-p-empty {
    font-size: 0.85rem;
    color: var(--m);
    text-align: center;
    padding: 20px;
}
.jc-p-footer {
    padding: 12px 20px;
    border-top: 1px solid #e8eeff;
    text-align: center;
    background: #f8fafc;
}
.jc-p-view-all {
    font-size: 0.8rem;
    font-weight: 700;
    color: var(--p);
    transition: all 0.2s ease;
}
.jc-p-view-all:hover {
    color: var(--pd);
}
/* Professional List-based Pagination Styling */
ul.page-numbers {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 8px;
    list-style: none !important;
    padding: 0;
    margin: 32px 0 0;
}
ul.page-numbers li {
    list-style: none !important;
    margin: 0 !important;
    padding: 0 !important;
}
ul.page-numbers a, ul.page-numbers span {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-width: 40px;
    height: 40px;
    padding: 0 14px;
    border-radius: 10px;
    border: 1.5px solid #e8eeff;
    background: #fff;
    color: #1e293b;
    font-size: 0.9rem;
    font-weight: 700;
    text-decoration: none;
    transition: all 0.2s ease;
    box-shadow: 0 2px 8px rgba(37,99,235,.03);
}
ul.page-numbers span.current {
    background: var(--p) !important;
    color: #fff !important;
    border-color: var(--p) !important;
    box-shadow: 0 4px 12px var(--pg) !important;
}
ul.page-numbers a:hover {
    background: #eff6ff !important;
    border-color: var(--p) !important;
    color: var(--p) !important;
    transform: translateY(-2px);
}
@media(max-width: 768px) {
    .jc-panels-grid { grid-template-columns: 1fr; }
}
</style>
</head>
<body <?php body_class('jc-homepage'); ?>>
<?php if(function_exists('wp_body_open')) wp_body_open(); ?>

<?php echo jc_navbar_html(); ?>

<!-- ── HERO ─────────────────────────────── -->
<section class="jc-hero" aria-label="Search Jobs">
    <div class="jc-hero-inner">
        <div class="jc-live-pill"><span class="jc-live-dot"></span>Live Job Alerts — Updated Daily</div>
        <h1>India Ki Sabse Badi<br><span class="gr">Free Job Portal</span></h1>
        <p>Govt, Private, Banking, Railway — Sabhi Jobs Ek Jagah. Roz Naye Job Alerts.</p>
        <form class="jc-hero-search" action="<?php echo home_url('/'); ?>" method="get">
            <input type="text" name="s" placeholder="SSC, Railway, Banking, UPSC jobs search karo...">
            <button type="submit">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
                Search
            </button>
        </form>
        <div class="jc-hero-tags">
            <a href="<?php echo home_url('/category/all-india-govt-job/'); ?>" class="jc-hero-tag">🏛️ Govt Jobs</a>
            <a href="<?php echo home_url('/category/railway-jobs/'); ?>" class="jc-hero-tag">🚂 Railway</a>
            <a href="<?php echo home_url('/category/banking-jobs/'); ?>" class="jc-hero-tag">🏦 Banking</a>
            <a href="<?php echo home_url('/category/private-jobs/'); ?>" class="jc-hero-tag">🏢 Private</a>
            <a href="<?php echo home_url('/category/admit-card/'); ?>" class="jc-hero-tag">🪪 Admit Card</a>
        </div>
    </div>
</section>

<!-- ── STATS ─────────────────────────────── -->
<div class="jc-stats">
    <div class="jc-stats-inner">
        <div class="jc-stat"><span class="jc-stat-num">50,000+</span><span class="jc-stat-lbl">Total Jobs</span></div>
        <div class="jc-stat"><span class="jc-stat-num">Daily</span><span class="jc-stat-lbl">New Alerts</span></div>
        <div class="jc-stat"><span class="jc-stat-num">Free</span><span class="jc-stat-lbl">Always Free</span></div>
        <div class="jc-stat"><span class="jc-stat-num">All India</span><span class="jc-stat-lbl">Coverage</span></div>
    </div>
</div>

<!-- ── CATEGORIES ─────────────────────────── -->
<div class="jc-section">
    <div class="jc-sec-head">
        <h2 class="jc-sec-title">🗂️ Categories Browse Karo</h2>
        <a href="<?php echo home_url('/categories/'); ?>" class="jc-sec-link">View All →</a>
    </div>
    <div class="jc-cat-grid">
        <?php foreach ($cats as $c): ?>
        <a href="<?php echo home_url($c[1]); ?>" class="jc-cat-card">
            <div class="jc-cat-icon" style="background:<?php echo $c[3]; ?>"><?php echo $c[2]; ?></div>
            <span class="jc-cat-name"><?php echo esc_html($c[0]); ?></span>
        </a>
        <?php endforeach; ?>
    </div>
</div>

<!-- ── PANELS GRID ────────────────────────── -->
<div class="jc-section">
    <div class="jc-panels-grid">
        <?php 
        jc_render_panel('Govt Job Alerts', 'all-india-govt-job', '🏛️', 'govt', home_url('/category/all-india-govt-job/')); 
        jc_render_panel('Private MNC Jobs', 'private-jobs', '🏢', 'private', home_url('/category/private-jobs/')); 
        jc_render_panel('Check Results', 'result', '📊', 'results', home_url('/category/result/')); 
        jc_render_panel('Admit Cards', 'admit-card', '🪪', 'admit', home_url('/category/admit-card/')); 
        ?>
    </div>
</div>

<!-- ── LATEST JOBS FEED ──────────────────── -->
<div class="jc-section" style="padding-bottom:20px">
    <div class="jc-sec-head">
        <h2 class="jc-sec-title">🔥 Latest Job Updates</h2>
        <a href="<?php echo home_url('/all-jobs/'); ?>" class="jc-sec-link">View All Jobs →</a>
    </div>
    <div class="jc-feed">
    <?php if ($recent->have_posts()):
        while ($recent->have_posts()): $recent->the_post();
            $cats_p = get_the_category();
            $date   = get_the_date('d M Y');
            $title  = get_the_title();
            $lc     = strtolower($title);
            // Smart badge + avatar color/emoji
            if (str_contains($lc,'admit')) { $tag = ['Admit Card','jc-tag-blue']; $av_bg='#dbeafe'; $av_color='#1d4ed8'; $av_emoji='🪪'; }
            elseif(str_contains($lc,'result'))  { $tag = ['Result','jc-tag-green'];  $av_bg='#d1fae5'; $av_color='#059669'; $av_emoji='📊'; }
            elseif(str_contains($lc,'railway')||str_contains($lc,'rrb'))  { $tag = ['Railway','jc-tag-purple']; $av_bg='#ede9fe'; $av_color='#7c3aed'; $av_emoji='🚂'; }
            elseif(str_contains($lc,'bank')||str_contains($lc,'ibps')||str_contains($lc,'sbi')) { $tag = ['Banking','jc-tag-blue']; $av_bg='#fef3c7'; $av_color='#d97706'; $av_emoji='🏦'; }
            elseif(str_contains($lc,'defence')||str_contains($lc,'army')||str_contains($lc,'navy')) { $tag = ['Defence','jc-tag-red']; $av_bg='#ffe4e6'; $av_color='#e11d48'; $av_emoji='⚔️'; }
            elseif(str_contains($lc,'gulf')||str_contains($lc,'dubai')||str_contains($lc,'uae')) { $tag = ['Gulf','jc-tag-blue']; $av_bg='#fce7f3'; $av_color='#be185d'; $av_emoji='✈️'; }
            elseif(str_contains($lc,'work from home')||str_contains($lc,'remote')||str_contains($lc,'wfh')) { $tag = ['WFH','jc-tag-green']; $av_bg='#d9f99d'; $av_color='#65a30d'; $av_emoji='🏠'; }
            else { $tag = ['Govt','jc-tag-gold']; $av_bg='#fef9c3'; $av_color='#b45309'; $av_emoji='🏛️'; }
            // Read stored logo URL and vacancy from post meta
            $company_logo_url = get_post_meta(get_the_ID(), '_company_logo_url', true);
            $vacancy_meta     = get_post_meta(get_the_ID(), '_job_vacancies', true);
            // Vacancy: prefer meta, fallback to content regex
            if ($vacancy_meta && $vacancy_meta !== '' && strtolower($vacancy_meta) !== 'not mentioned') {
                $vacancy_text = esc_html($vacancy_meta);
            } else {
                $content_raw  = get_the_content();
                $vacancy_text = 'Not Disclosed';
                if (preg_match('/(?:total\s+(?:posts?|vacancies?|seats?)|no\.?\s*of\s*(?:posts?|vacancies?))[:\s]+([\d,]+|various|multiple)/i', $content_raw, $vm)) {
                    $vacancy_text = ucwords(strtolower($vm[1]));
                } elseif (preg_match('/(?:^|[\s>])(\d+)\s*(?:posts?|vacancies?|seats?|openings?)(?:[\s<,.])/i', $content_raw, $vm2)) {
                    $vacancy_text = $vm2[1];
                }
            }
    ?>
        <a href="<?php the_permalink(); ?>" class="jc-hcard">
            <div class="jc-hcard-bar"></div>
            <div class="jc-hcard-logo-wrap">
                <?php if ($company_logo_url): ?>
                <img src="<?php echo esc_url($company_logo_url); ?>"
                     alt="<?php echo esc_attr($title); ?>"
                     class="jc-hcard-logo-img"
                     loading="lazy"
                     onerror="this.style.display='none';this.nextElementSibling.style.display='flex';">
                <div class="jc-hcard-avatar" style="background:<?php echo $av_bg; ?>;color:<?php echo $av_color; ?>;display:none"><?php echo $av_emoji; ?></div>
                <?php else: ?>
                <div class="jc-hcard-avatar" style="background:<?php echo $av_bg; ?>;color:<?php echo $av_color; ?>"><?php echo $av_emoji; ?></div>
                <?php endif; ?>
                <span class="jc-hcard-vacancy">Vacancy: <?php echo esc_html($vacancy_text); ?></span>
            </div>
            <div class="jc-hcard-body">
                <div class="jc-hcard-title"><?php echo esc_html($title); ?></div>
                <div class="jc-hcard-meta">
                    <span class="jc-tag <?php echo $tag[1]; ?>"><?php echo $tag[0]; ?></span>
                    <?php if ($cats_p): ?><span class="jc-tag jc-tag-gold"><?php echo esc_html($cats_p[0]->name); ?></span><?php endif; ?>
                </div>
            </div>
            <div class="jc-hcard-right">
                <span class="jc-hcard-btn">View →</span>
                <span class="jc-hcard-date">📅 <?php echo $date; ?></span>
            </div>
        </a>
    <?php endwhile; wp_reset_postdata();
    else: ?>
        <div class="jc-empty">Abhi koi job post nahi hai.</div>
    <?php endif; ?>
    </div>
    <!-- Pagination -->
    <div style="margin-top:32px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
        <?php echo paginate_links([
            'total' => $recent->max_num_pages,
            'current' => $paged,
            'type' => 'list',
            'prev_text' => '← Prev',
            'next_text' => 'Next →'
        ]); ?>
    </div>
</div>

<?php echo jc_footer_html(); ?>

<script>
(function(){
    // Hamburger toggle
    var ham = document.getElementById('jcHamburger');
    var drawer = document.getElementById('jcMobileDrawer');
    if(ham && drawer){
        ham.addEventListener('click', function(){
            var open = drawer.classList.toggle('open');
            ham.classList.toggle('open', open);
            document.body.style.overflow = open ? 'hidden' : '';
        });
    }
    // Search toggle
    var st = document.getElementById('jcSearchToggle');
    var sb = document.getElementById('jcSearchBar');
    var sc = document.getElementById('jcSearchClose');
    if(st && sb){
        st.addEventListener('click', function(){
            sb.classList.toggle('open');
            if(sb.classList.contains('open')) sb.querySelector('input').focus();
        });
    }
    if(sc && sb){ sc.addEventListener('click', function(){ sb.classList.remove('open'); }); }
    // Close drawer on link click
    document.querySelectorAll('.jc-drawer-link').forEach(function(a){
        a.addEventListener('click', function(){
            drawer.classList.remove('open');
            ham.classList.remove('open');
            document.body.style.overflow = '';
        });
    });
})();
</script>
<?php wp_footer(); ?>
</body>
</html>
<?php
    echo ob_get_clean();
}

// ════════════════════════════════════════════════════════════════
//  PAGE 2: CATEGORY / ARCHIVE PAGE
// ════════════════════════════════════════════════════════════════
function jc_render_category($custom_title = null, $custom_desc = null, $custom_count = null, $custom_slug = null, $custom_emoji = null) {
    global $paged, $wp_query;

    if ($custom_title !== null) {
        $cat_name  = $custom_title;
        $cat_desc  = $custom_desc;
        $cat_count = $custom_count;
        $cat_slug  = $custom_slug;
        $emoji     = $custom_emoji;
    } else {
        $cat      = get_queried_object();
        $cat_name = $cat ? $cat->name : 'Jobs';
        $cat_desc = ($cat && $cat->description) ? $cat->description : 'Latest job notifications and updates';
        $cat_count= $cat ? intval($cat->count) : 0;
        $cat_slug = $cat ? $cat->slug : '';

        $emojis = [
            'all-india-govt-job'=>'🏛️','banking-jobs'=>'🏦','railway-jobs'=>'🚂',
            'defence-jobs'=>'⚔️','private-jobs'=>'🏢','graduation-jobs'=>'🎓',
            '10th-jobs'=>'📚','12th-jobs'=>'📖','admit-card'=>'🪪',
            'result'=>'📊','syllabus'=>'📋','latest-jobs-news'=>'🔔',
            'gulf-jobs'=>'✈️','work-from-home'=>'🏠','fresher-jobs'=>'🌟',
        ];
        $emoji = $emojis[$cat_slug] ?? '💼';
    }

    $sidebar_cats = [
        ['🔔','Latest News',    '/category/latest-jobs-news/'],
        ['🏛️','Govt Jobs',      '/category/all-india-govt-job/'],
        ['🏦','Banking',        '/category/banking-jobs/'],
        ['🚂','Railway',        '/category/railway-jobs/'],
        ['⚔️','Defence',        '/category/defence-jobs/'],
        ['🏢','Private Jobs',   '/category/private-jobs/'],
        ['🎓','Graduate',       '/category/graduation-jobs/'],
        ['📚','10th Pass',      '/category/10th-jobs/'],
        ['📖','12th Pass',      '/category/12th-jobs/'],
        ['🏠','Work From Home', '/category/work-from-home/'],
        ['✈️','Gulf Jobs',      '/category/gulf-jobs/'],
        ['🪪','Admit Card',     '/category/admit-card/'],
        ['📊','Results',        '/category/result/'],
    ];

    ob_start();
    ?>
<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title><?php echo esc_html($cat_name); ?> Jobs 2026 | JobsCheck.in</title>
<meta name="description" content="<?php echo esc_attr($cat_desc); ?> — JobsCheck.in">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
<?php wp_head(); ?>
<?php jc_base_css(); ?>
<style>
/* ── CATEGORY PAGE CSS ── */

/* Hero Banner */
.jc-arch-hero{
    background:linear-gradient(135deg,#1e3a8a 0%,#1d4ed8 50%,#3b82f6 100%);
    padding:44px 24px 36px;position:relative;overflow:hidden;
}
.jc-arch-hero::before{
    content:'';position:absolute;inset:0;
    background:radial-gradient(ellipse at 20% 60%,rgba(255,255,255,.07) 0%,transparent 55%),
               radial-gradient(ellipse at 80% 20%,rgba(255,255,255,.05) 0%,transparent 45%);
}
.jc-arch-hero::after{
    content:'';position:absolute;bottom:0;left:0;right:0;
    height:3px;background:linear-gradient(90deg,#f43f5e,#f59e0b,#10b981,#2563eb);
}
.jc-arch-hero-inner{
    max-width:1280px;margin:0 auto;
    display:flex;align-items:center;justify-content:space-between;
    gap:20px;position:relative;z-index:1;flex-wrap:wrap;
}
.jc-arch-breadcrumb{
    color:rgba(255,255,255,.6);font-size:.78rem;font-weight:600;
    margin-bottom:8px;
}
.jc-arch-breadcrumb a{color:rgba(255,255,255,.6);transition:.2s}
.jc-arch-breadcrumb a:hover{color:#fff}
.jc-arch-hero h1{
    font-size:clamp(1.5rem,4vw,2.2rem);font-weight:900;
    color:#fff;margin:0 0 8px;line-height:1.2;letter-spacing:-.5px;
}
.jc-arch-hero p{color:rgba(255,255,255,.75);font-size:.9rem;margin:0;font-weight:500}
.jc-arch-count{
    background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.2);
    border-radius:18px;padding:18px 28px;text-align:center;backdrop-filter:blur(10px);
    flex-shrink:0;
}
.jc-arch-count-num{font-size:2.2rem;font-weight:900;color:#fff;line-height:1;display:block}
.jc-arch-count-lbl{font-size:.7rem;color:rgba(255,255,255,.7);font-weight:700;text-transform:uppercase;letter-spacing:1px;margin-top:4px;display:block}

/* Filter Bar */
.jc-filter-strip{
    background:#fff;border-bottom:1px solid #e8eeff;
    padding:12px 24px;
    box-shadow:0 2px 12px rgba(37,99,235,.05);
    position:sticky;top:64px;z-index:500;
}
.jc-filter-row{
    max-width:1280px;margin:0 auto;
    display:flex;gap:8px;align-items:center;flex-wrap:wrap;
}
.jc-ftag{
    padding:7px 14px;border-radius:50px;font-size:.78rem;font-weight:700;
    border:1.5px solid #d1deff;background:#f0f4ff;color:var(--p);
    transition:.2s;white-space:nowrap;
}
.jc-ftag:hover,.jc-ftag.on{background:var(--p);color:#fff;border-color:var(--p)}

/* 2-col layout */
.jc-arch-wrap{max-width:1280px;margin:0 auto;padding:28px 24px 60px}
.jc-arch-grid{display:grid;grid-template-columns:1fr 270px;gap:28px;align-items:start}

/* Job Cards */
.jc-cards{display:flex;flex-direction:column;gap:14px}
.jc-card{
    background:#fff;border-radius:16px;border:1.5px solid #e8eeff;
    display:flex;overflow:hidden;
    transition:all .3s cubic-bezier(.4,0,.2,1);
    box-shadow:0 2px 10px rgba(37,99,235,.04);
}
.jc-card:hover{
    border-color:var(--p);transform:translateX(5px);
    box-shadow:0 10px 35px rgba(37,99,235,.12);
}
.jc-card-bar{width:5px;background:linear-gradient(180deg,var(--p),#6366f1);flex-shrink:0}
.jc-card-img{
    width:130px;flex-shrink:0;overflow:hidden;
    background:linear-gradient(135deg,#eff6ff,#dbeafe);
    display:flex;align-items:center;justify-content:center;font-size:2.3rem;
}
.jc-card-img img{width:100%;height:100%;object-fit:cover}
.jc-card-content{flex:1;padding:18px 20px;display:flex;flex-direction:column;justify-content:center;gap:9px;min-width:0}
.jc-card-title{
    font-size:1rem;font-weight:700;color:var(--t);line-height:1.4;
    display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;
}
.jc-card:hover .jc-card-title{color:var(--p)}
.jc-card-tags{display:flex;flex-wrap:wrap;gap:7px}
.jc-card-action{
    padding:18px;display:flex;flex-direction:column;
    align-items:flex-end;justify-content:center;gap:10px;flex-shrink:0;
}
.jc-card-btn{
    background:var(--p);color:#fff;padding:10px 18px;
    border-radius:50px;font-size:.78rem;font-weight:700;
    white-space:nowrap;transition:.2s;box-shadow:0 4px 12px var(--pg);
}
.jc-card:hover .jc-card-btn{background:var(--pd)}
.jc-card-date{font-size:.7rem;color:var(--m);font-weight:500;text-align:right}

/* Tags */
.jc-t{display:inline-flex;align-items:center;gap:4px;padding:3px 10px;border-radius:50px;font-size:.7rem;font-weight:700}
.jc-t-b{background:#eff6ff;color:#2563eb}
.jc-t-g{background:#f0fdf4;color:#059669}
.jc-t-r{background:#fff1f2;color:#e11d48}
.jc-t-y{background:#fffbeb;color:#d97706}
.jc-t-v{background:#f5f3ff;color:#7c3aed}
.jc-t-n{background:linear-gradient(135deg,#f43f5e,#e11d48);color:#fff}

/* Sidebar */
.jc-sidebar{position:sticky;top:128px}
.jc-sidebar-box{
    background:#fff;border-radius:16px;border:1.5px solid #e8eeff;
    padding:22px;box-shadow:0 4px 20px rgba(37,99,235,.06);margin-bottom:16px;
}
.jc-sidebar-title{
    font-size:.78rem;font-weight:800;color:var(--m);
    text-transform:uppercase;letter-spacing:1px;
    margin-bottom:14px;padding-bottom:12px;
    border-bottom:2px solid #e8eeff;
}
.jc-slink{
    display:flex;align-items:center;gap:10px;
    padding:10px 12px;border-radius:10px;
    font-size:.86rem;font-weight:600;color:var(--t);
    transition:.2s;margin-bottom:2px;
}
.jc-slink:hover{background:#eff6ff;color:var(--p);padding-left:16px}
.jc-slink.current{background:var(--p);color:#fff}
.jc-slink-icon{width:22px;text-align:center;font-size:.95rem;flex-shrink:0}

/* Alert box */
.jc-alert{
    background:linear-gradient(135deg,#eff6ff,#e0e7ff);
    border:1.5px solid #bfdbfe;border-radius:14px;padding:18px;text-align:center;
}
.jc-alert h4{color:var(--p);font-weight:800;margin-bottom:8px;font-size:.9rem}
.jc-alert p{color:var(--m);font-size:.8rem;margin-bottom:14px}
.jc-alert-btn{
    background:var(--p);color:#fff;padding:9px 20px;
    border-radius:50px;font-size:.8rem;font-weight:700;
    display:inline-block;transition:.2s;
}
.jc-alert-btn:hover{background:var(--pd)}

/* Pagination */
.jc-pagination{margin-top:28px}
.jc-pagination .page-numbers{
    display:inline-flex!important;align-items:center;justify-content:center;
    width:40px!important;height:40px!important;
    border-radius:10px!important;font-weight:700!important;
    background:#fff!important;border:1.5px solid #e8eeff!important;
    color:var(--t)!important;font-size:.9rem!important;
    transition:.2s!important;box-shadow:0 2px 8px rgba(37,99,235,.05)!important;
    margin:0 3px!important;
}
.jc-pagination .page-numbers.current{background:var(--p)!important;border-color:var(--p)!important;color:#fff!important}
.jc-pagination .page-numbers:hover:not(.current){border-color:var(--p)!important;color:var(--p)!important}
.jc-pagination .page-numbers.dots{border:none!important;background:none!important;box-shadow:none!important}
.jc-pag-wrap{display:flex;justify-content:center;gap:4px;flex-wrap:wrap}

/* Empty */
.jc-no-posts{text-align:center;padding:60px 24px;background:#fff;border-radius:16px;border:1.5px dashed #e8eeff;color:var(--m)}

@media(max-width:900px){
    .jc-arch-grid{grid-template-columns:1fr}
    .jc-sidebar{position:static}
    .jc-arch-count{display:none}
    .jc-card-img{width:80px;font-size:1.6rem}
    .jc-card-action{padding:12px}
}
@media(max-width:560px){
    .jc-card-img{display:none}
    .jc-card-content{padding:14px}
}
</style>
</head>
<body <?php body_class('jc-category-page'); ?>>
<?php if(function_exists('wp_body_open')) wp_body_open(); ?>

<?php echo jc_navbar_html(); ?>

<!-- ── HERO BANNER ───────────────────────── -->
<div class="jc-arch-hero">
    <div class="jc-arch-hero-inner">
        <div>
            <div class="jc-arch-breadcrumb">
                <a href="<?php echo home_url('/'); ?>">Home</a> › <?php echo esc_html($cat_name); ?>
            </div>
            <h1><?php echo $emoji; ?> <?php echo esc_html($cat_name); ?></h1>
            <p><?php echo esc_html($cat_desc); ?></p>
        </div>
        <?php if ($cat_count > 0): ?>
        <div class="jc-arch-count">
            <span class="jc-arch-count-num"><?php echo $cat_count; ?>+</span>
            <span class="jc-arch-count-lbl">Total Posts</span>
        </div>
        <?php endif; ?>
    </div>
</div>

<!-- ── FILTER TAGS ───────────────────────── -->
<div class="jc-filter-strip">
    <div class="jc-filter-row">
        <a href="<?php echo home_url('/category/all-india-govt-job/'); ?>" class="jc-ftag <?php echo $cat_slug==='all-india-govt-job'?'on':''; ?>">🏛️ Govt</a>
        <a href="<?php echo home_url('/category/private-jobs/'); ?>"       class="jc-ftag <?php echo $cat_slug==='private-jobs'?'on':''; ?>">🏢 Private</a>
        <a href="<?php echo home_url('/category/banking-jobs/'); ?>"       class="jc-ftag <?php echo $cat_slug==='banking-jobs'?'on':''; ?>">🏦 Banking</a>
        <a href="<?php echo home_url('/category/railway-jobs/'); ?>"       class="jc-ftag <?php echo $cat_slug==='railway-jobs'?'on':''; ?>">🚂 Railway</a>
        <a href="<?php echo home_url('/category/defence-jobs/'); ?>"       class="jc-ftag <?php echo $cat_slug==='defence-jobs'?'on':''; ?>">⚔️ Defence</a>
        <a href="<?php echo home_url('/category/admit-card/'); ?>"         class="jc-ftag <?php echo $cat_slug==='admit-card'?'on':''; ?>">🪪 Admit Card</a>
        <a href="<?php echo home_url('/category/result/'); ?>"             class="jc-ftag <?php echo $cat_slug==='result'?'on':''; ?>">📊 Results</a>
        <a href="<?php echo home_url('/category/gulf-jobs/'); ?>"          class="jc-ftag <?php echo $cat_slug==='gulf-jobs'?'on':''; ?>">✈️ Gulf</a>
    </div>
</div>

<!-- ── MAIN CONTENT ──────────────────────── -->
<div class="jc-arch-wrap">
    <div class="jc-arch-grid">

        <!-- LEFT: Job Cards -->
        <main>
            <div class="jc-cards">
            <?php if (have_posts()):
                while (have_posts()): the_post();
                    $thumb = get_the_post_thumbnail_url(null,'medium');
                    $cs    = get_the_category();
                    $date  = get_the_date('d M Y');
                    $t     = get_the_title();
                    $lc    = strtolower($t);
                    if(str_contains($lc,'admit'))         [$tl,$tc]=['🪪 Admit Card','jc-t-b'];
                    elseif(str_contains($lc,'result'))    [$tl,$tc]=['📊 Result','jc-t-g'];
                    elseif(str_contains($lc,'railway')||str_contains($lc,'rrb')) [$tl,$tc]=['🚂 Railway','jc-t-v'];
                    elseif(str_contains($lc,'bank')||str_contains($lc,'ibps')||str_contains($lc,'sbi')) [$tl,$tc]=['🏦 Banking','jc-t-b'];
                    elseif(str_contains($lc,'defence')||str_contains($lc,'army')||str_contains($lc,'navy')) [$tl,$tc]=['⚔️ Defence','jc-t-r'];
                    else [$tl,$tc]=['🏛️ Govt','jc-t-y'];
                    $is_new = (time()-get_the_time('U')) < 86400*3;
            ?>
                <a href="<?php the_permalink(); ?>" class="jc-card">
                    <div class="jc-card-bar"></div>
                    <div class="jc-card-img">
                        <?php if($thumb): ?><img src="<?php echo esc_url($thumb); ?>" alt="" loading="lazy"><?php else: ?>💼<?php endif; ?>
                    </div>
                    <div class="jc-card-content">
                        <div class="jc-card-title"><?php echo esc_html($t); ?></div>
                        <div class="jc-card-tags">
                            <span class="jc-t <?php echo $tc; ?>"><?php echo $tl; ?></span>
                            <?php if($is_new): ?><span class="jc-t jc-t-n">🆕 New</span><?php endif; ?>
                            <?php if($cs): ?><span class="jc-t jc-t-y"><?php echo esc_html($cs[0]->name); ?></span><?php endif; ?>
                        </div>
                    </div>
                    <div class="jc-card-action">
                        <span class="jc-card-btn">View →</span>
                        <span class="jc-card-date">📅 <?php echo $date; ?></span>
                    </div>
                </a>
            <?php endwhile;
            else: ?>
                <div class="jc-no-posts">😕 Abhi koi job post nahi hai is category mein.</div>
            <?php endif; ?>
            </div>

            <!-- Pagination -->
            <div class="jc-pagination">
                <div class="jc-pag-wrap">
                    <?php echo paginate_links(['type'=>'plain','prev_text'=>'←','next_text'=>'→']); ?>
                </div>
            </div>
        </main>

        <!-- RIGHT: Sidebar -->
        <aside class="jc-sidebar">
            <div class="jc-sidebar-box">
                <div class="jc-sidebar-title">Categories</div>
                <?php
                $current_url = home_url(add_query_arg([], $GLOBALS['wp']->request));
                foreach ($sidebar_cats as $sc):
                    $url = home_url($sc[2]);
                    $is_curr = rtrim($_SERVER['REQUEST_URI'],'/') === rtrim($sc[2],'/');
                ?>
                <a href="<?php echo esc_url($url); ?>" class="jc-slink <?php echo $is_curr?'current':''; ?>">
                    <span class="jc-slink-icon"><?php echo $sc[0]; ?></span>
                    <?php echo esc_html($sc[1]); ?>
                </a>
                <?php endforeach; ?>
            </div>

            <!-- Alert Box -->
            <div class="jc-alert">
                <h4>🔔 Free Job Alert</h4>
                <p>Naye jobs ki notification seedha email mein pao.</p>
                <a href="<?php echo wp_registration_url(); ?>" class="jc-alert-btn">Subscribe Karo</a>
            </div>
        </aside>

    </div>
</div>

<?php echo jc_footer_html(); ?>

<script>
(function(){
    var ham = document.getElementById('jcHamburger');
    var drawer = document.getElementById('jcMobileDrawer');
    if(ham && drawer){
        ham.addEventListener('click', function(){
            var open = drawer.classList.toggle('open');
            ham.classList.toggle('open', open);
            document.body.style.overflow = open ? 'hidden' : '';
        });
    }
    var st = document.getElementById('jcSearchToggle');
    var sb = document.getElementById('jcSearchBar');
    var sc = document.getElementById('jcSearchClose');
    if(st && sb){ st.addEventListener('click', function(){ sb.classList.toggle('open'); if(sb.classList.contains('open')) sb.querySelector('input').focus(); }); }
    if(sc && sb){ sc.addEventListener('click', function(){ sb.classList.remove('open'); }); }
})();
</script>
<?php wp_footer(); ?>
</body>
</html>
<?php
    echo ob_get_clean();
}

function jc_render_all_categories_page() {
    $categories = get_categories([
        'orderby' => 'name',
        'parent'  => 0,
        'hide_empty' => 0
    ]);

    $emojis = [
        'all-india-govt-job'=>'🏛️','banking-jobs'=>'🏦','railway-jobs'=>'🚂',
        'defence-jobs'=>'⚔️','private-jobs'=>'🏢','graduation-jobs'=>'🎓',
        '10th-jobs'=>'📚','12th-jobs'=>'📖','admit-card'=>'🪪',
        'result'=>'📊','syllabus'=>'📋','latest-jobs-news'=>'🔔',
        'gulf-jobs'=>'✈️','work-from-home'=>'🏠','fresher-jobs'=>'🌟',
        'internship'=>'💼','bpo-customer-support'=>'📞','sales-marketing'=>'📈',
        'it-software'=>'💻','hr-jobs'=>'👥','data-entry-back-office'=>'⌨️',
        'finance-accounting'=>'💰','part-time-jobs'=>'⏰'
    ];

    $colors = [
        ['#dbeafe', '#2563eb'], // Blue
        ['#ede9fe', '#7c3aed'], // Purple
        ['#fef3c7', '#d97706'], // Amber
        ['#ffe4e6', '#e11d48'], // Rose
        ['#d1fae5', '#059669'], // Emerald
        ['#fed7aa', '#ea580c'], // Orange
        ['#bbf7d0', '#16a34a'], // Green
        ['#f3e8ff', '#9333ea'], // Purple/violet
        ['#bae6fd', '#0284c7'], // Sky
        ['#fbcfe8', '#db2777'], // Pink
    ];

    ob_start();
    ?>
<!DOCTYPE html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>All Job Categories | JobsCheck.in</title>
<meta name="description" content="Browse all job categories including Govt Jobs, Private Jobs, Bank Jobs, and more on JobsCheck.in">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&display=swap" rel="stylesheet">
<?php wp_head(); ?>
<?php jc_base_css(); ?>
<style>
.jc-cat-page-hero {
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 50%, #2563eb 100%);
    padding: 60px 24px;
    text-align: center;
    color: #fff;
    position: relative;
    overflow: hidden;
}
.jc-cat-page-hero::before {
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle at 50% 50%, rgba(99, 102, 241, 0.15) 0%, transparent 60%);
}
.jc-cat-page-hero h1 {
    font-size: clamp(2rem, 5vw, 3rem);
    font-weight: 900;
    margin-bottom: 12px;
    letter-spacing: -1px;
}
.jc-cat-page-hero p {
    color: rgba(255, 255, 255, 0.7);
    font-size: 1.1rem;
    max-width: 600px;
    margin: 0 auto;
}
.jc-cat-list-section {
    max-width: 1280px;
    margin: 0 auto;
    padding: 48px 24px 80px;
}
.jc-cat-list-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
}
.jc-cat-list-card {
    background: #fff;
    border: 1.5px solid #e8eeff;
    border-radius: 20px;
    padding: 24px 20px;
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    gap: 14px;
    transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
    box-shadow: 0 4px 12px rgba(37, 99, 235, 0.03);
}
.jc-cat-list-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 20px 40px rgba(37, 99, 235, 0.12);
    border-color: var(--p);
}
.jc-cat-list-icon {
    width: 64px;
    height: 64px;
    border-radius: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 2rem;
    transition: transform 0.3s;
}
.jc-cat-list-card:hover .jc-cat-list-icon {
    transform: scale(1.1);
}
.jc-cat-list-details {
    display: flex;
    flex-direction: column;
    gap: 4px;
}
.jc-cat-list-title {
    font-size: 1.05rem;
    font-weight: 800;
    color: var(--t);
}
.jc-cat-list-card:hover .jc-cat-list-title {
    color: var(--p);
}
.jc-cat-list-count {
    font-size: 0.78rem;
    font-weight: 700;
    color: var(--m);
    background: #f1f5f9;
    padding: 4px 10px;
    border-radius: 50px;
}
@media (max-width: 1024px) {
    .jc-cat-list-grid { grid-template-columns: repeat(3, 1fr); }
}
@media (max-width: 768px) {
    .jc-cat-list-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 480px) {
    .jc-cat-list-grid { grid-template-columns: 1fr; }
}
</style>
</head>
<body <?php body_class('jc-all-categories-page'); ?>>
<?php if(function_exists('wp_body_open')) wp_body_open(); ?>

<?php echo jc_navbar_html(); ?>

<div class="jc-cat-page-hero">
    <h1>All Job Categories</h1>
    <p>Browse jobs by department, education level, or job type.</p>
</div>

<div class="jc-cat-list-section">
    <div class="jc-cat-list-grid">
        <?php 
        $color_index = 0;
        foreach ($categories as $cat): 
            $slug = $cat->slug;
            $name = $cat->name;
            $count = $cat->count;
            $emoji = $emojis[$slug] ?? '💼';
            $color = $colors[$color_index % count($colors)];
            $color_index++;
        ?>
        <a href="<?php echo esc_url(get_category_link($cat->term_id)); ?>" class="jc-cat-list-card">
            <div class="jc-cat-list-icon" style="background:<?php echo $color[0]; ?>"><?php echo $emoji; ?></div>
            <div class="jc-cat-list-details">
                <span class="jc-cat-list-title"><?php echo esc_html($name); ?></span>
            </div>
            <span class="jc-cat-list-count"><?php echo $count; ?> Jobs</span>
        </a>
        <?php endforeach; ?>
    </div>
</div>

<?php echo jc_footer_html(); ?>

<?php wp_footer(); ?>
</body>
</html>
    <?php
    echo ob_get_clean();
}
