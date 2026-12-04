"""
ai_processor.py
Extracts structured job data from raw text using Gemini API.
Lessons Learned:
  - Use 2026-era model names: gemini-flash-latest, gemini-2.5-flash-lite
  - Do NOT let the AI generate schemas — build them in Python (100% accurate)
  - Double-brace {{ }} in f-strings to escape literal braces in AI prompts
  - SEO_TAGS may come back as a list or a string — handle both
  - RAW_FAQ_LIST must be a JSON array for dynamic FAQ Schema generation
"""
import os
import json
import time
import re
from google import genai
from google.genai import types
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

# Initialize multiple API keys from env (comma-separated)
api_keys_str = os.getenv("GEMINI_API_KEY", "")
api_keys = [k.strip() for k in api_keys_str.replace(";", ",").split(",") if k.strip()]
if not api_keys:
    print("[!] No valid GEMINI_API_KEY found.")

clients = [genai.Client(api_key=key) for key in api_keys]
current_client_index = 0

# ── Template variable keys ──────────────────────────────────────────────────
TEMPLATE_VARS = [
    "JOB_TITLE", "ORGANIZATION_BOARD", "RECRUITMENT_YEAR", "JOB_SUMMARY", "POST_NAME",
    "CANONICAL_URL", "RECRUITMENT_NAME", "TOTAL_POST", "JOB_CATEGORY", "JOB_TYPE",
    "JOB_LOCATION", "LAST_DATE", "ADVERTISEMENT_NO", "APPLICATION_MODE",
    "APPLY_START_DATE", "FEE_PAYMENT_LAST_DATE", "ADMIT_CARD_RELEASE_DATE",
    "EXAM_DATE", "RESULT_DATE", "APPLY_ONLINE_LINK", "CATEGORY_WISE_VACANCY_DETAILS",
    "GENERAL_FEE", "SC_FEE", "PH_PWD_FEE", "FEMALE_FEE", "EX_SERVICEMEN_FEE",
    "PAYMENT_MODE", "MINIMUM_AGE", "MAXIMUM_AGE", "AGE_AS_ON_DATE", "AGE_RELAXATION",
    "EDUCATIONAL_QUALIFICATION", "SALARY_MIN", "PAY_SCALE", "PAY_LEVEL", "GRADE_PAY",
    "OTHER_ALLOWANCES", "MODE_OF_SELECTION", "EXAM_PATTERN", "DOCUMENTS_REQUIRED",
    "HOW_TO_APPLY", "NOTIFICATION_PDF", "OFFICIAL_WEBSITE", "REGISTRATION_LINK",
    "ADMIT_CARD_LINK", "ANSWER_KEY_LINK", "RESULT_LINK", "MERIT_LIST_LINK",
    "FAQ_CONTENT", "PREPARATION_INSIGHT", "FAQ_SCHEMA", "JOBPOSTING_SCHEMA", "SEO_TAGS",
    "COMPANY_NAME", "EXPERIENCE", "SALARY", "WORK_MODE", "OPENINGS", "JOB_DESCRIPTION",
    "RESPONSIBILITIES_LIST", "REQUIREMENTS_LIST", "SKILLS_LIST", "ABOUT_COMPANY", "IS_PRIVATE",
    "POST_TYPE", "IS_GULF", "GULF_BANNER_HTML", "GULF_DISCLAIMER_HTML", "SOURCE_CREDIT", "COMPANY_LOGO_URL"
]

MODELS = ["gemini-flash-latest", "gemini-2.5-flash-lite", "gemini-pro-latest"]


# ── Schema builders (Python-generated = 100% accurate) ─────────────────────

def _build_jobposting_schema(data: dict) -> str:
    """Build a complete Google-optimized JobPosting JSON-LD."""
    try:
        schema = {
            "@context": "https://schema.org/",
            "@type":    "JobPosting",
            "title":    data.get("JOB_TITLE", "Government Job 2026"),
            "description": data.get("JOB_SUMMARY", ""),
            "datePosted":  datetime.now().strftime("%Y-%m-%d"),
            "validThrough": (lambda d: (re.search(r'(\d{4})-(\d{2})-(\d{2})', str(d)) or (lambda m: f"{m.group(3)}-{m.group(2).zfill(2)}-{m.group(1).zfill(2)}" if m else "")(re.search(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})', str(d))))(data.get("LAST_DATE", ""))),
            "employmentType": "FULL_TIME",
            "directApply": True,
            "hiringOrganization": {
                "@type":  "Organization",
                "name":   data.get("ORGANIZATION_BOARD", "Government of India"),
                "sameAs": data.get("OFFICIAL_WEBSITE", "https://jobscheck.in"),
            },
            "jobLocation": {
                "@type": "Place",
                "address": {
                    "@type":          "PostalAddress",
                    "addressLocality": data.get("JOB_LOCATION", "India"),
                    "addressCountry":  "IN",
                },
            },
            "applicantLocationRequirements": {
                "@type": "Country",
                "name":  "India",
            },
            "baseSalary": {
                "@type":    "MonetaryAmount",
                "currency": "INR",
                "value": {
                    "@type":    "QuantitativeValue",
                    "value":    data.get("SALARY_MIN", "As per Norms"),
                    "unitText": "MONTH",
                },
            },
            "qualifications":   data.get("EDUCATIONAL_QUALIFICATION", ""),
            "responsibilities": data.get("MODE_OF_SELECTION", ""),
        }
        json_data = json.dumps(schema, ensure_ascii=False)
        return f'<script type="application/ld+json">\n{json_data}\n</script>'
    except Exception:
        return "{}"


def _build_faq_schema(faq_list: list) -> str:
    """Build a dynamic FAQPage JSON-LD from all extracted FAQs."""
    try:
        if not faq_list or not isinstance(faq_list, list):
            return "{}"
        entities = []
        for item in faq_list:
            if isinstance(item, dict) and "question" in item and "answer" in item:
                entities.append({
                    "@type": "Question",
                    "name":  item["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text":  item["answer"],
                    },
                })
        if not entities:
            return "{}"
        schema = {
            "@context":   "https://schema.org",
            "@type":      "FAQPage",
            "mainEntity": entities,
        }
        json_data = json.dumps(schema, ensure_ascii=False)
        return f'<script type="application/ld+json">\n{json_data}\n</script>'
    except Exception:
        return "{}"


def _faq_list_to_html(faq_list: list) -> str:
    """Convert structured FAQ list to styled HTML."""
    html = ""
    for item in faq_list:
        if isinstance(item, dict) and "question" in item:
            q = item.get("question", "")
            a = item.get("answer", "")
            html += (
                f"<div class='faq-item'>"
                f"<div class='faq-q'><b>Q: {q}</b></div>"
                f"<div class='faq-a'>A: {a}</div>"
                f"</div>"
            )
    return html


# ── AI Extraction ───────────────────────────────────────────────────────────

def extract_job_data(text: str, source_url: str) -> dict:
    """
    Sends `text` to Gemini and returns a dict of all TEMPLATE_VARS.
    Schemas are built in Python after extraction for 100% accuracy.
    Handles retry with backup models on quota (429) or other errors.
    """
    keys_str = ", ".join(TEMPLATE_VARS)

    # NOTE: Use {{ and }} to escape literal braces inside an f-string
    prompt = f"""
You are an expert Data Extractor and SEO specialist for Indian Govt Jobs. Extract details into JSON.

LANGUAGE / TRANSLATION RULE (CRITICAL):
- The scraped content might be in Arabic or another non-English language (especially for Middle East / Gulf jobs).
- You MUST translate all extracted values, job titles, summaries, requirements, qualifications, descriptions, and FAQs into clear, professional English.
- The final JSON output values MUST be entirely in English.

FORMATTING RULES (CRITICAL):
1. `JOB_TITLE`: Format exactly as "[Org] [Post] Recruitment 2026: Apply Online for [Total] Vacancies". If total vacancies are unknown, not mentioned, or if it is an exam, format it simply as "[Org] [Post] Recruitment 2026: Apply Online". NEVER write "Not Mentioned Vacancies".
2. `JOB_SUMMARY`: MUST ALWAYS be an HTML `<ul>` list of 10-12 detailed, professional bullet points. Include key details like post name, eligibility, and benefits for better SEO ranking.
3. `PREPARATION_INSIGHT`: 500+ words. Use <h3> for sub-topics (Syllabus, Exam Pattern, Preparation Tips), <p> for text, and <ul>/<li> for points. NEVER write as a single plain paragraph.
4. `RAW_FAQ_LIST`: A JSON array of 5-8 objects with "question" and "answer" keys.
5. `HOW_TO_APPLY`: <ol><li> numbered steps.
6. `EDUCATIONAL_QUALIFICATION`: <ul><li> bullet points.
7. `DOCUMENTS_REQUIRED`: <ul><li> bullet points.
8. `CATEGORY_WISE_VACANCY_DETAILS`: HTML <table class="vac-table"> with <thead> and <tbody>. Columns: Category, Vacancy.
9. `MODE_OF_SELECTION`: Use <h3> for each stage (e.g., Phase I: CBT, Phase II: PET) and <ul><li> for details.
10. `EXAM_PATTERN`: Must be an HTML <table> or structured <h3> with <ul> lists.

JOB TYPE LOGIC:
- If Private/International/Gulf, set `IS_PRIVATE` to "True". Use PRIVATE RULES.
- OTHERWISE, use GOVT RULES.

GOVT RULES:
- Standard extraction for Fees, Dates, Education.
- `POST_TYPE`: [RECRUITMENT, RESULT, ADMIT_CARD, EXAM_DATE, ANSWER_KEY].
- If it's an Eligibility Test (like UPTET), mention "Eligibility Test" in Vacancy.

PRIVATE & GULF RULES:
- `IS_GULF`: "True" if location is Middle-East/Gulf.
- `SKILLS_LIST`, `RESPONSIBILITIES_LIST`, `REQUIREMENTS_LIST`: HTML <ul><li> lists.
- `JOB_DESCRIPTION`: 500+ words with <ul> usage.

11. `SEO_TAGS`: A comma-separated string of 10-15 highly relevant SEO keywords (e.g., job name, org, apply online, sarkari result, 2026, location).

Keys: {keys_str}, RAW_FAQ_LIST

SOURCE URL: {source_url}

CONTENT:
{text}
"""

    model_names = ['gemini-flash-latest', 'gemini-2.5-flash-lite', 'gemini-pro-latest']
    global current_client_index
    
    for m_name in model_names:
        key_retries = 0
        response = None
        
        while key_retries < len(clients):
            active_client = clients[current_client_index]
            try:
                print(f"[AI] Calling {m_name} for SEO Data (Key Index: {current_client_index})...")
                response = active_client.models.generate_content(
                    model=m_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        temperature=0.2,
                        response_mime_type="application/json"
                    )
                )
                break # Success! Break out of key-retry loop
            except Exception as e:
                err_str = str(e).lower()
                if "429" in err_str or "quota" in err_str or "exhausted" in err_str or "limit" in err_str:
                    print(f"[!] Quota hit for key {current_client_index}. Switching to next key...")
                    current_client_index = (current_client_index + 1) % len(clients)
                    key_retries += 1
                else:
                    print(f"[!] Non-quota error on {m_name}: {e}")
                    break # Break out of key-retry loop and try next model
        
        if not response:
            continue # Try next model
            
        try:
            data = json.loads(response.text.strip())

            # ── Post-process: build schemas in Python ──────────────────
            faq_list = data.get("RAW_FAQ_LIST", [])
            if not isinstance(faq_list, list):
                faq_list = []

            data["FAQ_SCHEMA"]        = _build_faq_schema(faq_list)
            data["JOBPOSTING_SCHEMA"] = _build_jobposting_schema(data)

            # ALWAYS rebuild FAQ_CONTENT from RAW_FAQ_LIST in Python
            # (don't trust the AI's raw FAQ_CONTENT — it may be plain text)
            if faq_list:
                data["FAQ_CONTENT"] = _faq_list_to_html(faq_list)
            elif not data.get("FAQ_CONTENT") or data["FAQ_CONTENT"] == "Not Mentioned":
                data["FAQ_CONTENT"] = ""


            # Normalise SEO_TAGS – can come back as list or comma-string
            tags_raw = data.get("SEO_TAGS", "")
            if isinstance(tags_raw, list):
                data["SEO_TAGS"] = ", ".join(str(t).strip() for t in tags_raw)
            elif not tags_raw or tags_raw == "Not Mentioned":
                data["SEO_TAGS"] = f"{data.get('ORGANIZATION_BOARD', '')}, {data.get('POST_NAME', '')}, JobsCheck, Govt Jobs 2026"

            # ── Default Gulf / Credit variables ──
            if str(data.get("IS_GULF", "False")).lower() == "true":
                data["GULF_BANNER_HTML"] = """
                <div style='background:#0d47a1;color:#fff;padding:15px;text-align:center;border-radius:8px;margin-bottom:20px;'>
                    <h2 style='margin:0;'>🌍 Gulf & Middle-East Opportunities</h2>
                    <p style='margin:5px 0 0 0;'>Verified International Job Listing for 2026</p>
                </div>
                """
                data["GULF_DISCLAIMER_HTML"] = """
                <div style='margin-top:15px;padding:10px;border:1px dashed #d32f2f;background:#fff5f5;font-size:12px;'>
                    <strong>Gulf Job Alert:</strong> Please verify visa and work permit requirements directly with the employer. 
                    Be cautious of recruitment agencies asking for "Visa Processing Fees."
                </div>
                """
            else:
                data["GULF_BANNER_HTML"] = ""
                data["GULF_DISCLAIMER_HTML"] = ""

            data["SOURCE_CREDIT"] = ""

            # Filter 2026 in extracted year
            year = str(data.get("RECRUITMENT_YEAR", ""))
            if year and year != "Not Mentioned" and year != "2026":
                print(f"[SKIP] Extracted year is {year}, not 2026. Skipping.")
                return {}

            return data

        except Exception as exc:
            err = str(exc).lower()
            if "429" in err or "quota" in err:
                print(f"[!] {model_name} hit Rate Limit.")
                if model_name == MODELS[-1]: # If LAST model fails
                    return {"RATE_LIMIT": True}
            print(f"[!] {model_name} failed: {err[:120]}")
            if "429" in err or "quota" in err:
                print("[!] Rate limit hit - waiting 25s...")
                time.sleep(25)
            continue

    print("[ERROR] All AI models failed.")
    return {}
