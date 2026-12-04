# WordPress & Hostinger Layer (`jobscheck.in`)

This folder contains the **WordPress / Hostinger presentation and PHP snippet layer** that runs alongside the Python automation bot (`bot/`).

## Stack Overview
- **Hosting:** Hostinger (LiteSpeed Web Server + LiteSpeed Cache + PHP 8.3)
- **CMS & Theme:** WordPress + SmartMag Theme + Elementor
- **SEO & Analytics:** Rank Math SEO (`JobPosting` & `FAQPage` JSON-LD) + Google Site Kit (`GA4`)
- **Code Management:** WordPress Code Snippets plugin (managed via `/wp-json/code-snippets/v1/snippets`)

## Exported Live Files (Sanitized)
- `homepage_elementor_page.html` — Elementor Homepage (`Global Career Hub 2026`, `ELITE PORTALS`, `PREMIUM JOB FEED`) using custom WordPress shortcodes.
- `live_snippets/` — Sanitized PHP snippets currently active on production:
  - `05_homepage_latest_jobs.php` — `[latest_jobs_paginated]` paginated job feed shortcode
  - `06_adzuna_private_jobs_importer.php` — Automated Adzuna private-jobs WP-Cron importer *(API keys sanitized)*
  - `09_jooble_private_jobs_importer.php` — Automated Jooble private-jobs WP-Cron importer *(API key sanitized)*
  - `10_latest_govt_jobs_homepage.php` — `[latest_jobs_only]` Govt jobs shortcode
  - `11_latest_private_jobs_homepage.php` — `[latest_private_jobs]` Private MNC jobs shortcode
  - `12_latest_admit_cards.php` — `[latest_admit_card]` Admit Cards shortcode
  - `13_latest_results.php` — `[latest_results]` Results & Answer Keys shortcode
  - `14_master_design_injection.php` — Global custom CSS & category grid styling
  - `130_homepage_font_balance.php` — Homepage typography scaling (`is_front_page()` only)
