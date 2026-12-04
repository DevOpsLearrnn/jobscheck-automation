"""
email_reader.py
Reads a specific Gmail label and extracts job-related URLs from email bodies.
Lessons Learned:
  - Label name must be quoted properly for IMAP select
  - Blacklist non-job links to save API quota
  - Use FROM filter so we only process Google Alert emails
"""
import imaplib
import email
import re
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

EMAIL_USER  = os.getenv("EMAIL_USER")
EMAIL_PASS  = os.getenv("EMAIL_PASS")
GMAIL_LABEL = os.getenv("GMAIL_LABEL", "Google alert")

# URLs containing any of these strings are skipped
URL_BLACKLIST = [
    "google.com/alerts/", "manage-alerts", "schema.org", "w3.org",
    "facebook.com", "twitter.com", "instagram.com", "youtube.com",
    "linkedin.com/sharing", "support.google.com",
    "/news/", "/sports/", "/entertainment/", "/video/", "/insight/",
]

def get_email_links(days_back: int = 2, limit: int = 10) -> list:
    """
    Connects to Gmail via IMAP, selects the configured label,
    and returns a de-duplicated list of job-related URLs found
    in emails from the last `days_back` days.
    """
    print(f"Connecting to Gmail label: [{GMAIL_LABEL}]...")
    links = []

    if not EMAIL_USER or not EMAIL_PASS:
        print("[ERROR] EMAIL_USER / EMAIL_PASS missing from .env")
        return links

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_USER, EMAIL_PASS)

        # IMAP label selection - wrap in quotes for labels with spaces
        label = f'"{GMAIL_LABEL}"'
        status, _ = mail.select(label)
        if status != "OK":
            print(f"[ERROR] Could not select label {label}. Check Gmail settings.")
            mail.logout()
            return links

        since_date = (datetime.now() - timedelta(days=days_back)).strftime("%d-%b-%Y")
        query = f'(SINCE "{since_date}")'

        status, data = mail.search(None, query)
        if status != "OK" or not data[0].strip():
            print(f"[INFO] No emails found in [{GMAIL_LABEL}] in the last {days_back} day(s).")
            mail.logout()
            return links

        ids = data[0].split()
        print(f"[INFO] Found {len(ids)} email(s) in label.")

        for e_id in reversed(ids):   # newest first
            if len(links) >= limit:
                break

            status, msg_data = mail.fetch(e_id, "(RFC822)")
            if status != "OK":
                continue

            msg = email.message_from_bytes(msg_data[0][1])
            body = _extract_body(msg)

            # Pull every http/https URL from the body
            raw_urls = re.findall(r'https?://[^\s<>"\']+', body)
            for url in raw_urls:
                url = url.rstrip('.,;)\'">')
                if _is_valid_job_url(url) and url not in links:
                    links.append(url)

        mail.logout()
        return links

    except Exception as exc:
        print(f"[ERROR] Email fetch failed: {exc}")
        return links


def _extract_body(msg) -> str:
    """Return the plain-text body of an email message."""
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    body += payload.decode(errors="ignore")
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            body = payload.decode(errors="ignore")
    return body


def _is_valid_job_url(url: str) -> bool:
    """Return False if the URL matches the blacklist."""
    lower = url.lower()
    return not any(bad in lower for bad in URL_BLACKLIST)
