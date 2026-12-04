<?php
/* =====================================================
   AUTOMATIC PRIVATE JOBS CAMPAIGN (ADZUNA)
   10th / 12th / Fresher / Work From Home
===================================================== */

/* ======================
   🔑 API CREDENTIALS
   (YAHAN APNI NEW KEY DAALO)
====================== */
define('ADZUNA_APP_ID', getenv('ADZUNA_APP_ID') ?: 'YOUR_ADZUNA_APP_ID'); // Application ID
define('ADZUNA_APP_KEY', getenv('ADZUNA_API_KEY') ?: 'YOUR_ADZUNA_API_KEY'); // New Key only

/* ======================
   SETTINGS
====================== */
define('ADZUNA_DAILY_LIMIT', 5);

/* ======================
   FETCH & IMPORT FUNCTION
====================== */
function jobscheck_private_jobs_campaign() {

    $api_url = "https://api.adzuna.com/v1/api/jobs/in/search/1?"
        . "app_id=" . ADZUNA_APP_ID
        . "&app_key=" . ADZUNA_APP_KEY
        . "&results_per_page=" . ADZUNA_DAILY_LIMIT
        . "&what=fresher OR work from home OR executive OR assistant";

    $response = wp_remote_get($api_url);
    if (is_wp_error($response)) return;

    $data = json_decode(wp_remote_retrieve_body($response), true);
    if (empty($data['results'])) return;

    foreach ($data['results'] as $job) {

        $title = sanitize_text_field($job['title']);
        $desc  = wp_strip_all_tags($job['description']);
        $apply = esc_url($job['redirect_url']);
        $text  = strtolower($title . ' ' . $desc);

        // ❌ Skip duplicate
        if (post_exists($title)) continue;

        /* ======================
           CATEGORY LOGIC
        ====================== */
        $categories = [];

        // Always Private Jobs
        $categories[] = get_cat_ID('private-jobs');

        if (strpos($text, 'work from home') !== false || strpos($text, 'remote') !== false) {
            $categories[] = get_cat_ID('work-from-home');
        }

        if (strpos($text, '10th') !== false) {
            $categories[] = get_cat_ID('10th-jobs');
        } elseif (strpos($text, '12th') !== false) {
            $categories[] = get_cat_ID('12th-jobs');
        }

        if (strpos($text, 'fresher') !== false || strpos($text, 'entry level') !== false) {
            $categories[] = get_cat_ID('fresher-jobs');
        }

        // ❌ Agar sirf private-jobs hai, skip
        if (count($categories) < 2) continue;

        /* ======================
           POST CONTENT
        ====================== */
        $content = "
<h2>Job Overview</h2>
<p>{$desc}</p>

<h2>How to Apply</h2>
<p>
<a href='{$apply}' target='_blank' rel='nofollow'>
Apply on Official Website
</a>
</p>

<p><strong>Disclaimer:</strong> JobsCheck.in is not a recruiter.
Candidates must apply through the official website only.</p>
        ";

        /* ======================
           INSERT POST
        ====================== */
        wp_insert_post([
            'post_title'     => $title,
            'post_content'   => $content,
            'post_status'    => 'publish',
            'post_type'      => 'post',
            'post_category'  => $categories,
            'comment_status' => 'closed'
        ]);
    }
}

/* ======================
   DAILY AUTO RUN (CRON)
====================== */
if (!wp_next_scheduled('jobscheck_private_jobs_cron')) {
    wp_schedule_event(time(), 'daily', 'jobscheck_private_jobs_cron');
}
add_action('jobscheck_private_jobs_cron', 'jobscheck_private_jobs_campaign');

/* ======================
   MANUAL TEST RUN
====================== */
add_action('init', function () {
    if (isset($_GET['private_campaign']) && $_GET['private_campaign'] === 'run') {
        jobscheck_private_jobs_campaign();
        exit('✅ Private Jobs Campaign Ran Successfully');
    }
});
