"""
src/tasks/cleanup.py
Daily cleanup task — marks old/expired jobs in the local SQLite DB
and optionally unpublishes them from WordPress.

Run manually:   python -m src.tasks.cleanup
Or schedule via Windows Task Scheduler / cron.
"""
import os
import sqlite3
import sys
import argparse
from datetime import datetime, timedelta

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB_PATH = os.path.join(_PROJECT_ROOT, "jobscheck.db")

EXPIRE_AFTER_DAYS = 45   # Mark published jobs as expired after N days
DELETE_AFTER_DAYS = 7    # Delete expired rows N days after expiry


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def mark_expired(dry_run: bool = False):
    """Mark jobs whose posted_date is older than EXPIRE_AFTER_DAYS as expired."""
    cutoff = (datetime.utcnow() - timedelta(days=EXPIRE_AFTER_DAYS)).strftime("%Y-%m-%d")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT job_id, title, posted_date FROM job WHERE status = 'published' AND posted_date < ?",
        (cutoff,),
    )
    rows = cur.fetchall()
    print(f"[CLEANUP] Found {len(rows)} jobs to expire (posted before {cutoff})")
    for row in rows:
        print(f"  → Expiring: [{row['job_id']}] {row['title']} (posted: {row['posted_date']})")
        if not dry_run:
            cur.execute(
                "UPDATE job SET status='expired', verified_date=? WHERE job_id=?",
                (datetime.utcnow().strftime("%Y-%m-%d"), row["job_id"]),
            )
    if not dry_run:
        conn.commit()
    conn.close()


def delete_old_expired(dry_run: bool = False):
    """Delete rows that have been in 'expired' state for DELETE_AFTER_DAYS days."""
    cutoff = (datetime.utcnow() - timedelta(days=DELETE_AFTER_DAYS)).strftime("%Y-%m-%d")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT job_id, title FROM job WHERE status = 'expired' AND verified_date < ?",
        (cutoff,),
    )
    rows = cur.fetchall()
    print(f"[CLEANUP] Found {len(rows)} expired jobs to delete (grace period over)")
    for row in rows:
        print(f"  → Deleting: [{row['job_id']}] {row['title']}")
        if not dry_run:
            cur.execute("DELETE FROM job WHERE job_id=?", (row["job_id"],))
    if not dry_run:
        conn.commit()
    conn.close()


def run_cleanup(dry_run: bool = False):
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Running Jobscheck Cleanup — {datetime.utcnow().isoformat()}Z")
    mark_expired(dry_run=dry_run)
    delete_old_expired(dry_run=dry_run)
    print("[CLEANUP] Done.\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jobscheck cleanup task")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without writing to DB")
    args = parser.parse_args()
    run_cleanup(dry_run=args.dry_run)
