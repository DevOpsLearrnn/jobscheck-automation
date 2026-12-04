# JobsCheck Auto Bot 🚀

This is a **Fully Automated Job Posting System** built for JobsCheck.in. It monitors incoming emails for new job notifications, or falls back to scraping prominent competitor websites (like SarkariResult). It uses Google Gemini AI to intelligently extract structured data, insert it seamlessly into an Elementor/WP safe HTML template, and publish it as a drafted post straight to your WordPress website.

---

## 🏗️ System Architecture

The project consists of 4 main specialized modules:

1. **`email_reader.py`**: Connects via IMAP to Gmail. Safely searches for unread emails tagged with the `google-alert` label, extracts the primary job links, and exits to save processing power.
2. **`scraper.py`**: Extracts the content of the target URL. Crucially, it fetches hidden URLs out of elements (like Apply & Notification links). It also contains a robust Competitor Fallback that grabs the top latest jobs if no emails arrive.
3. **`ai_processor.py`**: Interacts with the `gemini-2.5-flash` model. Prompts it to generate strict **JSON** formatted data directly from raw scraped texts. Also handles:
   - SEO optimization (Job Summaries & Preparation articles).
   - Injecting JSON data into your customized `template.html`.
   - Fixing WordPress `wpautop` issues by minifying `<style>` tags to prevent UI breakage.
   - Universally disabling 'Not Mentioned' links to prevent 404 dead click SEO drops.
4. **`wp_publisher.py`**: Authenticates to WordPress via REST API. Validates against duplicate posts. Auto-fetches/generates SEO Tracking Tags and WordPress category IDs to ensure correct mapping of your taxonomy.
5. **`main.py`**: The central brain that orchestrates from Step 1 to 4. Also keeps an explicit tracking mechanism (`visited_urls.txt`) so it never processes duplicate tasks twice and skips efficiently through loops.

---

## ✨ Key Features Developed

*   **Zero-Cost Fallback:** A `manual_post.py` script provided earlier allows you to bypass the AI generation pipeline and inject hard-mapped JSON directly to WordPress.
*   **Infinite Self-Correction Loop:** Integrated a tracking history queue. If the AI grabs a URL duplicate natively inside WordPress, the bot automatically caches the URL and moves to the next one instantly without exiting.
*   **Auto Tag & Categorization System:** Gemini maps recruitment fields accurately into specific WP categories (`10th Jobs`, `Defence Jobs` etc.), and the system verifies and assigns these standard WordPress category/Tag IDs natively using the WP REST API.
*   **Gutenberg HTML Wrapper Lock:** Surrounds the payload with `<!-- wp:html -->` directives to force WordPress into rendering the payload verbatim.

---

## ⚙️ Dependencies & Setup

1. Setup your Virtual Environment and open terminal.
2. Ensure you have installed packages using `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the root directory based on `.env.example`:
   ```env
   EMAIL_USER=your_gmail_address
   EMAIL_PASS=your_gmail_app_password
   GEMINI_API_KEY=your_gemini_api_key
   WP_URL=https://jobscheck.in
   WP_USER=your_wp_username
   WP_APP_PASSWORD=your_wp_app_password
   ```
   *(Note: Ensure 2-factor auth is setup on Google and WP accounts and the passwords used are specialized App-Passwords, not your direct account password).*

---

## 🚀 How to Run the Bot

Now you have **4 specialized scripts** to handle different tasks independently:

**1. Gmail Job Bot (Recommended):**
Checks your Gmail for new alerts from the last 48 hours and publishes them.
```bash
python run_email.py
```

**2. Competitor Crawler:**
Checks SarkariResult for the latest jobs and publishes any that aren't duplicates.
```bash
python run_competitor.py
```

**3. eMigrate Copy-Paste Job Poster (Direct Walk-ins):**
Parses raw copy-pasted text from eMigrate job cards (pasted into `emigrate_jobs.txt` or via Dashboard) and publishes them to WordPress.
```bash
python run_emigrate.py
```

**4. Manual Posting (Zero-AI Cost):**
Fill in the details in `manual_data.json` and run this to post without using Gemini AI.
```bash
python manual_post.py
```

---

## 🛠️ Troubleshooting Guide

1. **"Command not found":**
   If you are on Windows PowerShell, ensure you are typing `python run_email.py`. If you type just `run_email.py`, PowerShell won't find it unless you use `.\run_email.py`.
2. **"Could not parse command" Error:**
   Already mitigated inside `email_reader.py`.
3. **Quota Exceeded Error on Gemini API:**
   We have switched to **Gemini 1.5 Flash** which allows up to **1500 requests per day**. You are unlikely to hit this limit now.
4. **Elementor Styles Looking "White" / Breakage:**
   Fixed via internal CSS minification.
5. **Post Saved as Draft!**
   To make posts go LIVE immediately, edit the `run_email.py` or `run_competitor.py` file and change `status="draft"` to `status="publish"` in the function call.
