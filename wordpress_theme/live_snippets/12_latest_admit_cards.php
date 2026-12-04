<?php
function jc_latest_admit_card_only() {
    ob_start();

    // Admit Card category
    $query = new WP_Query(array(
        'category_name'  => 'admit-card', // ONLY admit card
        'posts_per_page' => 10,
        'post_status'    => 'publish',
        'orderby'        => 'date',
        'order'          => 'DESC',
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
            echo '<li>No Admit Card available</li>';
        endif;
        wp_reset_postdata();
        ?>
        </ul>
    </div>

    <?php
    return ob_get_clean();
}
add_shortcode('latest_admit_card', 'jc_latest_admit_card_only');
