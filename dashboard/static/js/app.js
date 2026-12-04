document.addEventListener('DOMContentLoaded', () => {

    // ── Tab Navigation ────────────────────────────────────────────
    const navItems    = document.querySelectorAll('.nav-item');
    const botSections = document.querySelectorAll('.bot-section');

    navItems.forEach(item => {
        item.addEventListener('click', e => {
            e.preventDefault();
            navItems.forEach(n => n.classList.remove('active'));
            botSections.forEach(s => s.classList.remove('active'));
            item.classList.add('active');
            document.getElementById(item.getAttribute('data-target')).classList.add('active');
        });
    });

    // ── SSE Helper ────────────────────────────────────────────────
    function startBotProcess(botId, endpoint, btnElement, stopBtnElement, consoleElementId, defaultBtnText) {
        const consoleEl = document.getElementById(consoleElementId);

        btnElement.disabled = true;
        btnElement.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Running...';
        if (stopBtnElement) stopBtnElement.disabled = false;

        const timeStr = new Date().toLocaleTimeString();
        consoleEl.innerHTML += `<div class="sys-msg">--- Started at ${timeStr} ---</div>`;
        scrollToBottom(consoleEl);

        const eventSource = new EventSource(endpoint);
        let stopHandler = null;

        function cleanup() {
            if (eventSource) eventSource.close();
            btnElement.disabled = false;
            btnElement.innerHTML = `<i class="fa-solid fa-play"></i> ${defaultBtnText}`;
            if (stopBtnElement) {
                stopBtnElement.disabled = true;
                stopBtnElement.innerHTML = '<i class="fa-solid fa-stop"></i> Stop';
                if (stopHandler) stopBtnElement.removeEventListener('click', stopHandler);
            }
        }

        eventSource.onmessage = function(event) {
            const data = event.data;
            if (data.startsWith('[PROCESS_FINISHED]')) {
                consoleEl.innerHTML += `<div class="sys-msg success">--- Process Finished Code: ${data.split(':').pop()} ---</div>`;
                cleanup();
            } else {
                let cls = 'log-line';
                if (data.includes('ERROR') || data.includes('Exception') || data.includes('Traceback')) cls += ' error';
                else if (data.includes('SUCCESS') || data.includes('[DONE]')) cls += ' success';
                else if (data.includes('Warning') || data.includes('[WARN]')) cls += ' warning';
                consoleEl.innerHTML += `<div class="${cls}">${escapeHTML(data)}</div>`;
                if (data.includes('[DONE]')) setTimeout(cleanup, 2000);
            }
            scrollToBottom(consoleEl);
        };

        eventSource.onerror = function() {
            cleanup();
            consoleEl.innerHTML += `<div class="log-line error">--- Connection Result: Completed or Disconnected ---</div>`;
        };

        if (stopBtnElement) {
            stopHandler = async () => {
                stopBtnElement.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Stopping...';
                try {
                    await fetch(`/stop_bot/${botId}`);
                } catch (err) {
                    console.log('Stop failed:', err);
                } finally {
                    cleanup();
                }
            };
            stopBtnElement.addEventListener('click', stopHandler);
        }
    }

    function scrollToBottom(el) { el.scrollTop = el.scrollHeight; }

    function escapeHTML(text) {
        const d = document.createElement('div');
        d.innerText = text;
        return d.innerHTML;
    }

    // ── TAB 1: Email Bot ──────────────────────────────────────────
    const btnEmail     = document.getElementById('btn-run-email');
    const btnStopEmail = document.getElementById('btn-stop-email');
    btnEmail.addEventListener('click', () => {
        const limit = parseInt(document.getElementById('email-limit-input').value) || 3;
        startBotProcess('email_bot', `/run_email?limit=${limit}`, btnEmail, btnStopEmail, 'email-console', 'Run Email Bot');
    });
    document.getElementById('clear-email-log').addEventListener('click', () => {
        document.getElementById('email-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 2: Web Scraper — Private Jobs ─────────────────────────
    const btnPrivateGo   = document.getElementById('btn-run-private-go');
    const btnStopPrivate = document.getElementById('btn-stop-private');
    btnPrivateGo.addEventListener('click', () => {
        const source = document.getElementById('private-source-select').value;
        const limit  = parseInt(document.getElementById('private-limit-input').value) || 5;
        startBotProcess('private_bot', `/run_private?source=${source}&limit=${limit}`, btnPrivateGo, btnStopPrivate, 'competitor-console', 'Run Private');
    });
    document.getElementById('clear-competitor-log').addEventListener('click', () => {
        document.getElementById('competitor-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 2.5: Gov Job Scraper (Competitors) ────────────────────
    const btnGov     = document.getElementById('btn-run-gov');
    const btnStopGov = document.getElementById('btn-stop-gov');
    btnGov.addEventListener('click', () => {
        const limit = parseInt(document.getElementById('gov-limit-input').value) || 5;
        startBotProcess('competitor_bot', `/run_competitor?limit=${limit}`, btnGov, btnStopGov, 'gov-console', 'Run Gov Scraper');
    });
    document.getElementById('clear-gov-log').addEventListener('click', () => {
        document.getElementById('gov-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 3: Gulf Jobs (own console + own stop) ─────────────────
    const btnGulfGo   = document.getElementById('btn-run-gulf-go');
    const btnStopGulf = document.getElementById('btn-stop-gulf');

    btnGulfGo.addEventListener('click', () => {
        const source = document.getElementById('gulf-source-select').value;
        const limit  = parseInt(document.getElementById('gulf-limit-input').value) || 5;
        startBotProcess('gulf_bot', `/run_gulf?source=${source}&limit=${limit}`, btnGulfGo, btnStopGulf, 'gulf-console', 'Run Gulf');
    });

    document.getElementById('clear-gulf-log').addEventListener('click', () => {
        document.getElementById('gulf-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 3.5: Company Career Bot ──────────────────────────────
    const btnCareer     = document.getElementById('btn-run-career');
    const btnStopCareer = document.getElementById('btn-stop-career');

    btnCareer.addEventListener('click', () => {
        const source = document.getElementById('career-source-select').value;
        const limit  = parseInt(document.getElementById('career-limit-input').value) || 5;
        startBotProcess('career_bot', `/run_career?source=${source}&limit=${limit}`, btnCareer, btnStopCareer, 'career-console', 'Run Career Bot');
    });

    document.getElementById('clear-career-log').addEventListener('click', () => {
        document.getElementById('career-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 5: eMigrate Copy-Paste ────────────────────────────────
    const btnRunEmigrate   = document.getElementById('btn-run-emigrate');
    const btnStopEmigrate  = document.getElementById('btn-stop-emigrate');
    const emigrateTextarea = document.getElementById('emigrate-jobs-text');
    const emigrateConsole  = document.getElementById('emigrate-console');

    btnRunEmigrate.addEventListener('click', async () => {
        const rawText = emigrateTextarea.value.trim();
        const limit   = parseInt(document.getElementById('emigrate-limit-input').value) || 0;

        if (!rawText) {
            alert('Please paste some job details first.');
            return;
        }

        btnRunEmigrate.disabled = true;
        btnRunEmigrate.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';
        emigrateConsole.innerHTML = '<div class="sys-msg">Saving job list to file...</div>';

        try {
            const saveRes = await fetch('/save_emigrate_jobs', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ jobs_text: rawText })
            });
            const saveResult = await saveRes.json();
            if (saveResult.success) {
                emigrateConsole.innerHTML += '<div class="sys-msg success">Saved successfully! Launching poster...</div>';
                startBotProcess(
                    'emigrate_bot', 
                    `/run_emigrate?limit=${limit}`, 
                    btnRunEmigrate, 
                    btnStopEmigrate, 
                    'emigrate-console', 
                    'Run eMigrate'
                );
            } else {
                emigrateConsole.innerHTML += `<div class="log-line error">❌ Failed to save: ${saveResult.error}</div>`;
                btnRunEmigrate.disabled = false;
                btnRunEmigrate.innerHTML = '<i class="fa-solid fa-play"></i> Run eMigrate';
            }
        } catch (err) {
            emigrateConsole.innerHTML += `<div class="log-line error">❌ Network Error: ${err.message}</div>`;
            btnRunEmigrate.disabled = false;
            btnRunEmigrate.innerHTML = '<i class="fa-solid fa-play"></i> Run eMigrate';
        }
    });

    document.getElementById('clear-emigrate-log').addEventListener('click', () => {
        emigrateConsole.innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 6: Govt Updates (Admit Card / Results / Answer Key / Syllabus) ──
    const btnUpdates     = document.getElementById('btn-run-updates');
    const btnStopUpdates = document.getElementById('btn-stop-updates');

    btnUpdates.addEventListener('click', () => {
        const limit = parseInt(document.getElementById('updates-limit-input').value) || 5;
        startBotProcess('updates_bot', `/run_updates?limit=${limit}`, btnUpdates, btnStopUpdates, 'updates-console', 'Run Govt Updates');
    });

    document.getElementById('clear-updates-log').addEventListener('click', () => {
        document.getElementById('updates-console').innerHTML = '<span class="sys-msg">Cleared.</span>';
    });

    // ── TAB 4: Post Updater ───────────────────────────────────────
    const btnUpdate          = document.getElementById('btn-run-update');
    const updateUrlInput     = document.getElementById('update-url');
    const updateDetailsInput = document.getElementById('update-details');
    const updaterConsole     = document.getElementById('updater-console');

    btnUpdate.addEventListener('click', async () => {
        const url     = updateUrlInput.value.trim();
        const details = updateDetailsInput.value.trim();
        if (!url || !details) { alert('Please provide both URL and Details.'); return; }

        btnUpdate.disabled = true;
        btnUpdate.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Processing...';
        updaterConsole.innerHTML = '<div class="sys-msg">Starting AI Updater process...</div>';

        try {
            const res    = await fetch('/update_post', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ post_url: url, new_data: details }) });
            const result = await res.json();
            if (result.success) {
                updaterConsole.innerHTML += `<div class="log-line success">✅ Success! Post updated.</div>`;
                updaterConsole.innerHTML += `<div class="log-line"><a href="${result.link}" target="_blank" style="color:var(--accent);">View Updated Post</a></div>`;
                updateUrlInput.value = '';
                updateDetailsInput.value = '';
            } else {
                updaterConsole.innerHTML += `<div class="log-line error">❌ Error: ${result.error}</div>`;
            }
        } catch (err) {
            updaterConsole.innerHTML += `<div class="log-line error">❌ Network Error: ${err.message}</div>`;
        } finally {
            btnUpdate.disabled = false;
            btnUpdate.innerHTML = '<i class="fa-solid fa-wand-magic-sparkles"></i> Update Post';
            scrollToBottom(updaterConsole);
        }
    });

    // ── AUTO POST TOGGLE BUTTON (top-right corner) ────────────────
    const autoBtn    = document.getElementById('auto-post-btn');
    const autoThumb  = document.getElementById('auto-post-thumb');
    const autoStatus = document.getElementById('auto-post-status');
    let   autoActive = false;

    function setAutoUI(active) {
        autoActive = active;
        const selectorPanel = document.getElementById('auto-bot-selector');
        if (active) {
            autoBtn.style.background   = '#16a34a';
            autoBtn.style.borderColor  = '#16a34a';
            autoThumb.style.left       = '28px';
            autoThumb.style.background = '#ffffff';
            autoStatus.textContent     = 'ON';
            autoStatus.style.color     = '#4ade80';
            autoStatus.innerHTML = '🟢 ON — Running';
            // Show bot selector panel with animation
            selectorPanel.style.display = 'block';
            selectorPanel.style.animation = 'slideDown 0.3s ease';
        } else {
            autoBtn.style.background   = '#1e293b';
            autoBtn.style.borderColor  = '#334155';
            autoThumb.style.left       = '3px';
            autoThumb.style.background = '#64748b';
            autoStatus.textContent     = 'OFF';
            autoStatus.style.color     = '#64748b';
            autoStatus.innerHTML       = 'OFF';
            // Hide bot selector panel
            selectorPanel.style.display = 'none';
        }
    }

    // Check status on load
    fetch('/auto_post/status').then(r => r.json()).then(d => setAutoUI(d.active)).catch(() => {});

    autoBtn.addEventListener('click', async () => {
        if (!autoActive) {
            // Collect selected bots from checkboxes
            const selectedBots = [];
            document.querySelectorAll('#auto-bot-checkboxes input[type="checkbox"]:checked').forEach(chk => {
                selectedBots.push(chk.value);
            });

            if (selectedBots.length === 0) {
                alert('⚠️ Kam se kam ek bot select karo!');
                return;
            }

            // Ask interval
            const interval = prompt(`Kitne minute baad automatically post ho?\n(Selected: ${selectedBots.join(', ')})\n\nDefault: 60 min`, '60');
            if (interval === null) return; // cancelled

            const limit = parseInt(document.getElementById('email-limit-input')?.value) || 3;

            try {
                const res = await fetch('/auto_post/start', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        bots: selectedBots,
                        limit: limit,
                        interval: parseInt(interval) || 60
                    })
                });
                const data = await res.json();
                if (data.success) {
                    setAutoUI(true);
                    alert(`✅ Auto Post ON!\n\nSelected: ${selectedBots.join(', ')}\nHar ${interval} minute baad automatically post hoga.\n\nDashboard band mat karo.`);
                } else {
                    alert('❌ ' + data.message);
                }
            } catch(e) { alert('Error: ' + e.message); }
        } else {
            try {
                await fetch('/auto_post/stop', { method: 'POST' });
                setAutoUI(false);
            } catch(e) { alert('Error: ' + e.message); }
        }
    });

    // ── TAB 7: Social Media Settings ──────────────────────────────
    const btnSaveSocial = document.getElementById('btn-save-social');

    
    // Load Settings
    async function loadSocialSettings() {
        try {
            const res = await fetch('/api/social_settings');
            const settings = await res.json();
            
            // Checkboxes
            document.getElementById('chk-fb-enabled').checked = !!settings.facebook_enabled;
            document.getElementById('chk-ig-enabled').checked = !!settings.instagram_enabled;
            document.getElementById('chk-yt-enabled').checked = !!settings.youtube_enabled;
            document.getElementById('chk-li-enabled').checked = !!settings.linkedin_enabled;
            document.getElementById('chk-tw-enabled').checked = !!settings.twitter_enabled;
            
            // Inputs
            document.getElementById('fb-page-id').value = settings.facebook_page_id || '';
            document.getElementById('fb-access-token').value = settings.facebook_access_token || '';
            document.getElementById('ig-business-id').value = settings.instagram_business_id || '';
            document.getElementById('ig-access-token').value = settings.instagram_access_token || '';
            document.getElementById('yt-api-key').value = settings.youtube_api_key || '';
            document.getElementById('li-client-id').value = settings.linkedin_client_id || '';
            document.getElementById('li-client-secret').value = settings.linkedin_client_secret || '';
            document.getElementById('tw-api-key').value = settings.twitter_api_key || '';
            document.getElementById('tw-api-secret').value = settings.twitter_api_secret || '';
        } catch (err) {
            console.error('Failed to load social settings:', err);
        }
    }
    
    if (btnSaveSocial) {
        loadSocialSettings();
        
        // Save Settings
        btnSaveSocial.addEventListener('click', async () => {
            btnSaveSocial.disabled = true;
            btnSaveSocial.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Saving...';
            
            const settings = {
                facebook_enabled: document.getElementById('chk-fb-enabled').checked,
                facebook_page_id: document.getElementById('fb-page-id').value,
                facebook_access_token: document.getElementById('fb-access-token').value,
                instagram_enabled: document.getElementById('chk-ig-enabled').checked,
                instagram_business_id: document.getElementById('ig-business-id').value,
                instagram_access_token: document.getElementById('ig-access-token').value,
                youtube_enabled: document.getElementById('chk-yt-enabled').checked,
                youtube_api_key: document.getElementById('yt-api-key').value,
                linkedin_enabled: document.getElementById('chk-li-enabled').checked,
                linkedin_client_id: document.getElementById('li-client-id').value,
                linkedin_client_secret: document.getElementById('li-client-secret').value,
                twitter_enabled: document.getElementById('chk-tw-enabled').checked,
                twitter_api_key: document.getElementById('tw-api-key').value,
                twitter_api_secret: document.getElementById('tw-api-secret').value
            };
            
            try {
                const res = await fetch('/api/social_settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(settings)
                });
                const result = await res.json();
                if (result.success) {
                    alert('✅ Settings saved successfully!');
                } else {
                    alert('❌ Error saving settings: ' + result.error);
                }
            } catch (err) {
                alert('❌ Network Error: ' + err.message);
            } finally {
                btnSaveSocial.disabled = false;
                btnSaveSocial.innerHTML = '<i class="fa-solid fa-save"></i> Save Settings';
            }
        });
    }

});
