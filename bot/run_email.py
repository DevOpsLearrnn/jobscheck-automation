import socket

# Force IPv4 socket resolution to avoid GitHub Runner IPv6 routing issues
try:
    _old_getaddrinfo = socket.getaddrinfo
    def _new_getaddrinfo(*args, **kwargs):
        return [r for r in _old_getaddrinfo(*args, **kwargs) if r[0] == socket.AF_INET]
    socket.getaddrinfo = _new_getaddrinfo
except Exception:
    pass

from main import process_links
from src.email_reader import get_recent_email_links
import os
import traceback

def run_email_automation():
    try:
        print("Starting JobsCheck Gmail Automation...")
        
        # Fetch recent email links (last 48 hours)
        links = get_recent_email_links(limit=5)
        
        if not links:
            print("[X] No fresh job emails found in the last 48 hours.")
        else:
            print(f"Found {len(links)} potential links from Gmail.")
            process_links(links)
            
    except Exception as e:
        print(f"\n[CRITICAL ERROR] The script crashed:")
        print(traceback.format_exc())
    finally:
        print("\nAutomation finished.")

if __name__ == "__main__":
    run_email_automation()
