import imaplib
import email
import re
import os
from dotenv import load_dotenv

load_dotenv()

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

def get_recent_email_links(limit: int = 5) -> list:
    """
    Connects to Gmail, finds recent emails (from the last day), and extracts their links.
    """
    print("Connecting to Gmail to fetch links...")
    links = []
    if not EMAIL_USER or not EMAIL_PASS:
        print("EMAIL credentials missing in .env")
        return links
        
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_USER, EMAIL_PASS)
        # Targeting the specific label identified in diagnosis
        mail.select('"Google alert"')

        
        # Changed to Standard IMAP to avoid Google's X-GM-RAW label string encoding issues!
        import datetime
        since_date = (datetime.datetime.now() - datetime.timedelta(days=2)).strftime('%d-%b-%Y')
        query = f'(SINCE "{since_date}" FROM "googlealerts-noreply@google.com")'


        status, data = mail.search(None, query)
        if status != 'OK':
            print("Failed to search emails with FROM googlealerts.")
            return links
            
        ids = data[0].split()
        if not ids:
            print("No recent emails found in the last 1 day.")
            return links

        # Loop through the latest emails (reverse order to get newest first)
        for e_id in reversed(ids):
            if len(links) >= limit:
                break
                
            status, msg_data = mail.fetch(e_id, "(RFC822)")
            if status != 'OK':
                continue

            msg = email.message_from_bytes(msg_data[0][1])

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    if content_type == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body += payload.decode(errors='ignore')
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode(errors='ignore')

            # Extract links
            found_urls = re.findall(r'https?://[^\s<>"]+|www\.[^\s<>"]+', body)
            for url in found_urls:
                url_clean = url.rstrip('">][)')
                
                # [FILTER] STRICT FILTRATION (API SAVING)
                # Skip management links, social media, and known non-job paths
                blacklist = [
                    "google.com/alerts/", "schema.org", "w3.org", "facebook.com", "twitter.com",
                    "instagram.com", "youtube.com", "linkedin.com/sharing",
                    "/news/", "/insight/", "/video/", "/sports/", "/entertainment/",
                    "support.google.com", "manage-alerts"
                ]
                
                if any(b in url_clean.lower() for b in blacklist):
                    continue
                    
                if url_clean not in links:
                    links.append(url_clean)

                    
        return links
    except Exception as e:
        print(f"Error fetching emails: {e}")
        return links
