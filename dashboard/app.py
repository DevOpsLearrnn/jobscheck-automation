import socket

# Force IPv4 socket resolution to avoid GitHub Runner IPv6 routing issues
try:
    _old_getaddrinfo = socket.getaddrinfo
    def _new_getaddrinfo(*args, **kwargs):
        return [r for r in _old_getaddrinfo(*args, **kwargs) if r[0] == socket.AF_INET]
    socket.getaddrinfo = _new_getaddrinfo
except Exception:
    pass

from flask import Flask, render_template, request, jsonify, Response
import subprocess
import os
import sys
import time
import threading

# ── Directory Paths (relative to this file) ──────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
BOT_DIR         = os.path.join(BASE_DIR, "..", "bot")       # job_automation_bot
EMAIL_BOT_DIR   = os.path.join(BASE_DIR, "..", "email_bot") # email bot
UPDATER_DIR     = os.path.join(BASE_DIR)                    # updater src is here

# Set up updater imports
sys.path.insert(0, UPDATER_DIR)
from dotenv import load_dotenv
load_dotenv(os.path.join(BOT_DIR, ".env"))

from src.wp_handler import get_post_data_by_url, update_wp_post
from src.ai_updater import get_updated_data
from src.pdf_handler import process_pdf_links_in_html

# ── Global State ─────────────────────────────────────────────────
RUNNING_PROCESSES = {}
AUTO_POST_ACTIVE  = False   # Auto Post toggle state
auto_post_thread  = None

app = Flask(__name__)

# ─────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

# ── SSE Stream Helper ─────────────────────────────────────────────
def stream_process(bot_id, command, cwd):
    def generate():
        if bot_id in RUNNING_PROCESSES:
            try:
                subprocess.call(['taskkill', '/F', '/T', '/PID', str(RUNNING_PROCESSES[bot_id].pid)])
            except: pass

        env = os.environ.copy()
        env['PYTHONUNBUFFERED'] = "1"
        env['PYTHONIOENCODING'] = "utf-8"

        yield "data: [SERVER] Process stream connected...\n\n"

        process = subprocess.Popen(
            command, cwd=cwd,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, env=env,
            encoding='utf-8', errors='replace'
        )
        RUNNING_PROCESSES[bot_id] = process

        for line in iter(process.stdout.readline, ''):
            clean = line.strip()
            if clean:
                yield f"data: {clean}\n\n"

        process.stdout.close()
        return_code = process.wait()
        if bot_id in RUNNING_PROCESSES:
            del RUNNING_PROCESSES[bot_id]
        yield f"data: [PROCESS_FINISHED] Exit Code: {return_code}\n\n"

    return Response(generate(), mimetype='text/event-stream')

# ── Bot Routes ────────────────────────────────────────────────────
@app.route('/run_email')
def run_email():
    limit = request.args.get('limit', '3')
    return stream_process('email_bot', ['python', '-u', 'run.py', '--limit', limit], EMAIL_BOT_DIR)

@app.route('/run_competitor')
def run_competitor():
    limit = request.args.get('limit', '5')
    return stream_process('competitor_bot', ['python', '-u', 'run_competitor.py', '--mode', 'all', '--limit', limit], BOT_DIR)

@app.route('/run_private')
def run_private():
    source = request.args.get('source', 'all')
    limit  = request.args.get('limit', '5')
    return stream_process('private_bot', ['python', '-u', 'run_competitor.py', '--mode', 'private', '--source', source, '--limit', limit], BOT_DIR)

@app.route('/run_gulf')
def run_gulf():
    source = request.args.get('source', 'all')
    limit  = request.args.get('limit', '5')
    return stream_process('gulf_bot', ['python', '-u', 'run_competitor.py', '--mode', 'gulf', '--source', source, '--limit', limit], BOT_DIR)

@app.route('/save_emigrate_jobs', methods=['POST'])
def save_emigrate_jobs():
    data = request.json or {}
    jobs_text = data.get('jobs_text', '')
    try:
        file_path = os.path.join(BOT_DIR, "emigrate_jobs.txt")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(jobs_text)
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

@app.route('/run_emigrate')
def run_emigrate():
    limit = request.args.get('limit', '0')
    return stream_process('emigrate_bot', ['python', '-u', 'run_emigrate.py', '--limit', limit], BOT_DIR)

@app.route('/run_career')
def run_career():
    source = request.args.get('source', 'all')
    limit  = request.args.get('limit', '5')
    return stream_process('career_bot', ['python', '-u', 'run_career.py', '--source', source, '--limit', limit], BOT_DIR)

@app.route('/run_updates')
def run_updates():
    limit = request.args.get('limit', '5')
    return stream_process('updates_bot', ['python', '-u', 'run_competitor.py', '--mode', 'updates', '--limit', limit], BOT_DIR)

@app.route('/stop_bot/<bot_id>')
def stop_bot(bot_id):
    if bot_id in RUNNING_PROCESSES:
        try:
            subprocess.call(['taskkill', '/F', '/T', '/PID', str(RUNNING_PROCESSES[bot_id].pid)])
            del RUNNING_PROCESSES[bot_id]
            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})
    return jsonify({"success": False, "error": "Bot not running."})

# ── Auto Post Toggle ──────────────────────────────────────────────
def auto_post_loop(interval_minutes, bots, limit):
    """Background thread: runs selected bots every interval_minutes while AUTO_POST_ACTIVE is True."""
    global AUTO_POST_ACTIVE
    print(f"[AUTO] Started — bots={bots} limit={limit} every {interval_minutes} min")
    while AUTO_POST_ACTIVE:
        print(f"[AUTO] Running cycle — bots: {bots}")
        for bot in bots:
            if not AUTO_POST_ACTIVE:
                break
            try:
                if bot == 'email':
                    print(f"[AUTO] Running Email Bot...")
                    subprocess.run(
                        ['python', '-u', 'run.py', '--limit', str(limit)],
                        cwd=EMAIL_BOT_DIR, timeout=300
                    )
                elif bot == 'govt':
                    print(f"[AUTO] Running Govt (Web Scraper) Bot...")
                    subprocess.run(
                        ['python', '-u', 'run_competitor.py', '--mode', 'all', '--limit', str(limit)],
                        cwd=BOT_DIR, timeout=600
                    )
                elif bot == 'gulf':
                    print(f"[AUTO] Running Gulf Bot...")
                    subprocess.run(
                        ['python', '-u', 'run_competitor.py', '--mode', 'gulf', '--source', 'all', '--limit', str(limit)],
                        cwd=BOT_DIR, timeout=600
                    )
                elif bot == 'emigrate':
                    print(f"[AUTO] Running eMigrate Bot...")
                    subprocess.run(
                        ['python', '-u', 'run_emigrate.py', '--limit', '0'],
                        cwd=BOT_DIR, timeout=600
                    )
                elif bot == 'career':
                    print(f"[AUTO] Running Company Career Bot...")
                    subprocess.run(
                        ['python', '-u', 'run_career.py', '--source', 'all', '--limit', str(limit)],
                        cwd=BOT_DIR, timeout=600
                    )
                elif bot == 'updates':
                    print(f"[AUTO] Running Govt Updates Bot (Admit Card/Results/Answer Key/Syllabus)...")
                    subprocess.run(
                        ['python', '-u', 'run_competitor.py', '--mode', 'updates', '--limit', str(limit)],
                        cwd=BOT_DIR, timeout=600
                    )
            except Exception as e:
                print(f"[AUTO] Error running {bot}: {e}")
        # Wait for next cycle (check every 30s if still active)
        for _ in range(interval_minutes * 2):
            if not AUTO_POST_ACTIVE:
                break
            time.sleep(30)
    print("[AUTO] Stopped.")

@app.route('/auto_post/start', methods=['POST'])
def auto_post_start():
    global AUTO_POST_ACTIVE, auto_post_thread
    data     = request.json or {}
    bots     = data.get('bots', ['email', 'govt', 'gulf', 'career'])   # list of selected bot names
    limit    = int(data.get('limit', 3))
    interval = int(data.get('interval', 60))  # minutes

    if not bots:
        return jsonify({"success": False, "message": "Koi bot select nahi kiya!"})

    if AUTO_POST_ACTIVE:
        return jsonify({"success": False, "message": "Auto Post already running!"})

    AUTO_POST_ACTIVE = True
    auto_post_thread = threading.Thread(
        target=auto_post_loop,
        args=(interval, bots, limit),
        daemon=True
    )
    auto_post_thread.start()
    return jsonify({"success": True, "message": f"Auto Post STARTED — bots: {', '.join(bots)}, every {interval} min"})

@app.route('/auto_post/stop', methods=['POST'])
def auto_post_stop():
    global AUTO_POST_ACTIVE
    AUTO_POST_ACTIVE = False
    return jsonify({"success": True, "message": "Auto Post STOPPED"})

@app.route('/auto_post/status')
def auto_post_status():
    return jsonify({"active": AUTO_POST_ACTIVE})

# ── Post Updater ──────────────────────────────────────────────────
from src.category_mapper import get_categories

@app.route('/update_post', methods=['POST'])
def update_post():
    data     = request.json
    post_url = data.get('post_url')
    new_data = data.get('new_data')
    if not post_url or not new_data:
        return jsonify({"success": False, "error": "Missing URL or data"}), 400
    try:
        post_data = get_post_data_by_url(post_url)
        if not post_data:
            return jsonify({"success": False, "error": "Could not find post."})
        time.sleep(5)
        ai_result = get_updated_data(post_data["old_html"], new_data)
        if not ai_result or "html" not in ai_result:
            return jsonify({"success": False, "error": "AI failed."})
        updated_html   = ai_result["html"]
        seo_tags       = ai_result.get("tags", [])
        final_html     = process_pdf_links_in_html(updated_html, post_data["title"])
        category_names = get_categories(new_data, post_data["title"])
        result         = update_wp_post(post_id=post_data["id"], updated_html=final_html, category_names=category_names, tag_names=seo_tags)
        if "link" in result:
            return jsonify({"success": True, "message": "Post updated!", "link": result["link"]})
        return jsonify({"success": False, "error": "WordPress rejected update."})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# ── Social Media Settings ──────────────────────────────────────────
import json

@app.route('/api/social_settings', methods=['GET', 'POST'])
def social_settings_api():
    settings_file = os.path.join(BOT_DIR, "social_settings.json")
    default_settings = {
        "facebook_enabled": False,
        "facebook_page_id": "",
        "facebook_access_token": "",
        "instagram_enabled": False,
        "instagram_business_id": "",
        "instagram_access_token": "",
        "linkedin_enabled": False,
        "linkedin_client_id": "",
        "linkedin_client_secret": "",
        "twitter_enabled": False,
        "twitter_api_key": "",
        "twitter_api_secret": "",
        "youtube_enabled": False,
        "youtube_api_key": ""
    }

    if request.method == 'GET':
        if os.path.exists(settings_file):
            try:
                with open(settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Merge with default settings
                    for k, v in default_settings.items():
                        if k not in data:
                            data[k] = v
                    return jsonify(data)
            except Exception as e:
                return jsonify({"error": str(e)}), 500
        return jsonify(default_settings)

    elif request.method == 'POST':
        try:
            data = request.json or {}
            # Filter keys to match default_settings
            updated_settings = {}
            for k in default_settings.keys():
                if k in data:
                    if isinstance(default_settings[k], bool):
                        updated_settings[k] = bool(data[k])
                    else:
                        updated_settings[k] = str(data[k]).strip()
                else:
                    updated_settings[k] = default_settings[k]

            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(updated_settings, f, indent=4)
            return jsonify({"success": True, "message": "Settings saved successfully!"})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

# ─────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    print("=" * 54)
    print("  JobsCheck Master Dashboard")
    print("  http://localhost:8080")
    print("=" * 54)
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
    app.run(host='0.0.0.0', port=8080, debug=False)
