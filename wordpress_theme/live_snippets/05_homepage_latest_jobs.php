<?php
function jc_paginated_latest_jobs() {
    ob_start();

    // Fix Pagination (works with SmartMag)
    if (get_query_var('paged')) {
        $paged = get_query_var('paged');
    } elseif (get_query_var('page')) {
        $paged = get_query_var('page');
    } else {
        $paged = 1;
    }

    $args = array(
        'post_type'      => 'post',
        'posts_per_page' => 5,
        'paged'          => $paged,
        'orderby'        => 'date',
        'order'          => 'DESC'
    );

    $jobs = new WP_Query($args);
    ?>

<section class="latest-jobs-list">
    <h2 class="section-title">Latest Jobs</h2>

    <div class="job-list-container">

    <?php if ($jobs->have_posts()) : ?>
        <?php while ($jobs->have_posts()) : $jobs->the_post(); ?>

        <div class="job-row">
            
            <!-- LEFT ICON -->
            <div class="job-icon">
                <img src="https://cdn-icons-png.flaticon.com/512/3135/3135731.png" alt="job">
            </div>

            <!-- MIDDLE CONTENT -->
            <div class="job-info">
                <a href="<?php the_permalink(); ?>" class="job-title"><?php the_title(); ?></a>

                <div class="job-meta">
                    <span class="meta-item">🏢 Company Name</span>
                    <span class="meta-item">📍 Location</span>
                    <span class="meta-item">📅 <?php echo get_the_date(); ?></span>
                </div>
            </div>

            <!-- RIGHT SIDE -->
            <div class="job-right">
                <a href="<?php the_permalink(); ?>" class="apply-btn">Apply Now</a>
            </div>

        </div>

        <?php endwhile; ?>
    <?php endif; ?>

    </div>

    <!-- PREV/NEXT ONLY PAGINATION -->
    <div class="job-pagination">
        <?php 
            echo paginate_links(array(
                'total'   => $jobs->max_num_pages,
                'current' => $paged,
                'prev_text' => '« Previous',
                'next_text' => 'Next »',
                'type' => 'plain',
                'end_size' => 0,
                'mid_size' => 0
            ));
        ?>
    </div>
</section>

<style>

.latest-jobs-list {
    background: #f5f7fc;
    padding: 40px;
    border-radius: 16px;
}

.section-title {
    text-align: center;
    font-size: 28px;
    font-weight: 700;
    margin-bottom: 25px;
}

/* FULL WIDTH JOB ROW */
.job-row {
    background: #fff;
    border-radius: 14px;
    padding: 18px 22px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    border: 1px solid #e2e7f1;
    box-shadow: 0px 4px 15px rgba(0,0,0,0.07);
    transition: 0.3s;
}

.job-row:hover {
    transform: translateY(-4px);
    box-shadow: 0px 6px 25px rgba(0,0,0,0.10);
    border-color: #3b82f6;
}

.job-icon img {
    width: 55px;
    height: 55px;
    border-radius: 12px;
    background: #eef3ff;
    padding: 10px;
    margin-right: 18px;
}

.job-info {
    flex: 1;
}

.job-title {
    font-size: 20px;
    font-weight: 700;
    color: #222;
    text-decoration: none;
}

.job-title:hover {
    color: #3b82f6;
}

.job-meta {
    margin-top: 6px;
    display: flex;
    gap: 18px;
    color: #666;
    font-size: 14px;
}

.apply-btn {
    background: #3b82f6;
    color: #fff;
    padding: 10px 18px;
    border-radius: 8px;
    text-decoration: none;
    font-weight: 600;
}

.apply-btn:hover {
    background: #2563eb;
}

/* PREV/NEXT ONLY */
.job-pagination {
    text-align: center;
    margin-top: 25px;
}

.job-pagination a {
    background: #3b82f6;
    padding: 8px 14px;
    border-radius: 6px;
    color: #fff;
    margin: 3px;
    text-decoration: none;
}

.job-pagination span {
    background: #d4d4d4;
    padding: 8px 14px;
    border-radius: 6px;
    margin: 3px;
}

</style>

<?php
wp_reset_postdata();
return ob_get_clean();
}
add_shortcode('latest_jobs_paginated', 'jc_paginated_latest_jobs');
