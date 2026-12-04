
/**
 * JOBSCHECK GLOBAL MODERNIZATION V3 (FIXED DASHBOARD SIDEBAR)
 * Optimized for Hello Elementor Archive Pages
 */
add_action('wp_footer', function() {
    // Only Show on Category/Archive Pages
    if ( !is_archive() && !is_category() ) return;
    ?>
    <style>
        /* ── GLOBAL DESIGN ── */
        body, #page { background-color: #070b14 !important; color: #f1f5f9 !important; font-family: 'Outfit', sans-serif !important; }

        /* ── FIXED DASHBOARD SIDEBAR ── */
        .glass-nav-sidebar {
            position: fixed !important;
            top: 120px !important;
            right: 30px !important;
            width: 300px !important;
            background: rgba(15, 23, 42, 0.8) !important;
            border: 1px solid rgba(255, 255, 255, 0.08) !important;
            border-radius: 25px !important;
            padding: 22px !important;
            backdrop-filter: blur(25px) !important;
            box-shadow: 0 20px 60px rgba(0,0,0,0.5) !important;
            z-index: 9999 !important;
            max-height: 80vh !important;
            overflow-y: auto !important;
        }

        .nav-hub-header {
            color: #3b82f6 !important; font-weight: 800 !important; font-size: 1rem !important;
            margin-bottom: 15px !important; text-transform: uppercase !important;
            border-bottom: 1px solid rgba(255,255,255,0.05) !important; padding-bottom: 10px !important;
            display: flex; align-items: center; gap: 8px;
        }

        .nav-hub-grid { display: flex !important; flex-direction: column !important; gap: 6px !important; }
        
        .nav-item {
            color: #94a3b8 !important; text-decoration: none !important; background: rgba(255,255,255,0.03) !important;
            padding: 10px 15px !important; border-radius: 12px !important; font-size: 0.9rem !important;
            font-weight: 600 !important; display: flex !important; align-items: center !important; gap: 10px !important; transition: 0.3s !important;
        }
        
        .nav-item:hover { background: rgba(59, 130, 246, 0.15) !important; color: #fff !important; transform: translateX(5px) !important; }
        .nav-item.elite { background: linear-gradient(90deg, #f43f5e, #fb7185) !important; color: #fff !important; font-weight: 800 !important; }

        /* ── ADJUST MAIN CONTENT TO MAKE SPACE ── */
        @media (min-width: 1300px) {
            body.archive #page, body.category #page {
                padding-right: 360px !important; /* Space for fixed sidebar */
            }
        }

        /* Hide on Mobile */
        @media (max-width: 1299px) { .glass-nav-sidebar { display: none !important; } }
        
        /* General Cleanup */
        #site-header, .site-branding, .site-description { display: none !important; }
        article.post { background: rgba(255,255,255,0.03) !important; border-radius:20px !important; padding:25px !important; border:1px solid rgba(255,255,255,0.05) !important; }
    </style>

    <div id="category-nav-hub" class="glass-nav-sidebar">
        <div class="nav-hub-header"><i class="fa fa-compass"></i> QUICK NAV HUB</div>
        <div class="nav-hub-grid">
            <a href="https://jobscheck.in/category/latest-jobs-news/" class="nav-item elite">🔥 LATEST JOBS NEWS</a>
            <a href="https://jobscheck.in/category/10th-jobs/" class="nav-item">10th Jobs</a>
            <a href="https://jobscheck.in/category/12th-jobs/" class="nav-item">12th Jobs</a>
            <a href="https://jobscheck.in/category/all-india-govt-job/" class="nav-item">Govt Jobs</a>
            <a href="https://jobscheck.in/category/banking-jobs/" class="nav-item">Banking Jobs</a>
            <a href="https://jobscheck.in/category/railway-jobs/" class="nav-item">Railway Jobs</a>
            <a href="https://jobscheck.in/category/admit-card/" class="nav-item">Admit Cards</a>
            <a href="https://jobscheck.in/category/result/" class="nav-item">Results</a>
            <a href="https://jobscheck.in/category/syllabus/" class="nav-item">Syllabus</a>
            <a href="https://jobscheck.in/category/previous-papers/" class="nav-item">Old Papers</a>
        </div>
    </div>
    <?php
});
