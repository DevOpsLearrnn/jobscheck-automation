<?php
// JobsCheck — Auto Email Alert on New Job Post
// Add this via: Plugins → Code Snippets → Add New

add_action("publish_post", "jobscheck_send_job_alert", 10, 2);

function jobscheck_send_job_alert($post_id, $post) {
    // Only run once (not on update)
    if (get_post_meta($post_id, "_alert_sent", true)) return;
    
    // Only for actual job posts (not drafts/updates)
    if ($post->post_status !== "publish") return;
    
    $title    = get_the_title($post_id);
    $link     = get_permalink($post_id);
    $cats     = get_the_terms($post_id, "category");
    $cat_name = $cats ? $cats[0]->name : "Latest Jobs";
    
    // Get all subscribers from Hostinger Reach or user emails
    $subscribers = get_users(["role" => "subscriber", "fields" => ["user_email", "display_name"]]);
    
    $subject = "🔔 New Job Alert: " . $title;
    $message = "<html><body>";
    $message .= "<div style="font-family:Arial;max-width:600px;margin:0 auto;">";
    $message .= "<div style="background:#1a56db;padding:20px;text-align:center;">";
    $message .= "<h1 style="color:white;margin:0;">JobsCheck</h1></div>";
    $message .= "<div style="padding:30px;">";
    $message .= "<h2 style="color:#1a56db;">New Job Posted!</h2>";
    $message .= "<h3>" . esc_html($title) . "</h3>";
    $message .= "<p><strong>Category:</strong> " . esc_html($cat_name) . "</p>";
    $message .= "<p><a href="" . $link . "" style="background:#1a56db;color:white;padding:12px 24px;text-decoration:none;border-radius:5px;display:inline-block;">View Job Details</a></p>";
    $message .= "<hr><p style="color:#888;font-size:12px;">You received this because you subscribed to JobsCheck.in job alerts.</p>";
    $message .= "<p style="color:#888;font-size:12px;"><a href="https://jobscheck.in/">Visit JobsCheck.in</a></p>";
    $message .= "</div></div></body></html>";
    
    $headers = ["Content-Type: text/html; charset=UTF-8", "From: JobsCheck <noreply@jobscheck.in>"];
    
    foreach ($subscribers as $user) {
        wp_mail($user->user_email, $subject, $message, $headers);
    }
    
    // Mark as sent so it doesnt repeat
    update_post_meta($post_id, "_alert_sent", true);
}
?>