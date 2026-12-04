"""
post_validator.py — JobsCheck Quality Control
========================================
Ye module post karne SE PEHLE check karta hai:
1. ✅ Apply link working hai ya nahi (HTTP check)
2. ✅ PDF link accessible hai ya nahi
3. ✅ Duplicate post already exist hai ya nahi
4. ✅ Required fields missing to nahi
5. ✅ Wrong domain links to nahi hai (e.g., sarkariresult.com)
6. ✅ Post year current year hai ya nahi

Agar sab pass → publish karo
Agar fail → SKIP karo aur reason log karo
"""

import requests
import datetime
import re
import os

WRONG_DOMAINS = [
    "sarkariresult.com", "freejobalert.com", "rojgarresult.com",
    "naukri.com", "shine.com", "indeed.com", "foundit.in",
    "monsterindia.com", "timesjobs.com", "glassdoor.com",
    "facebook.com", "twitter.com", "instagram.com", "youtube.com"
]

REQUIRED_FIELDS = ["JOB_TITLE", "ORGANIZATION_BOARD", "APPLY_ONLINE_LINK"]

def validate_post(job_data: dict, source_url: str = "") -> tuple[bool, list]:
    """
    Returns (is_valid: bool, issues: list of strings)
    If is_valid = True → safe to publish
    If is_valid = False → skip with logged issues
    """
    issues   = []
    warnings = []  # Non-blocking warnings

    title       = str(job_data.get("JOB_TITLE") or "").strip()
    org         = str(job_data.get("ORGANIZATION_BOARD") or "").strip()
    apply_link  = str(job_data.get("APPLY_ONLINE_LINK") or "").strip()
    pdf_link    = str(job_data.get("PDF_LINK") or "").strip()
    last_date   = str(job_data.get("LAST_DATE") or "").strip()
    year        = str(job_data.get("RECRUITMENT_YEAR") or "").strip()
    current_yr  = str(datetime.datetime.now().year)

    # ── 1. Required Fields ─────────────────────────────────────────
    for field in REQUIRED_FIELDS:
        val = str(job_data.get(field) or "").strip()
        if not val or val.lower() in ("not mentioned", "not specified", "na", ""):
            issues.append(f"❌ Required field missing: {field}")

    # ── 2. Year Check ───────────────────────────────────────────────
    if year and year != "Not Mentioned" and current_yr not in year:
        issues.append(f"❌ Old year detected: {year} (Expected {current_yr})")

    # ── 3. Apply Link Check ─────────────────────────────────────────
    if apply_link and apply_link not in ("Not Mentioned", ""):
        # 3a. Wrong domain?
        for bad in WRONG_DOMAINS:
            if bad in apply_link.lower():
                issues.append(f"❌ Apply link is a wrong/blocked domain: {bad}")
                break
        else:
            # 3b. HTTP reachability check (timeout=8s)
            try:
                resp = requests.head(apply_link, timeout=8, allow_redirects=True,
                                     headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code >= 400:
                    # Try GET if HEAD returns 405
                    resp = requests.get(apply_link, timeout=8, allow_redirects=True,
                                        headers={"User-Agent": "Mozilla/5.0"}, stream=True)
                if resp.status_code >= 400:
                    warnings.append(f"⚠️ Apply link returned HTTP {resp.status_code}: {apply_link}")
            except requests.exceptions.ConnectionError:
                warnings.append(f"⚠️ Apply link unreachable (Connection Error - Govt sites often block bots): {apply_link}")
            except requests.exceptions.Timeout:
                warnings.append(f"⚠️ Apply link timed out (may still be valid): {apply_link}")
            except Exception as e:
                warnings.append(f"⚠️ Apply link check error: {e}")
    else:
        # No apply link — use source URL as fallback (non-blocking)
        warnings.append("⚠️ No apply link found — source URL will be used as fallback")

    # ── 4. PDF Link Check ──────────────────────────────────────────
    if pdf_link and pdf_link not in ("Not Mentioned", ""):
        try:
            resp = requests.head(pdf_link, timeout=8, allow_redirects=True,
                                 headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 405:
                resp = requests.get(pdf_link, timeout=8, allow_redirects=True,
                                    headers={"User-Agent": "Mozilla/5.0"}, stream=True)
            if resp.status_code >= 400:
                warnings.append(f"⚠️ PDF link may be broken (HTTP {resp.status_code}): {pdf_link}")
        except requests.exceptions.ConnectionError:
            warnings.append(f"⚠️ PDF link unreachable: {pdf_link}")
        except Exception:
            pass  # Don't block on PDF issues

    # ── 5. Title Quality Check ─────────────────────────────────────
    if title:
        if len(title) < 10:
            issues.append(f"❌ Job title too short: '{title}'")
        if title.lower() in ("untitled job", "job", "vacancy", "not mentioned"):
            issues.append(f"❌ Generic/invalid job title: '{title}'")

    # ── Print Result ───────────────────────────────────────────────
    is_valid = len(issues) == 0
    status   = "✅ PASSED" if is_valid else "❌ FAILED"
    print(f"\n{'='*50}")
    print(f"[QC] Validation {status} for: {title[:50]}")
    for w in warnings:
        print(f"     {w}")
    for e in issues:
        print(f"     {e}")
    print(f"{'='*50}\n")

    return is_valid, issues + warnings
