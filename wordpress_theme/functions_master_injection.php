
/**
 * JOBSCHECK GLOBAL MODERNIZATION (NO-PLUGIN VERSION)
 * Scoped to Archive/Category Pages
 */
add_action('wp_head', function() {
    ?>
    <style>
        /* ── GLOBAL DESIGN ── */
        body, #page, .site {
            background-color: #070b14 !important;
            color: #f1f5f9 !important;
            font-family: 'Outfit', sans-serif !important;
            background-image: radial-gradient(circle at 0% 0%, rgba(59, 130, 246, 0.1) 0%, transparent 50%) !important;
            background-attachment: fixed !important;
        }

        /* ── GRID SYSTEM (Category Only) ── */
        @media (min-width: 1024px) {
            body.archive #page, body.category #page {
                display: grid !important;
                grid-template-columns: 1fr 340px !important;
                grid-template-areas: "content sidebar" !important;
                max-width: 1400px !important;
                margin: 0 auto !important;
                gap: 40px !important;
                padding: 40px 5% !important;
            }
            body.archive .site-main, body.category .site-main { grid-area: content !important; }
            body.home #category-nav-hub { display: none !important; }
        }

        /* ── SIDEBAR STYLE ── */
        .glass-nav-sidebar {
            grid-area: sidebar;
            background: rgba(15, 23, 42, 0.7) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 30px !important;
            padding: 25px !important;
            height: fit-content !important;
            position: sticky !important;
            top: 100px !important;
            backdrop-filter: blur(25px) !important;
            box-shadow: 0 20px 50px rgba(0,0,0,0.4) !important;
        }

        .nav-hub-header {
            color: #3b82f6 !important; font-weight: 800 !important; font-size: 1.1rem !important;
            margin-bottom: 20px !important; text-transform: uppercase !important;
            border-bottom: 1px solid rgba(255,255,255,0.05) !important; padding-bottom: 12px !important;
        }

        .nav-hub-grid { display: flex !important; flex-direction: column !important; gap: 8px !important; }
        .nav-item {
            color: #94a3b8 !important; text-decoration: none !important; background: rgba(255,255,255,0.03) !important;
            padding: 12px 18px !important; border-radius: 15px !important; font-size: 0.95rem !important;
            font-weight: 600 !important; display: flex !important; align-items: center !important; gap: 12px !important; transition: 0.3s !important;
        }
        .nav-item:hover { background: rgba(59, 130, 246, 0.15) !important; color: #fff !important; transform: translateX(8px) !important; }
        .nav-item.elite { background: linear-gradient(90deg, #f43f5e, #fb7185) !important; color: #fff !important; font-weight: 800 !important; }

        /* Nuke WP Header Junk */
        #site-header, .site-branding, .site-description { display: none !important; }
        @media (max-width: 1023px) { .glass-nav-sidebar { display: none !important; } }
    </style>

    <div id="category-nav-hub" class="glass-nav-sidebar">
        <div class="nav-hub-header">QUICK NAV HUB</div>
        <div class="nav-hub-grid">
            <a href="https://jobscheck.in/category/latest-jobs-news/" class="nav-item elite">🔥 LATEST JOBS NEWS</a>
            <a href="https://jobscheck.in/category/10th-jobs/" class="nav-item">10th Jobs</a>
            <a href="https://jobscheck.in/category/12th-jobs/" class="nav-item">12th Jobs</a>
            <a href="https://jobscheck.in/category/all-india-govt-job/" class="nav-item">Govt Jobs</a>
            <a href="https://jobscheck.in/category/banking-jobs/" class="nav-item">Banking Jobs</a>
            <a href="https://jobscheck.in/category/railway-jobs/" class="nav-item">Railway Jobs</a>
            <a href="https://jobscheck.in/category/defence-jobs/" class="nav-item">Defence Jobs</a>
            <a href="https://jobscheck.in/category/private-jobs/" class="nav-item">Private Jobs</a>
            <a href="https://jobscheck.in/category/fresher-jobs/" class="nav-item">Fresher Jobs</a>
            <a href="https://jobscheck.in/category/graduation-jobs/" class="nav-item">Graduate Jobs</a>
            <a href="https://jobscheck.in/category/work-from-home/" class="nav-item">Work From Home</a>
            <a href="https://jobscheck.in/category/admit-card/" class="nav-item">Admit Cards</a>
            <a href="https://jobscheck.in/category/result/" class="nav-item">Results</a>
            <a href="https://jobscheck.in/category/syllabus/" class="nav-item">Syllabus</a>
            <a href="https://jobscheck.in/category/previous-papers/" class="nav-item">Old Papers</a>
            <a href="https://jobscheck.in/category/current-affairs-quiz/" class="nav-item">Quiz/GK</a>
            <a href="https://jobscheck.in/category/blog/" class="nav-item">Blog</a>
        </div>
    </div>
    <?php
});
