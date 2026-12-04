# JobsCheck Automation Bot — Operating Guide (Facebook, Instagram & Website)

This guide provides simple, step-by-step instructions to configure, run, and maintain the JobsCheck bot system (both locally and on the GitHub Cloud).

---

## 1. How to Setup Meta API Credentials (Facebook & Instagram)

Meta Graph API does NOT use Facebook usernames/passwords for automated posting. Instead, it uses secure **Page IDs** and **Access Tokens**.

### A. How to Get Page IDs
1. **Facebook Page ID:**
   * Go to your Facebook Page.
   * Click **About** -> **Page Transparency** (or go to Page Settings -> Page Setup).
   * Copy the numeric **Page ID (e.g. `10482938472910`)**.
2. **Instagram Business Account ID:**
   * Ensure your Instagram account is a **Business Account** and linked to your Facebook Page.
   * Go to [Meta Business Suite](https://business.facebook.com/) -> Settings.
   * If not directly visible under your profile info, retrieve it via the **Meta Business Manager settings** or query it via the **Graph API Explorer** (e.g., GET `/me/accounts?fields=instagram_business_account`).

### B. How to Get a Long-lived Access Token (Subject to Meta Policies)
To let the bot post on your behalf, you need a Meta Developer Token:
1. Go to [Meta Developers Portal](https://developers.facebook.com/) and register.
2. Click **Create App** (Choose **Other** -> **Business** or **Consumer**).
3. Under App Dashboard, add **Facebook Login for Business** and **Instagram Graph API** products.
4. Go to **Tools** -> **Graph API Explorer**:
   * Select your App.
   * Under User/Page, select the Facebook Page you want to post to.
   * Add permissions: `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `business_management`.
   * Click **Generate Token**.
5. **Convert to Long-Lived Token:**
   * Copy the generated temporary token.
   * Go to the [Access Token Tool](https://developers.facebook.com/tools/accesstoken/) or use the Meta Access Token Debugger to extend the token's lifetime (usually up to 60 days, subject to Meta refresh/review policies).
   * Save this token. It will be used for both Facebook and Instagram.

---

## 2. How to Configure & Run the Bot

### A. Local Running (On Laptop)

1. **Open the Project Folder:**
   * Go to: `E:\Afroz\Jobscheck\Automation\Jobs posting Antigravity` in your editor or command prompt.
2. **Start the Master Dashboard:**
   * Double-click the file **`START_DASHBOARD.bat`** (or run `python dashboard/app.py` in your terminal).
   * Open your web browser and go to: **`http://localhost:8080`**
3. **Configure Social Media Settings:**
   * Click the **`Social`** tab in the dashboard navigation menu.
   * Turn the toggles **ON** for Facebook and Instagram.
   * Paste the Page IDs and Access Tokens you obtained in Section 1.
   * Click **`Save Settings`**.
4. **Choose Background Music:**
   * Place your background track in: `bot/src/resources/background_music.mp3`.
   * The bot supports automatically merging this audio into all generated video reels (if the file is present).
5. **Post Jobs:**
   * From the Dashboard, select the scraper bot (Govt, Gulf, or Career) and click **Run Bot**.
   * The bot will process job entries, post to your website, generate the MP4 video with music, post to Facebook and Instagram, and clean up the temporary files from WordPress.

### B. Automatic Running (On GitHub Actions Cloud)

The bot runs completely automatically on GitHub's servers, even if your laptop is shut down.
* **Auto-Post Schedule:**
  * Runs automatically twice a day (approx. **3:00 AM IST** and **1:00 PM IST**).
* **Manual Trigger:**
  * Go to your GitHub repository webpage.
  * Click the **Actions** tab -> Select **🤖 JobsCheck Auto-Poster** on the left.
  * Click **Run workflow** (select the mode/category and click the run button).
* **GIF & Video Backup:**
  * After the cloud run finishes, go to the Actions run page.
  * Scroll down to **Artifacts** to download a ZIP archive containing all generated Reels/GIFs. (Artifacts are configured to automatically expire after **7 days** in the workflow settings).

---

## 3. Important Tips & Troubleshooting

* **0% WordPress Bloat:** Videos uploaded to WordPress during the Instagram post pipeline are automatically cleaned up immediately after the Instagram publish command completes (or fails), preventing any permanent hosting storage usage.
* **Local Reels Folder:** A permanent copy of all generated videos remains on your laptop at `E:\Afroz\Jobscheck\Automation\Jobs posting Antigravity\bot\shorts\` so you can manually post them to YouTube Shorts/Reels anytime.
* **Rate Limits:** The bot has a built-in safety sleep delay of 30 seconds between posts to prevent API quota/spam blocks.

