<?php
/**
 * ============================================================
 * JOBSCHECK — NAUKRI-STYLE JOB APPLICATION SYSTEM
 * ============================================================
 * Kahan add karna hai:
 *   WordPress Admin → Plugins → Code Snippets → Add New
 *   Title: "JobsCheck Apply System"
 *   Run: Everywhere
 *   Paste this entire file content and click SAVE & ACTIVATE
 * ============================================================
 */
/**
 * Check if the current post is a recruiter-posted job.
 * Recruiter jobs are defined as:
 * 1. The author of the post does NOT have the 'administrator' role.
 * 2. OR, the post content contains a 'mailto:' link.
 */
function jc_is_recruiter_job($post) {
    if (!$post) return false;

    // 1. If author is not administrator, it's a recruiter job
    $author_id = $post->post_author;
    if ($author_id) {
        $author_userdata = get_userdata($author_id);
        if ($author_userdata && !in_array('administrator', $author_userdata->roles)) {
            return true;
        }
    }

    // 2. If original content contains a mailto link
    if (strpos($post->post_content, 'mailto:') !== false) {
        return true;
    }

    return false;
}

// ─────────────────────────────────────────────
// 1. POST CONTENT FILTER: Purana email text hatao
// ─────────────────────────────────────────────
add_filter('the_content', 'jc_remove_old_apply_text', 5);
function jc_remove_old_apply_text($content) {
    if (!is_single()) return $content;
    global $post;
    if (!jc_is_recruiter_job($post)) return $content;
    
    // Pattern 1: <a href="mailto:..."> wala
    $content = preg_replace('/To apply for this job email your details to\s*<[^>]*>.*?<\/[^>]*>/si', '', $content);
    // Pattern 2: Plain text email
    $content = preg_replace('/To apply for this job email your details to\s*[\w._%+\-]+@[\w.\-]+\.[a-zA-Z]{2,}/i', '', $content);
    // Pattern 3: Entire div/p containing this text
    $content = preg_replace('/<p[^>]*>[\s]*To apply for this job[^<]*<\/p>/i', '', $content);
    return $content;
}

// ─────────────────────────────────────────────
// 2. JAVASCRIPT: "Apply for job" button intercept
//    + Modal HTML + CSS inject in wp_footer
// ─────────────────────────────────────────────
add_action('wp_footer', 'jc_apply_modal_output', 99);
function jc_apply_modal_output() {
    if (!is_single()) return;

    global $post;
    if (!jc_is_recruiter_job($post)) return;
    $post_id       = $post->ID;
    $job_title     = esc_js(get_the_title($post_id));
    $nonce         = wp_create_nonce('jc_apply_nonce');
    $ajax_url      = esc_url(admin_url('admin-ajax.php'));
    $is_logged_in  = is_user_logged_in();
    $current_user  = wp_get_current_user();
    $user_name     = $is_logged_in ? esc_attr($current_user->display_name) : '';
    $user_email    = $is_logged_in ? esc_attr($current_user->user_email) : '';
    $login_url     = esc_url(wp_login_url(get_permalink($post_id)));
    $register_url  = esc_url(wp_registration_url());
    $logged_in_js  = $is_logged_in ? 'true' : 'false';

    ?>
<!-- ══════════════════════════════════════════ -->
<!--   JOBSCHECK APPLY SYSTEM — Modal + CSS + JS -->
<!-- ══════════════════════════════════════════ -->
<style id="jc-apply-styles">
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800&display=swap');

/* ── OVERLAY ── */
#jc-overlay {
    display: none;
    position: fixed;
    inset: 0;
    z-index: 99999;
    background: rgba(15, 23, 42, 0.7);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    align-items: center;
    justify-content: center;
    animation: jcFadeIn 0.25s ease;
}
#jc-overlay.active { display: flex; }

@keyframes jcFadeIn {
    from { opacity: 0; }
    to   { opacity: 1; }
}

/* ── MODAL BOX ── */
#jc-modal {
    background: #fff;
    border-radius: 24px;
    width: 90%;
    max-width: 520px;
    max-height: 90vh;
    overflow-y: auto;
    box-shadow: 0 40px 80px rgba(37, 99, 235, 0.25), 0 0 0 1px rgba(37,99,235,0.08);
    animation: jcSlideUp 0.3s cubic-bezier(0.34, 1.56, 0.64, 1);
    font-family: 'Outfit', sans-serif;
    position: relative;
}
@keyframes jcSlideUp {
    from { transform: translateY(30px) scale(0.97); opacity: 0; }
    to   { transform: translateY(0) scale(1); opacity: 1; }
}

/* Scrollbar */
#jc-modal::-webkit-scrollbar { width: 5px; }
#jc-modal::-webkit-scrollbar-thumb { background: rgba(37,99,235,0.2); border-radius: 10px; }

/* ── MODAL HEADER ── */
#jc-modal-header {
    background: linear-gradient(135deg, #2563eb 0%, #1e40af 100%);
    padding: 28px 32px 24px;
    border-radius: 24px 24px 0 0;
    position: relative;
}
#jc-modal-header h2 {
    color: #fff !important;
    font-size: 1.3rem !important;
    font-weight: 700 !important;
    margin: 0 0 4px 0 !important;
    line-height: 1.3 !important;
}
#jc-modal-header p {
    color: rgba(255,255,255,0.75) !important;
    font-size: 0.85rem !important;
    margin: 0 !important;
}
#jc-modal-close {
    position: absolute;
    top: 16px; right: 20px;
    background: rgba(255,255,255,0.15);
    border: none;
    color: #fff;
    width: 36px; height: 36px;
    border-radius: 50%;
    font-size: 18px;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    transition: background 0.2s;
}
#jc-modal-close:hover { background: rgba(255,255,255,0.3); }

/* ── MODAL BODY ── */
#jc-modal-body { padding: 28px 32px 32px; }

/* ── LOGIN GATE ── */
#jc-login-gate { text-align: center; padding: 10px 0 20px; }
#jc-login-gate .jc-lock-icon {
    font-size: 3rem;
    margin-bottom: 12px;
    display: block;
}
#jc-login-gate h3 {
    color: #0f172a !important;
    font-size: 1.1rem !important;
    font-weight: 700 !important;
    margin: 0 0 8px 0 !important;
}
#jc-login-gate p {
    color: #64748b !important;
    font-size: 0.9rem !important;
    margin: 0 0 24px 0 !important;
}
.jc-btn-row {
    display: flex;
    gap: 12px;
    justify-content: center;
}
.jc-btn-primary {
    background: linear-gradient(135deg, #2563eb, #1e40af);
    color: #fff !important;
    text-decoration: none !important;
    padding: 12px 28px;
    border-radius: 50px;
    font-weight: 700;
    font-size: 0.9rem;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    transition: transform 0.2s, box-shadow 0.2s;
    border: none;
    cursor: pointer;
    font-family: 'Outfit', sans-serif;
}
.jc-btn-primary:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 20px rgba(37,99,235,0.35);
    color: #fff !important;
}
.jc-btn-outline {
    background: transparent;
    color: #2563eb !important;
    text-decoration: none !important;
    padding: 11px 28px;
    border-radius: 50px;
    font-weight: 700;
    font-size: 0.9rem;
    border: 2px solid #2563eb;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    transition: all 0.2s;
}
.jc-btn-outline:hover {
    background: #eff6ff;
    color: #1e40af !important;
}

/* ── APPLICATION FORM ── */
#jc-apply-form .jc-form-row {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
}
.jc-form-group {
    margin-bottom: 16px;
}
.jc-form-group label {
    display: block;
    font-size: 0.8rem;
    font-weight: 600;
    color: #374151;
    margin-bottom: 6px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}
.jc-form-group input,
.jc-form-group textarea {
    width: 100%;
    padding: 11px 14px;
    border: 2px solid #e2e8f0;
    border-radius: 12px;
    font-size: 0.9rem;
    font-family: 'Outfit', sans-serif;
    color: #0f172a;
    transition: border-color 0.2s, box-shadow 0.2s;
    background: #f8fafc;
    box-sizing: border-box;
}
.jc-form-group input:focus,
.jc-form-group textarea:focus {
    outline: none;
    border-color: #2563eb;
    box-shadow: 0 0 0 4px rgba(37,99,235,0.08);
    background: #fff;
}
.jc-form-group textarea { resize: vertical; min-height: 90px; }

/* Resume Upload Zone */
#jc-resume-zone {
    border: 2px dashed #cbd5e1;
    border-radius: 14px;
    padding: 24px;
    text-align: center;
    cursor: pointer;
    transition: all 0.2s;
    background: #f8fafc;
    position: relative;
}
#jc-resume-zone:hover,
#jc-resume-zone.dragover {
    border-color: #2563eb;
    background: #eff6ff;
}
#jc-resume-zone .jc-upload-icon { font-size: 2rem; display: block; margin-bottom: 8px; }
#jc-resume-zone p {
    color: #64748b !important;
    font-size: 0.85rem !important;
    margin: 0 !important;
}
#jc-resume-zone strong { color: #2563eb; }
#jc-resume-file-input {
    position: absolute;
    inset: 0;
    opacity: 0;
    cursor: pointer;
    width: 100%;
    height: 100%;
}
#jc-file-name {
    display: none;
    margin-top: 10px;
    font-size: 0.85rem;
    color: #2563eb;
    font-weight: 600;
    align-items: center;
    gap: 6px;
}
#jc-file-name.visible { display: flex; justify-content: center; }

/* Submit Button */
#jc-submit-btn {
    width: 100%;
    padding: 14px;
    background: linear-gradient(135deg, #2563eb, #1e40af);
    color: #fff;
    border: none;
    border-radius: 14px;
    font-size: 1rem;
    font-weight: 700;
    font-family: 'Outfit', sans-serif;
    cursor: pointer;
    transition: transform 0.2s, box-shadow 0.2s;
    margin-top: 20px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
}
#jc-submit-btn:hover:not(:disabled) {
    transform: translateY(-2px);
    box-shadow: 0 10px 25px rgba(37,99,235,0.4);
}
#jc-submit-btn:disabled {
    opacity: 0.6;
    cursor: not-allowed;
    transform: none;
}

/* Loading Spinner */
.jc-spinner {
    width: 20px; height: 20px;
    border: 3px solid rgba(255,255,255,0.3);
    border-top-color: #fff;
    border-radius: 50%;
    animation: jcSpin 0.8s linear infinite;
}
@keyframes jcSpin { to { transform: rotate(360deg); } }

/* Success State */
#jc-success {
    display: none;
    text-align: center;
    padding: 20px 0 10px;
}
#jc-success .jc-success-icon { font-size: 3.5rem; margin-bottom: 16px; display: block; }
#jc-success h3 {
    color: #059669 !important;
    font-size: 1.3rem !important;
    font-weight: 800 !important;
    margin: 0 0 8px 0 !important;
}
#jc-success p {
    color: #64748b !important;
    font-size: 0.9rem !important;
    margin: 0 !important;
}

/* Error Message */
#jc-error-msg {
    display: none;
    background: #fef2f2;
    border: 1px solid #fecaca;
    color: #dc2626 !important;
    border-radius: 10px;
    padding: 12px 16px;
    font-size: 0.85rem;
    margin-top: 14px;
    font-weight: 500;
}

/* ── INLINE APPLY BUTTON (replaces old one) ── */
.jc-apply-trigger {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    background: linear-gradient(135deg, #2563eb, #1e40af);
    color: #fff !important;
    padding: 14px 32px;
    border-radius: 50px;
    font-weight: 700;
    font-size: 1rem;
    font-family: 'Outfit', sans-serif;
    cursor: pointer;
    border: none;
    text-decoration: none !important;
    transition: transform 0.2s, box-shadow 0.2s;
    box-shadow: 0 4px 15px rgba(37,99,235,0.3);
    margin: 20px 0;
}
.jc-apply-trigger:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 25px rgba(37,99,235,0.45);
    color: #fff !important;
}
.jc-apply-wrapper {
    text-align: center;
    padding: 10px 0 30px;
}

/* Required star */
.jc-required { color: #ef4444; margin-left: 2px; }

/* Divider */
.jc-divider {
    border: none;
    height: 1px;
    background: #e2e8f0;
    margin: 20px 0;
}

/* User info chip */
.jc-user-chip {
    background: #eff6ff;
    border-radius: 50px;
    padding: 8px 16px;
    font-size: 0.8rem;
    color: #2563eb;
    font-weight: 600;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    margin-bottom: 20px;
    border: 1px solid #bfdbfe;
}

@media (max-width: 540px) {
    #jc-modal { border-radius: 20px 20px 0 0; max-height: 95vh; position: fixed; bottom: 0; width: 100%; max-width: 100%; }
    #jc-modal-header { border-radius: 20px 20px 0 0; padding: 22px 20px 18px; }
    #jc-modal-body { padding: 20px 20px 24px; }
    #jc-apply-form .jc-form-row { grid-template-columns: 1fr; gap: 0; }
    #jc-overlay { align-items: flex-end; }
    .jc-btn-row { flex-direction: column; }
}
</style>

<!-- ══ MODAL HTML ══ -->
<div id="jc-overlay" role="dialog" aria-modal="true" aria-labelledby="jc-modal-title">
    <div id="jc-modal">

        <!-- Header -->
        <div id="jc-modal-header">
            <button id="jc-modal-close" aria-label="Close">✕</button>
            <h2 id="jc-modal-title">💼 Apply for this Job</h2>
            <p id="jc-modal-job-title"><?php echo esc_html(get_the_title($post_id)); ?></p>
        </div>

        <!-- Body -->
        <div id="jc-modal-body">

            <!-- LOGIN GATE (shown when not logged in) -->
            <div id="jc-login-gate" style="<?php echo $is_logged_in ? 'display:none;' : ''; ?>">
                <span class="jc-lock-icon">🔐</span>
                <h3>Login karo ya Account banao</h3>
                <p>Is job ke liye apply karne ke liye pehle apna account banana hoga ya login karo.</p>
                <div class="jc-btn-row">
                    <a href="<?php echo $login_url; ?>" class="jc-btn-primary" id="jc-login-btn">
                        🔑 Login karo
                    </a>
                    <a href="<?php echo $register_url; ?>" class="jc-btn-outline" id="jc-register-btn">
                        ✨ Account banao
                    </a>
                </div>
            </div>

            <!-- APPLICATION FORM (shown when logged in) -->
            <div id="jc-apply-form" style="<?php echo $is_logged_in ? '' : 'display:none;'; ?>">

                <!-- User info chip -->
                <div class="jc-user-chip">
                    👤 <?php echo esc_html($is_logged_in ? $current_user->display_name : ''); ?> ke naam se apply ho rahi hai
                </div>

                <form id="jc-application-form" enctype="multipart/form-data">
                    <?php wp_nonce_field('jc_apply_nonce', 'jc_nonce_field'); ?>
                    <input type="hidden" name="post_id" id="jc-post-id" value="<?php echo esc_attr($post_id); ?>">

                    <!-- Row 1: Name + Phone -->
                    <div class="jc-form-row">
                        <div class="jc-form-group">
                            <label for="jc-name">Poora Naam <span class="jc-required">*</span></label>
                            <input type="text" id="jc-name" name="applicant_name"
                                value="<?php echo esc_attr($user_name); ?>"
                                placeholder="Apna naam likhein" required>
                        </div>
                        <div class="jc-form-group">
                            <label for="jc-phone">Phone Number <span class="jc-required">*</span></label>
                            <input type="tel" id="jc-phone" name="applicant_phone"
                                placeholder="+91 98765 43210" required
                                pattern="[0-9+\-\s()]{7,15}">
                        </div>
                    </div>

                    <!-- Email (readonly, from account) -->
                    <div class="jc-form-group">
                        <label for="jc-email">Email Address <span class="jc-required">*</span></label>
                        <input type="email" id="jc-email" name="applicant_email"
                            value="<?php echo esc_attr($user_email); ?>"
                            placeholder="aapka@email.com" required
                            <?php echo $is_logged_in ? 'readonly style="background:#f0f4f8;cursor:not-allowed;"' : ''; ?>>
                    </div>

                    <!-- Row 2: City + Experience -->
                    <div class="jc-form-row">
                        <div class="jc-form-group">
                            <label for="jc-city">Shehar / City <span class="jc-required">*</span></label>
                            <input type="text" id="jc-city" name="applicant_city"
                                placeholder="Jaise: Delhi, Mumbai" required>
                        </div>
                        <div class="jc-form-group">
                            <label for="jc-experience">Experience</label>
                            <input type="text" id="jc-experience" name="applicant_experience"
                                placeholder="Jaise: 2 saal, Fresher">
                        </div>
                    </div>

                    <hr class="jc-divider">

                    <!-- Resume Upload -->
                    <div class="jc-form-group">
                        <label>Resume Upload <span class="jc-required">*</span> <span style="font-weight:400;text-transform:none;color:#64748b;">(PDF ya Word, max 5MB)</span></label>
                        <div id="jc-resume-zone">
                            <input type="file" id="jc-resume-file-input" name="resume"
                                accept=".pdf,.doc,.docx,application/pdf,application/msword,application/vnd.openxmlformats-officedocument.wordprocessingml.document">
                            <span class="jc-upload-icon">📄</span>
                            <p><strong>Click karo ya drag karo</strong><br>Apna resume yahan upload karo</p>
                        </div>
                        <div id="jc-file-name">
                            <span>📎</span>
                            <span id="jc-file-name-text"></span>
                            <span id="jc-file-remove" style="color:#ef4444;cursor:pointer;margin-left:4px;" title="Remove">✕</span>
                        </div>
                    </div>

                    <!-- Cover Letter -->
                    <div class="jc-form-group">
                        <label for="jc-cover">Cover Letter <span style="font-weight:400;text-transform:none;color:#64748b;">(Optional)</span></label>
                        <textarea id="jc-cover" name="cover_letter"
                            placeholder="Apne baare mein kuch batao — experience, skills, kyu ye job chahiye..."></textarea>
                    </div>

                    <!-- Error Message -->
                    <div id="jc-error-msg" role="alert"></div>

                    <!-- Submit -->
                    <button type="submit" id="jc-submit-btn">
                        <span id="jc-btn-text">🚀 Apply karo</span>
                    </button>
                </form>

                <!-- Success -->
                <div id="jc-success">
                    <span class="jc-success-icon">🎉</span>
                    <h3>Application Submit Ho Gayi!</h3>
                    <p>Recruiter aapke resume ke saath contact karega.<br>Confirmation email bhi bheja gaya hai.</p>
                </div>

            </div><!-- /jc-apply-form -->
        </div><!-- /jc-modal-body -->
    </div><!-- /jc-modal -->
</div><!-- /jc-overlay -->

<script id="jc-apply-script">
(function() {
    'use strict';

    var JC = {
        postId:     '<?php echo esc_js($post_id); ?>',
        ajaxUrl:    '<?php echo esc_js(admin_url('admin-ajax.php')); ?>',
        nonce:      '<?php echo esc_js($nonce); ?>',
        isLoggedIn: <?php echo $logged_in_js; ?>,
        jobTitle:   '<?php echo esc_js(get_the_title($post_id)); ?>'
    };

    // ── 1. DOM Ready ──────────────────────────────────────
    document.addEventListener('DOMContentLoaded', function() {
        interceptApplyButton();
        setupModalClose();
        setupResumeUpload();
        setupFormSubmit();
    });

    // ── 2. Find & replace the old "Apply for job" link/button ──
    function interceptApplyButton() {
        // Target container of post content to restrict search
        var container = document.querySelector('.entry-content, .post-content, .site-main, .site-content, article, .wrap') || document;

        // Target the specific old apply anchor with mailto
        document.querySelectorAll('a[href^="mailto"]').forEach(function(el) {
            replaceWithJCButton(el);
        });

        // Also find buttons/links with "apply" text inside the content area
        container.querySelectorAll('a, button').forEach(function(el) {
            var text = el.innerText ? el.innerText.trim().toLowerCase() : '';
            var href = el.getAttribute('href') || '';
            // Skip our own elements
            if (el.id && el.id.startsWith('jc-')) return;
            if (el.closest('#jc-overlay')) return;

            if (
                (text.includes('apply') && !text.includes('applied')) ||
                href.startsWith('mailto:')
            ) {
                replaceWithJCButton(el);
            }
        });
    }

    function replaceWithJCButton(oldEl) {
        if (oldEl.dataset.jcReplaced) return;
        oldEl.dataset.jcReplaced = 'true';

        var wrapper = document.createElement('div');
        wrapper.className = 'jc-apply-wrapper';

        var btn = document.createElement('button');
        btn.className = 'jc-apply-trigger';
        btn.innerHTML = '🚀 Apply';
        btn.id = 'jc-main-apply-btn';
        btn.setAttribute('aria-haspopup', 'dialog');
        btn.addEventListener('click', openModal);

        wrapper.appendChild(btn);

        // Replace the old element
        if (oldEl.parentNode) {
            oldEl.parentNode.insertBefore(wrapper, oldEl);
            oldEl.style.display = 'none';
        }
    }

    // ── 3. Modal Open/Close ────────────────────────────────
    function openModal(e) {
        if (e) e.preventDefault();
        document.getElementById('jc-overlay').classList.add('active');
        document.body.style.overflow = 'hidden';
        // Focus first focusable element
        setTimeout(function() {
            var firstInput = document.querySelector('#jc-modal input:not([readonly]), #jc-modal a');
            if (firstInput) firstInput.focus();
        }, 300);
    }

    function closeModal() {
        document.getElementById('jc-overlay').classList.remove('active');
        document.body.style.overflow = '';
    }

    function setupModalClose() {
        document.getElementById('jc-modal-close').addEventListener('click', closeModal);
        document.getElementById('jc-overlay').addEventListener('click', function(e) {
            if (e.target === this) closeModal();
        });
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') closeModal();
        });
    }

    // ── 4. Resume Upload Drag-Drop ─────────────────────────
    function setupResumeUpload() {
        var zone    = document.getElementById('jc-resume-zone');
        var input   = document.getElementById('jc-resume-file-input');
        var nameEl  = document.getElementById('jc-file-name');
        var nameText= document.getElementById('jc-file-name-text');
        var removeBtn = document.getElementById('jc-file-remove');

        if (!zone) return;

        // Drag events
        zone.addEventListener('dragover', function(e) {
            e.preventDefault();
            zone.classList.add('dragover');
        });
        zone.addEventListener('dragleave', function() {
            zone.classList.remove('dragover');
        });
        zone.addEventListener('drop', function(e) {
            e.preventDefault();
            zone.classList.remove('dragover');
            var files = e.dataTransfer.files;
            if (files.length > 0) {
                input.files = files;
                showFileName(files[0].name);
            }
        });

        // File input change
        input.addEventListener('change', function() {
            if (this.files.length > 0) {
                showFileName(this.files[0].name);
            }
        });

        // Remove file
        if (removeBtn) {
            removeBtn.addEventListener('click', function(e) {
                e.stopPropagation();
                input.value = '';
                nameEl.classList.remove('visible');
                nameText.textContent = '';
            });
        }

        function showFileName(name) {
            nameText.textContent = name;
            nameEl.classList.add('visible');
        }
    }

    // ── 5. Form Submission (AJAX) ──────────────────────────
    function setupFormSubmit() {
        var form = document.getElementById('jc-application-form');
        if (!form) return;

        form.addEventListener('submit', function(e) {
            e.preventDefault();

            var submitBtn = document.getElementById('jc-submit-btn');
            var btnText   = document.getElementById('jc-btn-text');
            var errorDiv  = document.getElementById('jc-error-msg');

            // Validate resume
            var resumeInput = document.getElementById('jc-resume-file-input');
            if (!resumeInput.files || resumeInput.files.length === 0) {
                showError('Resume upload karna zaroori hai!');
                return;
            }

            // Check file size (5MB)
            if (resumeInput.files[0].size > 5 * 1024 * 1024) {
                showError('Resume 5MB se bada nahi hona chahiye!');
                return;
            }

            // Loading state
            submitBtn.disabled = true;
            btnText.innerHTML = '<div class="jc-spinner"></div> Bheja ja raha hai...';
            errorDiv.style.display = 'none';

            // Build FormData
            var data = new FormData(form);
            data.append('action', 'jc_job_apply');
            data.append('nonce', JC.nonce);
            data.append('post_id', JC.postId);
            // Replace the WP nonce field with our AJAX nonce
            data.set('jc_nonce_field', JC.nonce);

            fetch(JC.ajaxUrl, {
                method: 'POST',
                body: data,
                credentials: 'same-origin'
            })
            .then(function(res) { return res.json(); })
            .then(function(resp) {
                if (resp.success) {
                    // Show success
                    form.style.display = 'none';
                    document.getElementById('jc-success').style.display = 'block';
                    // Auto close after 4s
                    setTimeout(closeModal, 4000);
                } else {
                    showError(resp.data && resp.data.message ? resp.data.message : 'Kuch galat hua. Dobara try karo.');
                    submitBtn.disabled = false;
                    btnText.innerHTML = '🚀 Apply karo';
                }
            })
            .catch(function() {
                showError('Network error. Internet connection check karo.');
                submitBtn.disabled = false;
                btnText.innerHTML = '🚀 Apply karo';
            });

            function showError(msg) {
                errorDiv.textContent = '⚠️ ' + msg;
                errorDiv.style.display = 'block';
                errorDiv.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
            }
        });
    }

})();
</script>
    <?php
}

// ─────────────────────────────────────────────
// 3. AJAX HANDLER — Form Process + Email Send
// ─────────────────────────────────────────────

// Not logged in → reject
add_action('wp_ajax_nopriv_jc_job_apply', function() {
    wp_send_json_error(['message' => 'Apply karne ke liye pehle login karo.']);
});

// Logged in → process
add_action('wp_ajax_jc_job_apply', 'jc_process_job_application');

function jc_process_job_application() {

    // ── Security check ──
    if (!check_ajax_referer('jc_apply_nonce', 'nonce', false)) {
        wp_send_json_error(['message' => 'Security check fail hua. Page reload karo.']);
        return;
    }

    if (!is_user_logged_in()) {
        wp_send_json_error(['message' => 'Login required.']);
        return;
    }

    // ── Get job post ──
    $post_id = intval($_POST['post_id'] ?? 0);
    $post    = get_post($post_id);
    if (!$post) {
        wp_send_json_error(['message' => 'Job post nahi mili.']);
        return;
    }

    // ── Recruiter email = job poster ka email ──
    $recruiter_email = get_the_author_meta('user_email', $post->post_author);
    if (empty($recruiter_email)) {
        // Fallback: site admin ka email
        $recruiter_email = get_option('admin_email');
    }

    $job_title = get_the_title($post_id);
    $job_url   = get_permalink($post_id);

    // ── Sanitize form data ──
    $name       = sanitize_text_field($_POST['applicant_name']       ?? '');
    $email      = sanitize_email($_POST['applicant_email']           ?? '');
    $phone      = sanitize_text_field($_POST['applicant_phone']      ?? '');
    $city       = sanitize_text_field($_POST['applicant_city']       ?? '');
    $experience = sanitize_text_field($_POST['applicant_experience'] ?? '');
    $cover      = sanitize_textarea_field($_POST['cover_letter']     ?? '');

    // Basic validation
    if (empty($name) || empty($email) || empty($phone) || empty($city)) {
        wp_send_json_error(['message' => 'Saari zaroori details bharo.']);
        return;
    }
    if (!is_email($email)) {
        wp_send_json_error(['message' => 'Sahi email address dalo.']);
        return;
    }

    // ── Resume Upload ──
    $resume_tmp  = null;
    $resume_name = null;

    if (!empty($_FILES['resume']['tmp_name'])) {
        $allowed_mime = [
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        ];
        $file_mime = $_FILES['resume']['type'];
        $file_size = $_FILES['resume']['size'];
        $file_name = $_FILES['resume']['name'];

        if (!in_array($file_mime, $allowed_mime, true)) {
            wp_send_json_error(['message' => 'Sirf PDF ya Word (.doc/.docx) resume accept hoga.']);
            return;
        }
        if ($file_size > 5 * 1024 * 1024) {
            wp_send_json_error(['message' => 'Resume size 5MB se kam hona chahiye.']);
            return;
        }

        $resume_tmp  = $_FILES['resume']['tmp_name'];
        $resume_name = sanitize_file_name($file_name);
    } else {
        wp_send_json_error(['message' => 'Resume upload karna zaroori hai.']);
        return;
    }

    // ── Build Recruiter Email ──
    $cover_html = $cover ? "
        <tr>
            <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;width:35%;'>Cover Letter</td>
            <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#475569;'>". nl2br(esc_html($cover)) ."</td>
        </tr>" : '';

    $exp_html = $experience ? "
        <tr>
            <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;'>Experience</td>
            <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#475569;'>". esc_html($experience) ."</td>
        </tr>" : '';

    $recruiter_subject = "New Application: " . $job_title . " — " . $name;
    $recruiter_body    = "
    <html><body style='margin:0;padding:0;background:#f1f5f9;font-family:Arial,sans-serif;'>
    <div style='max-width:600px;margin:30px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08);'>

        <!-- Header -->
        <div style='background:linear-gradient(135deg,#2563eb,#1e40af);padding:28px 32px;'>
            <h1 style='color:#fff;margin:0;font-size:22px;'>JobsCheck</h1>
            <p style='color:rgba(255,255,255,0.8);margin:6px 0 0;font-size:14px;'>Naya Application Aaya Hai!</p>
        </div>

        <!-- Body -->
        <div style='padding:28px 32px;'>
            <h2 style='color:#1e40af;font-size:18px;margin:0 0 4px;'>" . esc_html($job_title) . "</h2>
            <p style='color:#64748b;font-size:13px;margin:0 0 24px;'><a href='" . esc_url($job_url) . "' style='color:#2563eb;text-decoration:none;'>Job post dekhein →</a></p>

            <table style='width:100%;border-collapse:collapse;border-radius:12px;overflow:hidden;border:1px solid #e2e8f0;'>
                <tr style='background:#f8fafc;'>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;width:35%;'>Naam</td>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#0f172a;font-weight:700;'>" . esc_html($name) . "</td>
                </tr>
                <tr>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;'>Email</td>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;'><a href='mailto:" . esc_attr($email) . "' style='color:#2563eb;'>" . esc_html($email) . "</a></td>
                </tr>
                <tr style='background:#f8fafc;'>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;'>Phone</td>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#475569;'>" . esc_html($phone) . "</td>
                </tr>
                <tr>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#374151;font-weight:600;'>Shehar</td>
                    <td style='padding:12px 16px;border-bottom:1px solid #e2e8f0;color:#475569;'>" . esc_html($city) . "</td>
                </tr>
                " . $exp_html . "
                " . $cover_html . "
            </table>

            <div style='margin-top:20px;padding:16px;background:#eff6ff;border-radius:10px;border:1px solid #bfdbfe;'>
                <p style='margin:0;font-size:13px;color:#1e40af;'><strong>📎 Resume:</strong> " . esc_html($resume_name) . " attached hai is email mein.</p>
            </div>

            <p style='margin-top:24px;'>
                <a href='mailto:" . esc_attr($email) . "' style='background:#2563eb;color:#fff;padding:12px 24px;text-decoration:none;border-radius:8px;font-weight:700;display:inline-block;'>Reply karo Applicant ko</a>
            </p>
        </div>

        <div style='background:#f8fafc;padding:16px 32px;border-top:1px solid #e2e8f0;text-align:center;'>
            <p style='margin:0;font-size:12px;color:#94a3b8;'>JobsCheck.in — Job Portal | Aap recruiter hain is post ke</p>
        </div>
    </div>
    </body></html>";

    $r_headers = [
        'Content-Type: text/html; charset=UTF-8',
        'Reply-To: ' . $name . ' <' . $email . '>',
    ];

    // Send to recruiter (with resume attachment)
    $attachments = [$resume_tmp];
    $sent = wp_mail($recruiter_email, $recruiter_subject, $recruiter_body, $r_headers, $attachments);

    if (!$sent) {
        wp_send_json_error(['message' => 'Email send karne mein error aayi. Admin se contact karo.']);
        return;
    }

    // ── Confirmation Email to Applicant ──
    $conf_subject = "Application Submit Ho Gayi — " . $job_title;
    $conf_body    = "
    <html><body style='margin:0;padding:0;background:#f1f5f9;font-family:Arial,sans-serif;'>
    <div style='max-width:600px;margin:30px auto;background:#fff;border-radius:16px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08);'>
        <div style='background:linear-gradient(135deg,#059669,#047857);padding:28px 32px;text-align:center;'>
            <div style='font-size:48px;margin-bottom:8px;'>🎉</div>
            <h1 style='color:#fff;margin:0;font-size:22px;'>Application Submit Hui!</h1>
        </div>
        <div style='padding:28px 32px;'>
            <p style='color:#374151;font-size:15px;'>Namaste <strong>" . esc_html($name) . "</strong>,</p>
            <p style='color:#374151;font-size:15px;'>Aapki application <strong>" . esc_html($job_title) . "</strong> ke liye successfully submit ho gayi hai.</p>

            <div style='background:#f0fdf4;border:1px solid #86efac;border-radius:10px;padding:16px;margin:20px 0;'>
                <p style='margin:0;color:#166534;font-size:14px;'><strong>✅ Kya bheja gaya:</strong><br>
                Aapka resume aur details recruiter ke paas pahunch gaye hain.<br>
                Recruiter jald hi aapse contact karega.</p>
            </div>

            <p style='color:#64748b;font-size:14px;'>Agar koi sawaal ho to JobsCheck.in visit karein.</p>
            <p><a href='https://jobscheck.in' style='background:#2563eb;color:#fff;padding:12px 24px;text-decoration:none;border-radius:8px;font-weight:700;display:inline-block;'>JobsCheck.in Visit Karo</a></p>
        </div>
        <div style='background:#f8fafc;padding:16px 32px;border-top:1px solid #e2e8f0;text-align:center;'>
            <p style='margin:0;font-size:12px;color:#94a3b8;'>JobsCheck.in — Apna Dream Job Dhundo</p>
        </div>
    </div>
    </body></html>";

    $c_headers = ['Content-Type: text/html; charset=UTF-8'];
    wp_mail($email, $conf_subject, $conf_body, $c_headers);

    wp_send_json_success(['message' => 'Application successfully submit ho gayi!']);
}

// ─────────────────────────────────────────────
// 4. (Optional) CSS to force-hide old email text
//    via inline style injection
// ─────────────────────────────────────────────
add_action('wp_head', function() {
    if (!is_single()) return;
    global $post;
    if (!jc_is_recruiter_job($post)) return;
    echo '<style>
        /* Hide old "email your details" apply block */
        p:has(> a[href^="mailto"]) { display: none !important; }
        a[href^="mailto"].apply-button,
        a[href^="mailto"].apply-btn,
        .apply-section a[href^="mailto"] { display: none !important; }
    </style>';
});
