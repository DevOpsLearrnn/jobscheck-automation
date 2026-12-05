# JobsCheck — End-to-End AI Job Portal & Multi-Platform Automation System

[![Live Website](https://img.shields.io/badge/Live%20Site-jobscheck.in-10b981?style=for-the-badge&logo=google-chrome&logoColor=white)](https://jobscheck.in)
[![Python](https://img.shields.io/badge/Python-3.11-3776ab?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini AI](https://img.shields.io/badge/Google-Gemini%20AI-4285F4?style=for-the-badge&logo=google&logoColor=white)](https://ai.google.dev/)
[![WordPress REST API](https://img.shields.io/badge/WordPress-REST%20API-21759B?style=for-the-badge&logo=wordpress&logoColor=white)](https://developer.wordpress.org/rest-api/)
[![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](.github/workflows/auto_post.yml)

**JobsCheck** is a production, full-stack job aggregation, AI content-generation, and omni-channel publishing platform powering **[jobscheck.in](https://jobscheck.in)**.  
It automatically discovers Government, Corporate Career (ATS), Private, and Gulf job openings, extracts structured recruitment data using **Google Gemini AI**, validates link & content quality, publishes SEO-ready articles with JSON-LD schemas to **WordPress**, generates branded banners and vertical **1080×1920 MP4 Reels/Shorts**, and distributes them across **Facebook, Instagram, and YouTube** — running both via a **local Flask Control Dashboard** and **serverless GitHub Actions** schedules.

---

## System Architecture

```mermaid
flowchart TD
    subgraph Ingestion["1. Multi-Source Job Ingestion"]
        A1["Govt Portals<br/>(SarkariResult, FreeJobAlert, RojgarResult, JagranJosh...)"]
        A2["Corporate ATS APIs<br/>(Greenhouse, Lever, Ashby, SmartRecruiters, Jobvite, RemoteOK)"]
        A3["LinkedIn / eMigrate / Gmail IMAP Alerts"]
    end

    subgraph Pipeline["2. AI Processing & Quality Control (Python)"]
        B1["Scraper & PDF Parser<br/>(BeautifulSoup + URL Sanitizer)"]
        B2["Gemini AI Extractor<br/>(Multi-Key Rotation + Model Fallback)"]
        B3["Quality Gate & Deduplicator<br/>(post_validator.py + WP Duplicate Check)"]
        B4["Schema & HTML Builder<br/>(JobPosting + FAQPage JSON-LD)"]
    end

    subgraph Media["3. Automated Media Engine"]
        C1["Company Logo Fetcher & Branded WebP Banner<br/>(Pillow)"]
        C2["Vertical 1080x1920 Video Reel Generator<br/>(MoviePy + Background Music)"]
    end

    subgraph Distribution["4. Omni-Channel Publishing & Operations"]
        D1["WordPress REST API<br/>(jobscheck.in + Custom Theme UI + Bot/GA4 Guard)"]
        D2["Meta Graph API<br/>(Facebook Page + Instagram Reels + Auto Media Cleanup)"]
        D3["YouTube Data API v3<br/>(YouTube Shorts + Multi-Credential Fallback)"]
        D4["Flask Control Dashboard & GitHub Actions<br/>(SSE Live Logs + Scheduled Cron + Budget Guard)"]
    end

    A1 & A2 & A3 --> B1 --> B2 --> B3 --> B4
    B4 --> C1 --> C2
    B4 --> D1
    C1 & C2 --> D2 & D3
    D4 -. orchestrates .-> B1
```

---

## Live Screenshots

### 1. Full Homepage (`jobscheck.in`) — Desktop (Full-Page) & Mobile
| Full-Page Desktop View (Top to Bottom) | Mobile Responsive View |
| :---: | :---: |
| ![JobsCheck Full Desktop Homepage](docs/screenshots/01_homepage_desktop.png) | ![JobsCheck Mobile Homepage](docs/screenshots/02_homepage_mobile.png) |

### 2. Private Category Multi-Color Banners & Banner Engine (`banner_gen.py`)
| Private Jobs Listing (Live Multi-Color Banners) | Category-Aware Multi-Layout Banners (`banner_gen.py`) |
| :---: | :---: |
| ![Private Category Multi-Color Banners](docs/screenshots/05_category_listing.png) | ![Dynamic Job Banners](docs/screenshots/07_dynamic_banners.png) |

### 3. Full AI-Structured Job Pages (Govt & Private Inside Views)
| Govt Recruitment Post — Full View (GPRB 13,152 Vacancies) | Private Tech Post — Full View (Stripe Product Lead) | Corporate Ops Post — Full View (Stripe Process Optimization) |
| :---: | :---: | :---: |
| ![Government Job Post Full](docs/screenshots/03_govt_job_post.png) | ![Private Job Post 1 Full](docs/screenshots/04_private_job_post.png) | ![Private Job Post 2 Full](docs/screenshots/08_private_job_post_2.png) |

### 4. Local Flask Control Dashboard
![Flask Control Dashboard](docs/screenshots/06_control_dashboard.png)

---

## How It Works (End-to-End Pipeline)

1. **Multi-Source Discovery (`bot/run_competitor.py`, `bot/run_career.py`, `bot/run_emigrate.py`, `email_bot/`):**
   * **Government Jobs (`--mode all`):** Scrapes major Indian job boards (`SarkariResult`, `FreeJobAlert`, `RojgarResult`, `JagranJosh`, `IndGovtJobs`, `SarkariExam`, `CareerPower`, `GovtJobsIndia`) and govt updates (Admit Cards, Results, Answer Keys, Syllabus).
   * **Direct Company Career ATS APIs (`--mode career`):** Queries structured job boards via `bot/career_companies.json` across **Greenhouse** (Airbnb, Stripe, Figma, Anthropic, Databricks, GitLab, Reddit, Vercel, etc.), **Lever** (Atlassian, Netflix), **Ashby** (Notion, Docker, Supabase, Perplexity), **SmartRecruiters**, **Jobvite**, **RemoteOK**, **WeWorkRemotely**, and **Jobgether**, filtering for India / Remote roles.
   * **Private, Gulf & Email Sources:** Supports LinkedIn India/Gulf scraping, `eMigrate.gov.in` copy-paste parsing, and Gmail IMAP alert monitoring (`email_bot/run.py`).

2. **AI Extraction & Multi-Key Resilience (`bot/src/ai_processor.py`):**
   * Uses Google Gemini (`gemini-3.5-flash-lite`, `gemini-2.5-flash-lite`, `gemini-3.5-flash`, `gemini-2.5-flash`) with **automatic API-key rotation** and model fallback when rate limits or daily quotas are reached.
   * Extracts 60+ structured fields into strict JSON, builds **`JobPosting`** and **`FAQPage`** JSON-LD schemas for Google Rich Results, and injects them into custom responsive HTML templates (`template.html`, `private_template.html`, `gulf_template.html`).

3. **Deduplication & Quality Control (`bot/src/post_validator.py`, `bot/src/wp_publisher.py`):**
   * **Duplicate Prevention:** Checks Advertisement Number, normalized Apply Online URL, and organization/title word overlap against existing WordPress posts + `visited_urls.txt` cache.
   * **Pre-Publish QC Gate:** Verifies required fields, current recruitment year, blocks competitor domains from leaking into Apply links, and validates HTTP reachability of apply/PDF links before publishing.

4. **Dynamic Category-Aware Banner & Short-Video Generation (`bot/src/banner_gen.py`, `bot/src/video_gen.py`, `bot/src/shorts_gen.py`):**
   * Fetches company logos (`normalize_job_data.py`), picks sector-matched color palettes (*Defence & Police*, *Banking & Finance*, *Railway & Metro*, *Admit Card*, *Result & Key*, *Tech & Engineering*), rotates across **4 distinct graphic layouts** with organization monograms (`GPRB`, `RBI`, `SSC`, etc.), and renders branded WebP banners with **Pillow** plus **1080×1920 vertical MP4 Reels/Shorts** with **MoviePy**.

5. **Omni-Channel Publishing & Zero-Bloat Cleanup (`bot/src/wp_publisher.py`, `bot/src/social_publisher.py`, `bot/src/youtube_uploader.py`):**
   * **WordPress:** Publishes via `/wp-json/wp/v2/posts` with auto-mapped categories, SEO tags, featured media, and custom post meta (`_company_logo_url`, `_job_vacancies`).
   * **Facebook & Instagram Reels:** Generates viral platform-tailored captions with **UTM parameters** (`utm_source=facebook|instagram|youtube`) for GA4 attribution, temporarily hosts MP4s on WordPress for Instagram Graph API ingestion, and **automatically deletes the temporary media file** after 30s to keep hosting storage clean.
   * **YouTube Shorts:** Uploads vertical videos with multi-credential OAuth fallback and automatic token refresh.

6. **WordPress / Hostinger UI & Live PHP Snippets (`wordpress_theme/`, `wordpress_theme/live_snippets/`):**
   * Hosted on **Hostinger (LiteSpeed + PHP 8.3)** with **Elementor Homepage (`homepage_elementor_page.html`)** and **Rank Math SEO**.
   * Exported sanitized live PHP Code Snippets (`wordpress_theme/live_snippets/`) powering `[latest_jobs_paginated]`, `[latest_jobs_only]`, `[latest_private_jobs]`, `[latest_admit_card]`, `[latest_results]`, WP-Cron Adzuna/Jooble importers, global card styling, and homepage typography balancing (`130_homepage_font_balance.php`).

---

## Serverless Automation (GitHub Actions) & Control Dashboard

### GitHub Actions CI/CD (`.github/workflows/auto_post.yml`)
Runs automatically on GitHub-hosted `ubuntu-latest` runners (even when the local machine is off) and supports manual on-demand triggers via `workflow_dispatch`:
* **Automated Priority Pipeline:** Government Jobs → Private Jobs / Company Career APIs, with `actions/cache` persistence for `visited_urls.txt`.
* **Token Health Checks:** Validates Facebook token age (60-day expiry warning) and refreshes YouTube OAuth tokens before running.
* **Minutes Budget Guard:** Checks monthly GitHub Actions minutes quota via `GH_PAT` and safely skips runs if remaining minutes drop below the safety buffer.

### Local Flask Control Dashboard (`dashboard/app.py`)
Launchable in one click via `START_DASHBOARD.bat` at `http://localhost:8080`:
* Dedicated tabs for **Email**, **Web Scraper**, **Gov Job**, **Comp Career**, **Gulf**, **eMigrate**, **Updates**, **Social**, and **AI Post Updater**.
* **Real-Time Terminal Streaming:** Uses Server-Sent Events (`text/event-stream`) to stream live bot stdout/stderr logs directly to the browser.
* **Auto-Post Toggle:** Background scheduler thread to run selected bots on a configurable interval.

---

## Project Structure

```text
jobscheck-automation/
├── .github/workflows/
│   └── auto_post.yml               # GitHub Actions scheduled & manual CI/CD workflow
├── bot/
│   ├── main.py                     # Core pipeline: scrape -> AI -> QC -> publish -> social
│   ├── run_competitor.py           # CLI entrypoint for Govt / Private / Gulf / Updates
│   ├── run_career.py               # Direct ATS API fetcher (Greenhouse, Lever, Ashby, etc.)
│   ├── run_email.py                # Email alert automation runner
│   ├── run_emigrate.py             # eMigrate overseas job parser & publisher
│   ├── career_companies.json       # Configured tech & enterprise career boards
│   ├── health_check.py             # Credential, token & API health diagnostic tool
│   ├── requirements.txt            # Python dependencies
│   └── src/
│       ├── ai_processor.py         # Gemini AI extraction, multi-key rotation & JSON-LD schemas
│       ├── scraper.py              # Multi-portal web scrapers & content extractors
│       ├── post_validator.py       # Pre-publish quality control & link verification
│       ├── wp_publisher.py         # WordPress REST API publisher & duplicate detector
│       ├── banner_gen.py           # Branded WebP featured banner generator (Pillow)
│       ├── video_gen.py            # 1080x1920 vertical MP4 Reels/Shorts builder (MoviePy)
│       ├── shorts_gen.py           # Animated GIF/short generator
│       ├── social_publisher.py     # Facebook, Instagram Reels & YouTube orchestration
│       ├── youtube_uploader.py     # YouTube Data API v3 uploader with OAuth fallback
│       ├── google_indexer.py       # Google Indexing API notifier
│       └── utils/                  # IPv4 socket patch, font helper, job data normalizer
├── dashboard/
│   ├── app.py                      # Flask control panel + SSE log streaming + auto-scheduler
│   ├── templates/index.html        # Dark-mode control dashboard UI
│   └── static/                     # Frontend CSS & JS
├── email_bot/                      # Standalone Gmail IMAP alert processor
├── wordpress_theme/                # WordPress / Hostinger templates, CSS & live PHP snippets
│   ├── README.md                   # WordPress & Hostinger stack overview
│   ├── homepage_elementor_page.html # Live Elementor homepage HTML/CSS/shortcodes
│   └── live_snippets/              # Sanitized production PHP Code Snippets (5,6,9-14,130)
├── docs/screenshots/               # Live website & dashboard showcase screenshots
├── .env.example                    # Environment variable template
├── operating_guide.md              # Detailed setup & Meta/YouTube token guide
└── START_DASHBOARD.bat             # One-click Windows launcher for Flask dashboard
```

---

## Quick Start (Local Development)

1. **Clone & Install Dependencies**
   ```bash
   git clone https://github.com/DevOpsLearrnn/jobscheck-automation.git
   cd jobscheck-automation
   pip install -r bot/requirements.txt
   ```

2. **Configure Environment**
   Copy `.env.example` to `bot/.env` and `bot/social_settings.example.json` to `bot/social_settings.json` and fill in your credentials (`GEMINI_API_KEY`, `WP_URL`, `WP_USERNAME`, `WP_APP_PASSWORD`, etc.). See [operating_guide.md](operating_guide.md) for Meta Graph API & YouTube OAuth setup.

3. **Verify System Health**
   ```bash
   cd bot
   python health_check.py
   ```

4. **Run via Dashboard or CLI**
   ```bash
   # Option A: Launch Web Control Dashboard (http://localhost:8080)
   cd dashboard
   python app.py

   # Option B: Run Automation Pipeline via CLI
   cd bot
   python run_competitor.py --mode all --limit 3
   python run_career.py --limit 3
   ```

---

## Security Note
> Never commit `.env`, API keys, OAuth tokens (`token*.json`, `client_secret*.json`), or service-account credentials to a public repository. Always use environment variables or **GitHub Actions Secrets** (`GEMINI_API_KEY`, `WP_URL`, `WP_USERNAME`, `WP_APP_PASSWORD`, `GH_PAT`, `YOUTUBE_TOKEN_JSON`, `YOUTUBE_CLIENT_SECRET`, `FB_ACCESS_TOKEN`) in production.
