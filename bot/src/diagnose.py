import os
from google import genai
from dotenv import load_dotenv

def diagnose():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[ERROR] GEMINI_API_KEY not found in .env")
        return

    print("--- Testing Connection with 2026 Models ---")
    try:
        client = genai.Client(api_key=api_key)
        
        # Test basic generation with the latest flash model
        print("Testing gemini-flash-latest...")
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents="Hello, identify yourself."
        )
        print(f"[SUCCESS] Response: {response.text[:50]}...")
        
    except Exception as e:
        print(f"[FAILED] Connection test failed: {str(e)}")

if __name__ == "__main__":
    diagnose()
