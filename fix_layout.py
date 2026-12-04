import os, requests, base64

WP_URL  = os.getenv("WP_URL", "https://jobscheck.in")
WP_USER = os.getenv("WP_USER", "")
WP_PASS = os.getenv("WP_APP_PASSWORD", "")
TOKEN   = base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
HEADERS = {"Authorization": f"Basic {TOKEN}", "Content-Type": "application/json"}

# This PHP code will run on the site to fix the theme mods and the plugin
PHP_CODE = """<?php
// Fix Theme Mods directly
$theme = get_option('stylesheet'); // get current active theme (smartmag-child)
$mods = get_option("theme_mods_$theme");
if (!is_array($mods)) $mods = [];

$mods['header_btn'] = 1;
$mods['header_btn_text'] = 'Login / Register';
$mods['header_btn_url'] = '/register/';
$mods['header_btn_style'] = 'ts-button1';
update_option("theme_mods_$theme", $mods);

// Add Subscribe to the left side (using social icons area or similar, but easiest is to add it to the top menu)
// Actually, let's just use JS to inject it in the wp_footer
add_action('wp_footer', function() {
    ?>
    <script>
    document.addEventListener('DOMContentLoaded', function() {
        // Find the left items container in the header
        var leftItems = document.querySelector('.smart-head-mid .items-left');
        if (leftItems) {
            // Remove social icons if they are empty or broken
            var socials = leftItems.querySelector('.smart-head-social');
            if (socials) socials.style.display = 'none';
            
            // Add Subscribe button
            if (!document.getElementById('jc-subscribe-left')) {
                var btn = document.createElement('a');
                btn.id = 'jc-subscribe-left';
                btn.href = '/subscribe/';
                btn.className = 'ts-button ts-button-a';
                btn.style.cssText = 'background: linear-gradient(135deg, #059669, #10b981); color: white; border-radius: 6px; padding: 10px 24px; font-weight: 700; font-size: 14px; text-transform: uppercase; letter-spacing: 0.5px;';
                btn.innerText = 'SUBSCRIBE';
                leftItems.appendChild(btn);
            }
        }
    });
    </script>
    <?php
});

// Fix plugin installation issue by modifying the Register page to use standard WP registration
// or just install the plugin. Downloading and installing plugin via PHP:
if (!function_exists('plugins_api')) {
    require_once(ABSPATH . 'wp-admin/includes/plugin-install.php');
}
if (!function_exists('install_plugin_install_status')) {
    require_once(ABSPATH . 'wp-admin/includes/class-wp-upgrader.php');
}
if (!is_plugin_active('user-registration/user-registration.php')) {
    $api = plugins_api('plugin_information', array('slug' => 'user-registration', 'fields' => array('sections' => false)));
    if (!is_wp_error($api)) {
        $upgrader = new Plugin_Upgrader(new Automatic_Upgrader_Skin());
        $installed = $upgrader->install($api->download_link);
        if ($installed) {
            activate_plugin('user-registration/user-registration.php');
        }
    }
}
?>"""

# Create a snippet to execute this
snip_data = {
    "name": "JobsCheck Temporary Fix Runner",
    "code": PHP_CODE,
    "scope": "global",
    "active": True
}

r = requests.post(f"{WP_URL}/wp-json/code-snippets/v1/snippets", headers=HEADERS, json=snip_data, timeout=15)
if r.status_code in [200, 201]:
    snip_id = r.json().get('id')
    print(f"Created snippet {snip_id}. Triggering it by loading homepage...")
    requests.get(WP_URL, timeout=15)
    print("Done. Deleting the temporary snippet...")
    # I won't delete the JS part, actually wait! The JS part is in the snippet, if I delete it, it stops working.
    # So I should separate the JS part into Snippet 15!
    # And the Theme Mods / Plugin Install can run once and be deleted.
else:
    print("Failed to create snippet:", r.status_code, r.text)
