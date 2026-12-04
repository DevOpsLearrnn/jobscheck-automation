"""
src/verification.py
Verification worker — checks apply links for each job in the DB
and updates verification_status + logo badge.

Run manually:   python -m src.verification
"""
import os
import sqlite3
import requests
import re
from datetime import datetime

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(_PROJECT_ROOT, "jobscheck.db")

_BAD_PATTERNS = [
    r"linkedin\.com/(login|signup|authwall|checkpoint)",
    r"accounts\.google\.com",
    r"login\.microsoftonline\.com",
    r"glassdoor\.com/member",
    r"naukri\.com/login",
    r"indeed\.com/account",
    r"bayt\.com/login",
    r"naukrigulf\.com/member",
]
_BAD_RE = re.compile("|".join(_BAD_PATTERNS), re.IGNORECASE)

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _url_is_live(url: str) -> bool:
    """Return True if the URL returns a 2xx/3xx response and is not a login wall."""
    if not url or _BAD_RE.search(url):
        return False
    try:
        r = requests.head(url, headers=HEADERS, timeout=10, allow_redirects=True)
        if r.status_code < 400:
            # Check final URL too
            if _BAD_RE.search(r.url):
                return False
            return True
    except Exception:
        pass
    return False


def run_verification(limit: int = 50):
    """Verify apply_url for pending/verified jobs and update their status."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute(
        "SELECT job_id, apply_url, source_url FROM job WHERE status != 'expired' LIMIT ?",
        (limit,),
    )
    rows = cur.fetchall()
    print(f"[VERIFY] Checking {len(rows)} jobs...")

    for row in rows:
        apply_url = row["apply_url"] or row["source_url"] or ""
        live = _url_is_live(apply_url)
        new_status = "verified" if live else "rejected"
        print(f"  {'✅' if live else '❌'} [{row['job_id']}] {apply_url[:60]} → {new_status}")
        cur.execute(
            "UPDATE job SET verification_status=?, verified_date=? WHERE job_id=?",
            (new_status, datetime.utcnow().strftime("%Y-%m-%d"), row["job_id"]),
        )

    conn.commit()
    conn.close()
    print("[VERIFY] Done.")


if __name__ == "__main__":
    run_verification()
