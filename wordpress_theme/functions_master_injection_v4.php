<?php
/**
 * JOBSCHECK GLOBAL ELITE DESIGN INJECTION (functions.php version)
 * Paste this at the absolute bottom of your active theme's functions.php file.
 */
add_action('wp_footer', function() {
    ?>
    <style>
        /* ── ELITE GHOST THEME (Pearl Edition) ── */
        @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap');

        body, #page, .site-main {
            background-color: #eef2ff !important;
            background-image: 
                radial-gradient(at 0% 0%, rgba(37, 99, 235, 0.05) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(37, 99, 235, 0.05) 0px, transparent 50%) !important;
            font-family: 'Outfit', sans-serif !important;
            color: #0f172a !important;
        }

        /* ── CONTENT ALIGNMENT (Prevents Squashing) ── */
        @media (min-width: 1300px) {
            body.archive .ts-container, body.category .ts-container, body.single .ts-container {
                padding-right: 320px !important; /* Makes room for the floating sidebar */
                transition: 0.3s;
            }
        }

        /* ── FLOATING GLASS NAVIGATION ── */
        #category-nav-hub {
            position: fixed !important;
            top: 100px !important;
            right: 30px !important;
            width: 280px !important;
            background: rgba(255, 255, 255, 0.85) !important;
            backdrop-filter: blur(20px) !important;
            border: 1px solid rgba(255, 255, 255, 0.5) !important;
            border-radius: 30px !important;
            padding: 22px !important;
            box-shadow: 0 20px 50px rgba(37, 99, 235, 0.08) !important;
            z-index: 9999 !important;
            max-height: 80vh !important;
            overflow-y: auto !important;
        }

        /* Scrollbar for Sidebar */
        #category-nav-hub::-webkit-scrollbar { width: 4px; }
        #category-nav-hub::-webkit-scrollbar-thumb { background: rgba(37, 99, 235, 0.2); border-radius: 10px; }

        .nav-hub-header {
            color: #2563eb !important;
            font-weight: 800 !important;
            font-size: 0.9rem !important;
            margin-bottom: 20px !important;
            letter-spacing: 1px !important;
            text-transform: uppercase !important;
            display: flex; align-items: center; gap: 10px;
        }

        .nav-hub-grid { display: flex !important; flex-direction: column !important; gap: 8px !important; }

        .nav-item {
            color: #475569 !important;
            text-decoration: none !important;
            background: rgba(255, 255, 255, 0.4) !important;
            padding: 12px 18px !important;
            border-radius: 15px !important;
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            display: flex !important; align-items: center !important; gap: 12px !important;
            transition: 0.3s cubic-bezier(0.4, 0, 0.2, 1) !important;
            border: 1px solid transparent !important;
        }

        .nav-item:hover {
            background: #fff !important;
            color: #2563eb !important;
            transform: translateX(5px) !important;
            border-color: rgba(37, 99, 235, 0.1) !important;
            box-shadow: 0 4px 15px rgba(37, 99, 235, 0.05) !important;
        }

        .nav-item.elite {
            background: linear-gradient(135deg, #2563eb, #1e40af) !important;
            color: #fff !important;
            font-weight: 800 !important;
        }

        /* ── CARD CLEANUP ── */
        article.post, .single-post-container, .wrap, .ts-main-content {
            background: #fff !important;
            border-radius: 25px !important;
            border: none !important;
            box-shadow: 0 10px 40px rgba(0, 0, 0, 0.03) !important;
            padding: 40px !important;
            margin-bottom: 30px !important;
        }

        h1.entry-title { font-weight: 800 !important; color: #0f172a !important; line-height: 1.2 !important; }

        /* Nuke Duplicate Header Elements & Debug Bars */
        #site-header, .site-branding, .site-description, .debug-bar { display: none !important; }

        @media (max-width: 1299px) {
            #category-nav-hub { display: none !important; }
            .ts-container { padding-right: 0 !important; }
        }
    </style>

    <script>
        /* ── AUTO-CLEANER FOR DEBUG MESSAGES ── */
        (function() {
            function clean() {
                const forbidden = ["CHILD CONTENT-SINGLE LOADED", "LATEST JOBS NEWS"];
                document.querySelectorAll('div, span, section').forEach(el => {
                    // Check for strict text match or partial including hyphen
                    if (forbidden.some(text => el.innerText && el.innerText.trim() === text)) {
                        el.style.setProperty('display', 'none', 'important');
                    }
                });
            }
            document.addEventListener('DOMContentLoaded', clean);
            window.addEventListener('load', clean);
            setInterval(clean, 1000);
        })();
    </script>

    <!-- FLOATING HUB -->
    <div id="category-nav-hub">
        <div class="nav-hub-header"><i class="fa fa-compass"></i> Elite Portal</div>
        <div class="nav-hub-grid">
            <a href="https://jobscheck.in/category/latest-jobs-news/" class="nav-item elite">🔥 LATEST NEWS</a>
            <a href="https://jobscheck.in/category/10th-jobs/" class="nav-item">10th Jobs</a>
            <a href="https://jobscheck.in/category/12th-jobs/" class="nav-item">12th Jobs</a>
            <a href="https://jobscheck.in/category/all-india-govt-job/" class="nav-item">Govt Jobs</a>
            <a href="https://jobscheck.in/category/banking-jobs/" class="nav-item">Banking Jobs</a>
            <a href="https://jobscheck.in/category/railway-jobs/" class="nav-item">Railway Jobs</a>
            <a href="https://jobscheck.in/category/defence-jobs/" class="nav-item">Defence Jobs</a>
            <a href="https://jobscheck.in/category/private-jobs/" class="nav-item">Private Jobs</a>
            <a href="https://jobscheck.in/category/graduation-jobs/" class="nav-item">Graduate Jobs</a>
            <a href="https://jobscheck.in/category/admit-card/" class="nav-item">Admit Cards</a>
            <a href="https://jobscheck.in/category/result/" class="nav-item">Results</a>
        </div>
    </div>
    <?php
});
