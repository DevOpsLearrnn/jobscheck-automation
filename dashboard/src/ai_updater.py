import os
from google import genai
from google.genai import types
from dotenv import load_dotenv
import json

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def get_updated_data(old_html, new_raw_text):
    """
    Uses Gemini to merge new information into an existing HTML structure.
    Returns a dict with 'html' and 'tags'.
    """
    prompt = f"""
You are an expert WordPress editor. I will provide you with the EXISTING HTML of a job post and NEW information.

YOUR GOAL:
1. Update the EXISTING HTML with the NEW information.
2. Keep 100% of the CSS styles, classes, and structure intact.
3. Update specific fields (Dates, Vacancy, Links).
4. NOTIFICATION PDF: Use direct .pdf links for the 'Notification' link if found.
5. Extract 10-15 relevant SEO Tags based on the new information and the job title.

FORMAT: You MUST return a JSON object with two keys:
- "html": The full updated HTML string.
- "tags": A list of 10-15 SEO tag strings.

EXISTING HTML:
{old_html}

NEW RAW INFORMATION:
{new_raw_text}
"""
    
    try:
        response = client.models.generate_content(
            model='gemini-flash-latest',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        
        data = json.loads(response.text.strip())
        return data
    except Exception as e:
        print(f"❌ AI Updating Error: {e}")
        return None
