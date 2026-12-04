import os
import json
import time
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

TEMPLATE_VARIABLES = [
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
    "ADMIT_CARD_LINK", "ANSWER_KEY_LINK", "RESULT_LINK", "MERIT_LIST_LINK", "SYLLABUS_LINK",
    "FAQ_CONTENT", "PREPARATION_INSIGHT", "FAQ_SCHEMA", "JOBPOSTING_SCHEMA", "SEO_TAGS",
    "COMPANY_NAME", "EXPERIENCE", "SALARY", "WORK_MODE", "OPENINGS", "JOB_DESCRIPTION",
    "RESPONSIBILITIES_LIST", "REQUIREMENTS_LIST", "SKILLS_LIST", "ABOUT_COMPANY", "IS_PRIVATE",
    "POST_TYPE", "IS_GULF", "GULF_BANNER_HTML", "GULF_DISCLAIMER_HTML", "SOURCE_CREDIT", "COMPANY_LOGO_URL"
]

def generate_job_posting_schema(data: dict, source_url: str) -> str:
    """Constructs a perfectly optimized Google JobPosting JSON-LD."""
    try:
        now_iso = datetime.now().strftime('%Y-%m-%d')
        
        # Sterilize and validate date for Google Schema (Must be ISO YYYY-MM-DD or similar)
        raw_last_date = str(data.get("LAST_DATE", "Not Mentioned"))
        import re
        date_match = re.search(r'(\d{4})-(\d{2})-(\d{2})', raw_last_date)
        if date_match:
            valid_through = date_match.group(0)
        else:
            # Fallback for DD/MM/YYYY
            match2 = re.search(r'(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})', raw_last_date)
            if match2:
                d, m, y = match2.groups()
                valid_through = f"{y}-{m.zfill(2)}-{d.zfill(2)}"
            else:
                from datetime import timedelta
                valid_through = (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d') # Default 1 month
        salary_min = data.get("SALARY_MIN", "0")
        
        schema = {
            "@context": "https://schema.org/",
            "@type": "JobPosting",
            "title": data.get("JOB_TITLE", "Not Mentioned"),
            "description": data.get("JOB_SUMMARY", "Not Mentioned"),
            "datePosted": now_iso,
            "validThrough": valid_through,
            "hiringOrganization": {
                "@type": "Organization",
                "name": data.get("ORGANIZATION_BOARD", "JobsCheck"),
                "sameAs": data.get("OFFICIAL_WEBSITE", "https://jobscheck.in")
            },
            "jobLocation": {
                "@type": "Place",
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": data.get("JOB_LOCATION", "Across India"),
                    "addressRegion": data.get("JOB_LOCATION", "Across India"),
                    "addressCountry": "IN"
                }
            },
            "applicantLocationRequirements": {
                "@type": "Country",
                "name": "India"
            },
            "employmentType": "FULL_TIME",
            "directApply": True,
            "qualifications": data.get("EDUCATIONAL_QUALIFICATION", "Not Mentioned"),
            "responsibilities": data.get("MODE_OF_SELECTION", "Not Mentioned")
        }

        # Handle Telecommute properly (Google only accepts TELECOMMUTE, doesn't accept "On-site")
        if "Online" in data.get("APPLICATION_MODE", "") or "Remote" in data.get("WORK_MODE", ""):
            schema["jobLocationType"] = "TELECOMMUTE"

        # Handle Salary properly (Google requires strict numbers or minValue/maxValue)
        import re
        sal_digits = re.findall(r'\d+', str(salary_min))
        if sal_digits and len(sal_digits) >= 1:
            schema["baseSalary"] = {
                "@type": "MonetaryAmount",
                "currency": "INR",
                "value": {
                    "@type": "QuantitativeValue",
                    "value": int(sal_digits[0]),
                    "unitText": "MONTH"
                }
            }

        json_data = json.dumps(schema, ensure_ascii=False)
        return f'<script type="application/ld+json">\n{json_data}\n</script>'
    except:
        return ""

def generate_faq_schema(faq_list: list) -> str:
    """Constructs a Dynamic FAQPage JSON-LD matching the textual FAQs."""
    try:
        if not faq_list or faq_list == "Not Mentioned":
            return "{}"
            
        main_entity = []
        for item in faq_list:
            if isinstance(item, dict) and "question" in item and "answer" in item:
                main_entity.append({
                    "@type": "Question",
                    "name": item["question"],
                    "acceptedAnswer": {
                        "@type": "Answer",
                        "text": item["answer"]
                    }
                })
        
        schema = {
            "@context": "https://schema.org",
            "@type": "FAQPage",
            "mainEntity": main_entity
        }
        json_data = json.dumps(schema, ensure_ascii=False)
        return f'<script type="application/ld+json">\n{json_data}\n</script>'
    except:
        return ""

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

def ai_extract_job_data(scraped_text: str, source_url: str) -> dict:
    prompt = f"""
You are an expert Data Extractor and SEO specialist for Indian Govt Jobs. Extract details into JSON.

LANGUAGE / TRANSLATION RULE (CRITICAL):
- The scraped content might be in Arabic or another non-English language (especially for Middle East / Gulf jobs).
- You MUST translate all extracted values, job titles, summaries, requirements, qualifications, descriptions, and FAQs into clear, professional English.
- The final JSON output values MUST be entirely in English.

DETERMINE JOB TYPE FIRST:
- If Private/International/Gulf, set `IS_PRIVATE` to "True". Use PRIVATE RULES.
- Otherwise, use GOVT RULES.

FORMATTING RULES (CRITICAL):
1. `JOB_TITLE`: Use the appropriate format depending on `POST_TYPE`:
- If `POST_TYPE` is `RECRUITMENT` (or if it is a general job post): Format exactly as "[Org] [Post] Recruitment 2026: Apply Online for [Total] Vacancies". If total vacancies are unknown, format as "[Org] [Post] Recruitment 2026: Apply Online".
- If `POST_TYPE` is `RESULT`: Format exactly as "[Org] [Post] Result 2026: Declared/Released/Out" or "[Org] [Post] Result 2026: Update".
- If `POST_TYPE` is `ADMIT_CARD`: Format exactly as "[Org] [Post] Admit Card 2026: Released/Download Link" or "[Org] [Post] Exam Date 2026: Announced".
- If `POST_TYPE` is `ANSWER_KEY`: Format exactly as "[Org] [Post] Answer Key 2026: Out/Released".
- If `POST_TYPE` is `SYLLABUS`: Format exactly as "[Org] [Post] Syllabus 2026: Download PDF".
2. `JOB_SUMMARY`: MUST ALWAYS be an HTML `<ul>` list of 10-12 detailed, professional bullet points. Include key details like post name, eligibility, and benefits for better SEO ranking.
3. `PREPARATION_INSIGHT`: 500+ words. Use <h3> for sub-topics (Syllabus, Exam Pattern, Preparation Tips), <p> for text, and <ul>/<li> for points. NEVER write as a single plain paragraph.
4. `RAW_FAQ_LIST`: A JSON array of 5-8 objects with "question" and "answer" keys.
5. `HOW_TO_APPLY`: <ol><li> numbered steps.
6. `EDUCATIONAL_QUALIFICATION`: <ul><li> bullet points.
7. `DOCUMENTS_REQUIRED`: <ul><li> bullet points.
8. `CATEGORY_WISE_VACANCY_DETAILS`: HTML <table class="vac-table"> with <thead> and <tbody>. Columns: Category, Vacancy.
9. `MODE_OF_SELECTION`: Use <h3> for each stage (e.g., Phase I: CBT, Phase II: PET) and <ul><li> for details.
10. `EXAM_PATTERN`: Must be an HTML <table> or structured <h3> with <ul> lists.
11. `APPLY_ONLINE_LINK`: If the content begins with "DIRECT_APPLY_URL: [URL]", you MUST extract that exact URL as the value for the `APPLY_ONLINE_LINK` key. Otherwise, extract the direct application or Workday link from the text.
12. IMPORTANT LINKS: Actively search for and accurately extract the exact URLs for `ADMIT_CARD_LINK`, `RESULT_LINK`, `ANSWER_KEY_LINK`, `SYLLABUS_LINK`, and `NOTIFICATION_PDF` from the text if available.
13. `SEO_TAGS`: MUST be a comma-separated string of 15-20 highly searched, viral SEO keywords/hashtags for 2026. Explicitly include "Sarkari Result", "Apply Online", "Sarkari Naukri 2026", "Latest Govt Jobs 2026", "FreeJobAlert", and trending hashtags. Make them aggressive for maximum SEO reach.
GOVT RULES:
- `POST_TYPE`: [RECRUITMENT, RESULT, ADMIT_CARD, EXAM_DATE, ANSWER_KEY, SYLLABUS].
- Standard extraction for Fees, Dates, Education.

PRIVATE & GULF RULES:
- `IS_GULF`: "True" if location is Middle-East/Gulf.
- `SKILLS_LIST`, `RESPONSIBILITIES_LIST`, `REQUIREMENTS_LIST`: HTML <ul><li> lists.
- `JOB_DESCRIPTION`: (Replaces summary) 500+ words with <ul> usage.

Keys: {', '.join(TEMPLATE_VARIABLES)} + RAW_FAQ_LIST

CONTENT:
{scraped_text}
"""

    # Models ordered by free-tier quota size (latest lite versions first)
    model_names = [
        'gemini-3.5-flash-lite',
        'gemini-2.5-flash-lite',
        'gemini-3.5-flash',
        'gemini-2.5-flash',
        'gemini-2.0-flash-lite-preview-02-05',
        'gemini-2.0-flash',
    ]
    global current_client_index

    for m_name in model_names:
        key_retries = 0
        response = None
        daily_exhausted_keys = set()  # Track keys with DAILY quota gone for this model

        while key_retries < len(clients):
            # Skip keys already known to have daily quota exhausted for this model
            if current_client_index in daily_exhausted_keys:
                current_client_index = (current_client_index + 1) % len(clients)
                key_retries += 1
                continue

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
                break  # Success!
            except Exception as e:
                err_str = str(e).lower()
                err_str_orig = str(e)

                if "404" in err_str or "not_found" in err_str or "no longer available" in err_str:
                    # Model is deprecated — skip this model entirely
                    print(f"[!] Model {m_name} is deprecated/unavailable (404). Skipping model.")
                    key_retries = len(clients)  # Force exit key loop
                    break

                is_daily_quota = "perday" in err_str.replace("_", "") or "per_day" in err_str or "GenerateRequestsPerDay" in err_str_orig
                is_quota_error = any(x in err_str for x in ["429", "quota", "exhausted", "resource_exhausted"])
                is_server_error = any(x in err_str for x in ["503", "unavailable", "500", "overloaded"])

                if is_quota_error:
                    if is_daily_quota:
                        print(f"[!] Key {current_client_index} DAILY quota gone for {m_name}. Marking and trying next key...")
                        daily_exhausted_keys.add(current_client_index)
                    else:
                        print(f"[!] Key {current_client_index} rate-limited on {m_name} (per-min). Trying next key...")
                    current_client_index = (current_client_index + 1) % len(clients)
                    key_retries += 1
                elif is_server_error:
                    print(f"[!] Server error on {m_name} key {current_client_index}. Trying next key...")
                    current_client_index = (current_client_index + 1) % len(clients)
                    key_retries += 1
                else:
                    print(f"[!] Unexpected error on {m_name}: {e}")
                    break  # Unknown error — try next model

            # If ALL keys have daily quota exhausted for this model, skip to next model
            if len(daily_exhausted_keys) >= len(clients):
                print(f"[!] All keys daily-exhausted for {m_name}. Moving to next model...")
                break

        if not response:
            continue  # Try next model
            
        try:
            data = json.loads(response.text.strip())
            
            if isinstance(data, list) and len(data) > 0:
                data = data[0]
            
            if not isinstance(data, dict):
                print(f"[!] {m_name} returned invalid format: {type(data)}")
                continue

            # GENERATE SCHEMAS IN CODE
            data["JOBPOSTING_SCHEMA"] = generate_job_posting_schema(data, source_url)
            
            faq_list = data.get("RAW_FAQ_LIST", [])
            if not isinstance(faq_list, list): faq_list = []
            
            data["FAQ_SCHEMA"] = generate_faq_schema(faq_list)
            
            # ALWAYS rebuild FAQ_CONTENT from RAW_FAQ_LIST for consistency
            if faq_list:
                data["FAQ_CONTENT"] = _faq_list_to_html(faq_list)
            elif not data.get("FAQ_CONTENT") or data["FAQ_CONTENT"] == "Not Mentioned":
                data["FAQ_CONTENT"] = ""

            # POPULATE GULF EXTRAS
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

            # ── Normalise & GUARANTEE SEO_TAGS ──────────────────────────
            tags_raw = data.get("SEO_TAGS", "")
            ai_tags  = []
            if isinstance(tags_raw, list):
                ai_tags = [str(t).strip() for t in tags_raw if str(t).strip()]
            elif isinstance(tags_raw, str) and tags_raw and tags_raw not in ("Not Mentioned", ""):
                ai_tags = [t.strip() for t in tags_raw.split(",") if t.strip()]

            # Always generate guaranteed base tags from structured data
            org   = str(data.get("ORGANIZATION_BOARD") or data.get("COMPANY_NAME") or "").strip()
            loc   = str(data.get("JOB_LOCATION") or "").strip()
            post  = str(data.get("POST_NAME") or "").strip()
            ptype = str(data.get("POST_TYPE") or "RECRUITMENT").strip()
            yr    = str(data.get("RECRUITMENT_YEAR") or "2026").strip()
            title = str(data.get("JOB_TITLE") or "").strip()
            is_gulf_tag = str(data.get("IS_GULF", "False")).lower() == "true"
            is_priv_tag = str(data.get("IS_PRIVATE", "False")).lower() == "true"

            auto_tags = []
            if org and org.lower() not in ("not mentioned", ""):
                auto_tags.append(f"{org} Recruitment {yr}")
                auto_tags.append(f"{org} Jobs {yr}")
            if post and post.lower() not in ("not mentioned", ""):
                auto_tags.append(f"{post} Vacancy {yr}")
            if loc and loc.lower() not in ("not mentioned", "across india", ""):
                auto_tags.append(f"Jobs in {loc}")
                if is_gulf_tag:
                    auto_tags.append(f"{loc} Jobs for Indians")
            if is_gulf_tag:
                auto_tags.extend([
                    "Gulf Jobs 2026", "Middle East Jobs", "Overseas Jobs India",
                    "Gulf Job Vacancy", "Jobs Abroad India"
                ])
            elif is_priv_tag:
                auto_tags.extend([
                    f"Private Jobs {yr}", "Private Sector Hiring",
                    "Latest Private Jobs India"
                ])
            else:  # Govt job
                auto_tags.extend([
                    f"Govt Jobs {yr}", "Sarkari Naukri", "Government Jobs India"
                ])
            if ptype == "RESULT":
                auto_tags.append(f"{org} Result {yr}")
            elif ptype == "ADMIT_CARD":
                auto_tags.append(f"{org} Admit Card {yr}")
            auto_tags.append("JobsCheck")
            auto_tags.append("Latest Jobs 2026")

            # Merge AI tags first (they are more specific), then fill with auto_tags
            merged = list(dict.fromkeys(ai_tags + auto_tags))  # deduplicate preserving order
            data["SEO_TAGS"] = ", ".join(merged[:12])  # max 12 tags

            return data

        except Exception as e:
            err_msg = str(e).lower()
            if "429" in err_msg or "quota" in err_msg:
                print(f"[!] {m_name} hit Rate Limit.")
                if m_name == model_names[-1]: # If LAST model fails
                    return {"RATE_LIMIT": True}
            print(f"[!] {m_name} failed: {str(e)[:100]}")
            continue
    return {}

def format_as_html_list(value) -> str:
    """Formats list-type values (python list or JSON string representation) to HTML list."""
    if value is None:
        return ""
    if value == "":
        return ""
        
    # If it is a string representation of a JSON list, try to parse it
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith('[') and stripped.endswith(']'):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, list):
                    value = parsed
            except Exception:
                pass

    if isinstance(value, list):
        if not value:
            return ""
        items = []
        for item in value:
            item_str = str(item).strip()
            # Clean leading bullet characters if present
            if item_str.startswith(('-', '*', '•')):
                item_str = item_str.lstrip('-*• ').strip()
            if item_str:
                items.append(f"<li>{item_str}</li>")
        if items:
            return "<ul>" + "".join(items) + "</ul>"
        return ""
        
    return value

def generate_html_from_template(job_data: dict, template_path: str = None) -> str:
    try:
        # SELECT TEMPLATE
        status_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true"
        
        # Force absolute path relative to project root
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        if not template_path:
            status_gulf = str(job_data.get("IS_GULF", "False")).lower() == "true"
            if status_gulf:
                t_name = "gulf_template.html"
            elif status_private:
                t_name = "private_template.html"
            else:
                t_name = "template.html"
            template_path = os.path.join(project_root, t_name)
            
        if not os.path.exists(template_path):
            template_path = os.path.join(project_root, "template.html") # Fallback

        with open(template_path, "r", encoding="utf-8") as f:
            html = f.read()

        # PERFORM SUBSTITUTION
        for key in TEMPLATE_VARIABLES:
            value = job_data.get(key, "Not Mentioned")
            
            # Format list-type values (python list or JSON string representation) to HTML list
            value = format_as_html_list(value)

            # Normalise non-string values
            if not isinstance(value, str):
                import json
                value = json.dumps(value, ensure_ascii=False)

            # Safety: newline to <br> for plain text
            if "<" not in str(value) and ">" not in str(value) and value not in ("Not Mentioned", ""):
                value = str(value).replace("\n\n", "</p><p>").replace("\n", "<br>")
                if "</p><p>" in value:
                    value = f"<p>{value}</p>"

            html = html.replace(f"{{{{{key}}}}}", str(value))

        # Fix dead links
        html = html.replace('href="Not Mentioned"', 'href="javascript:void(0)"')

        import re
        style_pattern = re.compile(r'(<style[^>]*>)(.*?)(</style>)', re.DOTALL)
        def minify_style(match):
            return match.group(1) + re.sub(r'\s+', ' ', match.group(2)) + match.group(3)
            
        html = style_pattern.sub(minify_style, html)
        return f"<!-- wp:html -->\n{html}\n<!-- /wp:html -->"
    except Exception as e:
        print(f"Error: {e}")
        return ""
