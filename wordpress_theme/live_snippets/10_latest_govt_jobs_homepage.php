<?php
function jc_latest_jobs_only_unique() {
    ob_start();

    // Allowed category slugs
    $categories = array(
        'all-india-govt-job',
        '10th-jobs',
        '12th-jobs',
        'graduation-jobs',
        'railway-jobs',
        'defence-jobs',
        'banking-jobs'
    );

    // Query latest unique posts
    $query = new WP_Query(array(
        'category_name'  => implode(',', $categories),
        'posts_per_page' => 10,
        'post_status'    => 'publish',
        'orderby'        => 'date',
        'order'          => 'DESC'
    ));
    ?>

    <style>
    .latest-job-list{
        background:#fff;
        box-shadow:0 10px 25px rgba(0,0,0,.08);
        padding:18px 22px;
        border-radius:8px;
    }
    .latest-job-list ul{
        margin:0;
        padding-left:22px;
        list-style-type: disc; /* 🔵 BULLET ON */
    }
    .latest-job-list li{
        margin-bottom:10px;
        font-size:15px;
        line-height:1.5;
    }
    .latest-job-list a{
        color:#0066ff;
        font-weight:500;
        text-decoration:none;
    }
    .latest-job-list a:hover{
        text-decoration:underline;
    }
    </style>

    <div class="latest-job-list">
        <ul>
        <?php
        if ($query->have_posts()) :
            while ($query->have_posts()) : $query->the_post(); ?>
                <li>
                    <a href="<?php the_permalink(); ?>">
                        <?php the_title(); ?>
                    </a>
                </li>
            <?php endwhile;
        else :
            echo '<li>No jobs available</li>';
        endif;
        wp_reset_postdata();
        ?>
        </ul>
    </div>

    <?php
    return ob_get_clean();
}
add_shortcode('latest_jobs_table', 'jc_latest_jobs_only_unique');
