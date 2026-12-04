<?php
function jc_latest_results_only() {
    ob_start();

    $query = new WP_Query(array(
        'category_name'       => 'result', // slug check
        'posts_per_page'      => 10,
        'post_status'         => 'publish',
        'orderby'             => 'date',
        'order'               => 'DESC',
        'ignore_sticky_posts' => true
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
        list-style-type: disc;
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
    .no-data{
        color:#888;
        font-size:14px;
        font-style:italic;
    }
    </style>

    <div class="latest-job-list">
        <?php if ($query->have_posts()) : ?>
            <ul>
                <?php while ($query->have_posts()) : $query->the_post(); ?>
                    <li>
                        <a href="<?php the_permalink(); ?>">
                            <?php the_title(); ?>
                        </a>
                    </li>
                <?php endwhile; ?>
            </ul>
        <?php else : ?>
            <div class="no-data">No data available</div>
        <?php endif; ?>
    </div>

    <?php
    wp_reset_postdata();
    return ob_get_clean();
}
add_shortcode('latest_results', 'jc_latest_results_only');
