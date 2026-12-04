import os
import json
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
from dotenv import load_dotenv

load_dotenv()

def ping_google_indexing(url: str):
    """
    Sends a URL_UPDATED notification to the Google Indexing API.
    """
    # The user needs to set the path to their service account key JSON file in .env
    key_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
    
    if not key_file or not os.path.exists(key_file):
        print(f"[INDEXING] Skipped indexing for {url}: GOOGLE_APPLICATION_CREDENTIALS not set or file not found.")
        return False
        
    try:
        # Load credentials
        credentials = Credentials.from_service_account_file(key_file, scopes=['https://www.googleapis.com/auth/indexing'])
        indexing_service = build('indexing', 'v3', credentials=credentials, cache_discovery=False)
        
        # Build the request payload
        batch = {
            'url': url,
            'type': 'URL_UPDATED'
        }
        
        # Execute the request
        response = indexing_service.urlNotifications().publish(body=batch).execute()
        print(f"[INDEXING] Successfully pinged Google Indexing API for {url}")
        print(f"[INDEXING] Response: {json.dumps(response, indent=2)}")
        return True
        
    except Exception as e:
        print(f"[INDEXING] Error pinging Google Indexing API: {e}")
        return False

if __name__ == '__main__':
    # Test execution
    import sys
    if len(sys.argv) > 1:
        ping_google_indexing(sys.argv[1])
    else:
        print("Usage: python google_indexer.py <url>")
