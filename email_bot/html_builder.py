"""
html_builder.py
Reads the HTML template and substitutes all {{VARIABLE}} placeholders
with the AI-extracted values.
Lessons Learned:
  - Always handle both str and non-str values (lists, dicts from AI)
  - Apply newline -> <br> safety filter ONLY for plain-text fields
  - Minify the <style> block to keep WordPress happy
"""
import json
import re
import os

from ai_processor import TEMPLATE_VARS


def build_html(job_data: dict, template_path: str = None) -> str:
    """
    Returns the fully rendered HTML string (wrapped in wp:html block)
    or an empty string on failure.
    """
    try:
        # SELECT TEMPLATE
        status_private = str(job_data.get("IS_PRIVATE", "False")).lower() == "true"
        if not template_path:
            template_path = "private_template.html" if status_private else "template.html"
            
        print(f"[HTML] Using template: {template_path}")

        if not os.path.exists(template_path):
            print(f"[ERROR] Template not found: {template_path}")
            return ""

        with open(template_path, "r", encoding="utf-8") as f:
            html = f.read()

        for key in TEMPLATE_VARS:
            value = job_data.get(key, "Not Mentioned")

            # Normalise non-string values (lists, dicts, numbers)
            if not isinstance(value, str):
                value = json.dumps(value, ensure_ascii=False)

            # Safety: if the AI returned plain text (no HTML tags),
            # convert newlines to <br> so they show as line breaks
            if "<" not in value and ">" not in value and value not in ("Not Mentioned", ""):
                value = value.replace("\n\n", "</p><p>").replace("\n", "<br>")
                if "</p><p>" in value:
                    value = f"<p>{value}</p>"

            html = html.replace(f"{{{{{key}}}}}", value)

        # Fix dead links (href="Not Mentioned")
        html = html.replace(
            'href="Not Mentioned"',
            'href="javascript:void(0)" style="opacity:0.5;pointer-events:none;" title="Coming Soon"',
        )

        # Minify <style> blocks (strip newlines) to prevent WordPress garbling CSS
        style_re = re.compile(r'(<style[^>]*>)(.*?)(</style>)', re.DOTALL)
        def _minify(m):
            return m.group(1) + re.sub(r'\s+', ' ', m.group(2)) + m.group(3)
        html = style_re.sub(_minify, html)

        return f"<!-- wp:html -->\n{html}\n<!-- /wp:html -->"

    except Exception as exc:
        print(f"[ERROR] HTML build failed: {exc}")
        return ""
