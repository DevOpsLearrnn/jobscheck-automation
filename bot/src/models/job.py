# src/models/job.py
"""Job model and SQLite schema for Jobscheck.
The table stores all fields needed for tiered sourcing, logo handling, and verification.
"""
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

DB_PATH = "jobscheck.db"

def init_db():
    """Create the jobs table if it does not exist."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS job (
            job_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            company TEXT,
            country TEXT,
            city TEXT,
            source_name TEXT,
            source_url TEXT,
            apply_url TEXT,
            job_type TEXT,
            posted_date TEXT,
            verified_date TEXT,
            status TEXT CHECK(status IN ('draft','published','expired')) DEFAULT 'draft',
            source_tier INTEGER,
            agent_name TEXT,
            agent_ra_number TEXT,
            logo_path TEXT,
            verification_status TEXT CHECK(verification_status IN ('pending','verified','rejected')) DEFAULT 'pending'
        )
    """)
    conn.commit()
    conn.close()

@dataclass
class Job:
    job_id: str
    title: str
    company: Optional[str] = None
    country: Optional[str] = None
    city: Optional[str] = None
    source_name: Optional[str] = None
    source_url: Optional[str] = None
    apply_url: Optional[str] = None
    job_type: Optional[str] = None
    posted_date: Optional[str] = None
    verified_date: Optional[str] = None
    status: str = "draft"
    source_tier: Optional[int] = None
    agent_name: Optional[str] = None
    agent_ra_number: Optional[str] = None
    logo_path: Optional[str] = None
    verification_status: str = "pending"

    def save(self):
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            """
            INSERT OR REPLACE INTO job (
                job_id, title, company, country, city, source_name, source_url,
                apply_url, job_type, posted_date, verified_date, status,
                source_tier, agent_name, agent_ra_number, logo_path, verification_status
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                self.job_id, self.title, self.company, self.country, self.city,
                self.source_name, self.source_url, self.apply_url, self.job_type,
                self.posted_date, self.verified_date, self.status,
                self.source_tier, self.agent_name, self.agent_ra_number,
                self.logo_path, self.verification_status,
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def from_dict(data: dict) -> "Job":
        return Job(
            job_id=data.get("job_id") or data.get("id") or str(datetime.utcnow().timestamp()),
            title=data.get("title") or data.get("position") or "",
            company=data.get("company"),
            country=data.get("country"),
            city=data.get("city"),
            source_name=data.get("source_name"),
            source_url=data.get("source_url"),
            apply_url=data.get("apply_url"),
            job_type=data.get("job_type"),
            posted_date=data.get("posted_date"),
            verified_date=data.get("verified_date"),
            status=data.get("status", "draft"),
            source_tier=data.get("source_tier"),
            agent_name=data.get("agent_name"),
            agent_ra_number=data.get("agent_ra_number"),
            logo_path=data.get("logo_path"),
            verification_status=data.get("verification_status", "pending"),
        )

# Initialise DB on import
init_db()
