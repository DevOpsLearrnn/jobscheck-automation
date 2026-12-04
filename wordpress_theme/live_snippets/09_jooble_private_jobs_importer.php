<?php
/* =====================================================
   JOOBLE SAFE FINAL IMPORTER (NO CRITICAL ERROR)
===================================================== */

define('JOOBLE_API_KEY', getenv('JOOBLE_API_KEY') ?: 'YOUR_JOOBLE_API_KEY');
define('JOOBLE_LIMIT', 5);

function jobscheck_safe_category_id($slug) {
    $term = get_category_by_slug($slug);
    return $term ? (int) $term->term_id : 0;
}

function jobscheck_jooble_safe_import() {

    $endpoint = 'https://jooble.org/api/' . JOOBLE_API_KEY;

    $payload = [
        'keywords' => 'fresher OR helper OR assistant OR work from home',
        'location' => 'India'
    ];

    $response = wp_remote_post($endpoint, [
        'headers' => ['Content-Type' => 'application/json'],
        'body'    => json_encode($payload),
        'timeout' => 20
    ]);

    if (is_wp_error($response)) return;

    $data = json_decode(wp_remote_retrieve_body($response), true);
    if (empty($data['jobs']) || !is_array($data['jobs'])) return;

    $inserted = 0;

    foreach ($data['jobs'] as $job) {

        if ($inserted >= JOOBLE_LIMIT) break;
        if (empty($job['title']) || empty($job['link'])) continue;

        // Duplicate check (SAFE)
        $existing = get_page_by_title($job['title'], OBJECT, 'post');
        if ($existing) continue;

        $desc  = !empty($job['snippet']) ? wp_strip_all_tags(html_entity_decode($job['snippet'])) : '';
        $apply = esc_url_raw($job['link']);
        $text  = strtolower($job['title'] . ' ' . $desc);

        /* Category IDs (SAFE) */
        $cats = array_filter([
            jobscheck_safe_category_id('private-jobs'),
            (strpos($text, 'work from home') !== false || strpos($text, 'remote') !== false) ? jobscheck_safe_category_id('work-from-home') : 0,
            (strpos($text, '10th') !== false) ? jobscheck_safe_category_id('10th-jobs') : 0,
            (strpos($text, '12th') !== false) ? jobscheck_safe_category_id('12th-jobs') : 0,
            (strpos($text, 'fresher') !== false) ? jobscheck_safe_category_id('fresher-jobs') : 0,
        ]);

        if (empty($cats)) continue;

        $post_id = wp_insert_post([
            'post_title'     => sanitize_text_field($job['title']),
            'post_content'   => "
<h2>Job Overview</h2>
<p>{$desc}</p>

<h2>How to Apply</h2>
<p><a href='{$apply}' target='_blank' rel='nofollow'>Apply on Official Website</a></p>

<p><strong>Disclaimer:</strong> JobsCheck.in is not a recruiter.</p>
",
            'post_status'    => 'publish',
            'post_type'      => 'post',
            'post_category'  => $cats,
            'comment_status' => 'closed'
        ]);

        if (!is_wp_error($post_id)) {
            $inserted++;
        }
    }

    return $inserted;
}

/* MANUAL RUN (SAFE) */
add_action('wp_loaded', function () {
    if (isset($_GET['jooble_import']) && $_GET['jooble_import'] === 'run') {
        $count = jobscheck_jooble_safe_import();
        wp_die("✅ Jooble Import Finished. Posts added: " . intval($count));
    }
});
