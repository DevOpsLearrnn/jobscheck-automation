<?php
/**
 * JobsCheck — Balanced Homepage Font Scaling
 * Applies ONLY on the homepage (is_front_page) to compensate for
 * SmartMag's 14px root font-size without making headings oversized.
 */
add_action('wp_footer', function() {
    if (!is_front_page()) {
        return;
    }
    ?>
<style id="jc-home-font-balance">
.elementor-4484 .hero p {
    font-size: 18px !important;
    line-height: 1.6 !important;
}
.elementor-4484 .hero > p:first-child {
    font-size: 13px !important;
    padding: 6px 16px !important;
}
.elementor-4484 .search-input {
    font-size: 16.5px !important;
}
.elementor-4484 .p-head {
    font-size: 23px !important;
}
.elementor-4484 .p-list li {
    padding: 15px 18px !important;
    margin-bottom: 12px !important;
}
.elementor-4484 .p-list a {
    font-size: 15.5px !important;
    line-height: 1.48 !important;
}
.elementor-4484 .view-all-link {
    font-size: 14px !important;
    padding: 12px 30px !important;
}
.elementor-4484 .job-title {
    font-size: 19px !important;
    line-height: 1.4 !important;
}
.elementor-4484 .job-meta {
    font-size: 14.5px !important;
}
.elementor-4484 .apply-btn {
    font-size: 14.5px !important;
    padding: 12px 26px !important;
}
.elementor-4484 footer .f-brand p,
.elementor-4484 footer .f-links a {
    font-size: 15.5px !important;
}
.elementor-4484 footer .f-bottom {
    font-size: 14.5px !important;
}
@media (max-width: 768px) {
    .elementor-4484 .p-list a {
        font-size: 15px !important;
    }
    .elementor-4484 .job-title {
        font-size: 17px !important;
    }
}
</style>
    <?php
}, 999);