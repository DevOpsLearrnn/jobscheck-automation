"""
shorts_gen.py
Creates an animated vertical GIF for YouTube Shorts/Instagram Reels.
- Uses PIL ONLY — Zero API calls, Zero impact on Gemini quota.
- Safety-wrapped: Any error will skip animation silently without crashing the bot.
- Output: shorts/[job_title].gif (1080x1920, ~30 frames, ~2-4s loop)
"""

import os
import re
import textwrap
from PIL import Image, ImageDraw, ImageFont

# ── CONFIG ─────────────────────────────────────────────────────────────────
SIZE          = (1080, 1920)   # Final output size (9:16 Shorts format)
FRAMES        = 30
FRAME_DELAY   = 70   # ms per frame → ~2s per loop

# Color Palette (matches JobsCheck style)
C_BG          = (12, 20, 69)       # Deep Navy Blue
C_BOX         = (22, 34, 100)      # Box Background
C_BORDER      = (255, 195, 0)      # Golden Yellow
C_LABEL       = (255, 195, 0)      # Label text
C_TEXT        = (255, 255, 255)    # White text
C_BRAND       = (126, 184, 255)    # Light Blue brand
C_SHINE       = (255, 255, 255)    # Shine overlay
C_LASTDATE_1  = (230, 150, 0)      # Last date pulse 1
C_LASTDATE_2  = (255, 210, 50)     # Last date pulse 2

FONT_PATH_BOLD    = "C:\\Windows\\Fonts\\arialbd.ttf"
FONT_PATH_REGULAR = "C:\\Windows\\Fonts\\arial.ttf"

OUTPUT_DIR = "shorts"


def _get_font(size, bold=True):
    try:
        return ImageFont.truetype(FONT_PATH_BOLD if bold else FONT_PATH_REGULAR, size)
    except:
        return ImageFont.load_default()


def _wrap(text, font, draw, max_width):
    """Wrap text to fit max_width pixels."""
    words = str(text).split()
    lines, line = [], []
    for word in words:
        test = " ".join(line + [word])
        if draw.textlength(test, font=font) <= max_width:
            line.append(word)
        else:
            if line:
                lines.append(" ".join(line))
            line = [word]
    if line:
        lines.append(" ".join(line))
    return lines


def _clean(val, default="N/A"):
    """Clean a raw value from job_data."""
    if not val or str(val).strip().lower() in ("not mentioned", "na", "n/a", ""):
        return default
    return re.sub(r"<[^>]+>", " ", str(val)).strip()[:80]


def _get_age_str(job_data):
    min_age = _clean(job_data.get('MINIMUM_AGE'), '').lower().replace(' years', '').replace(' yrs', '').strip()
    max_age = _clean(job_data.get('MAXIMUM_AGE'), '').lower().replace(' years', '').replace(' yrs', '').strip()
    
    if min_age and max_age:
        if min_age == max_age: return f"{min_age.title()} Yrs"
        return f"{min_age.title()}-{max_age.title()} Yrs"
    elif min_age: return f"Min {min_age.title()} Yrs"
    elif max_age: return f"Max {max_age.title()} Yrs"
    
    alt = _clean(job_data.get('AGE_LIMIT'), '')
    if alt: return alt
    return "See Notification"


def _draw_shine_overlay(draw, frame_idx, width, height):
    """Draw a diagonal shine beam that moves across the header area."""
    # Shine moves from left to right across 1000px over FRAMES
    x_start = -300 + int((width + 600) * frame_idx / FRAMES)
    shine_width = 180

    for i in range(shine_width):
        x = x_start + i
        # Triangle profile: max brightness in center
        alpha = int(255 * (1 - abs(i - shine_width // 2) / (shine_width // 2)) * 0.18)
        if x < 0 or x >= width:
            continue
        # Only shine on header area (top 350px)
        draw.line([(x, 0), (x, 350)], fill=(255, 255, 255, alpha))


def _pulse_color(frame_idx):
    """Oscillate between two colors for the Last Date banner."""
    t = frame_idx / FRAMES
    # Sine wave oscillation
    import math
    factor = (math.sin(t * 2 * math.pi) + 1) / 2
    r = int(C_LASTDATE_1[0] + (C_LASTDATE_2[0] - C_LASTDATE_1[0]) * factor)
    g = int(C_LASTDATE_1[1] + (C_LASTDATE_2[1] - C_LASTDATE_1[1]) * factor)
    b = int(C_LASTDATE_1[2] + (C_LASTDATE_2[2] - C_LASTDATE_1[2]) * factor)
    return (r, g, b)


def _draw_box(draw, x, y, w, h, label, value, label_font, value_font):
    """Draw a single info box with a label and value."""
    radius = 18
    # Box background
    draw.rounded_rectangle([x, y, x+w, y+h], radius=radius, fill=C_BOX, outline=C_BORDER, width=2)
    # Label badge
    badge_w = draw.textlength(label, font=label_font) + 22
    draw.rounded_rectangle([x+12, y-14, x+12+badge_w, y+16], radius=10, fill=C_BORDER)
    draw.text((x+12+badge_w//2, y+1), label, font=label_font, fill=C_BG, anchor="mm")
    # Value text with wrapping
    lines = _wrap(value, value_font, draw, w - 30)
    text_y = y + 28
    for line in lines[:3]:  # max 3 lines
        draw.text((x + w//2, text_y), line, font=value_font, fill=C_TEXT, anchor="mt")
        text_y += 32


def _draw_frame(job_data, frame_idx):
    """Draw a single animation frame and return as PIL Image."""
    img  = Image.new("RGB", SIZE, C_BG)
    draw = ImageDraw.Draw(img, "RGBA")

    W, H = SIZE

    # ── FONTS ─────────────────────────────────────────────────────────────
    f_org    = _get_font(52, bold=True)
    f_title  = _get_font(62, bold=True)
    f_brand  = _get_font(34, bold=False)
    f_label  = _get_font(28, bold=True)
    f_value  = _get_font(36, bold=False)
    f_apply  = _get_font(46, bold=True)
    f_date_l = _get_font(40, bold=True)
    f_date_v = _get_font(62, bold=True)

    # ── HEADER SECTION ────────────────────────────────────────────────────
    # Golden top border line
    draw.rectangle([0, 0, W, 8], fill=C_BORDER)

    org  = _clean(job_data.get("ORGANIZATION_BOARD"), "JobsCheck")
    org  = org[:40]
    draw.text((W//2, 55), org.upper(), font=f_org, fill=C_BORDER, anchor="mm")

    title = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "Sarkari Naukri 2026")
    title_lines = _wrap(title, f_title, draw, W - 80)
    ty = 110
    for line in title_lines[:3]:
        draw.text((W//2, ty), line, font=f_title, fill=C_TEXT, anchor="mm")
        ty += 65

    # Shine overlay on header (RGBA mode)
    _draw_shine_overlay(draw, frame_idx, W, H)

    # "APPLY NOW" button
    apply_y = ty + 20
    draw.rounded_rectangle([W//2 - 180, apply_y, W//2 + 180, apply_y + 60], radius=30, fill=C_BORDER)
    draw.text((W//2, apply_y + 30), "APPLY NOW", font=f_apply, fill=C_BG, anchor="mm")

    # ── INFO BOXES (2x4 grid) ─────────────────────────────────────────────
    gap   = 24
    col_w = (W - gap * 3) // 2
    row_h = 170
    box_x = [gap, gap + col_w + gap]
    box_data = [
        ("Post Name",   _clean(job_data.get("POST_NAME"),              "See Notification")),
        ("Total Post",  _clean(job_data.get("TOTAL_POST"),             "N/A")),
        ("Education",   _clean(job_data.get("EDUCATIONAL_QUALIFICATION"), "See Notification")),
        ("Salary",      _clean(job_data.get("PAY_SCALE") or job_data.get("SALARY_MIN"), "As per Norms")),
        ("Age Limit",   _get_age_str(job_data)),
        ("Fees",        _clean(job_data.get("GENERAL_FEE"),            "See Notification")),
        ("Selection",   _clean(job_data.get("MODE_OF_SELECTION"),      "See Notification")),
        ("Location",    _clean(job_data.get("JOB_LOCATION"),           "All India")),
    ]

    start_y = apply_y + 120
    for i, (label, value) in enumerate(box_data):
        col = i % 2
        row = i // 2
        bx = box_x[col]
        by = start_y + row * (row_h + gap)
        _draw_box(draw, bx, by, col_w, row_h, label, value, f_label, f_value)

    # ── LAST DATE BANNER ────────────────────────────────────────────────
    ld_y     = start_y + 4 * (row_h + gap) + 30
    pulse_bg = _pulse_color(frame_idx)
    draw.rounded_rectangle([gap, ld_y, W - gap, ld_y + 140], radius=30, fill=pulse_bg)
    draw.text((W//2, ld_y + 22), "LAST DATE:", font=f_date_l, fill=C_BG, anchor="mt")
    last_date = _clean(job_data.get("LAST_DATE"), "Check Official Site")
    draw.text((W//2, ld_y + 68), last_date, font=f_date_v, fill=C_BG, anchor="mt")

    # ── BRAND FOOTER (just below last date) ───────────────────────────
    footer_y = ld_y + 165
    draw.text((W//2, footer_y), "jobscheck.in", font=f_brand, fill=C_BRAND, anchor="mm")

    # Crop to content area and pad to 9:16 aspect ratio
    content_h = footer_y + 50
    target_h  = max(content_h, int(W * 16 / 9))

    # Extend canvas to 9:16 if content is shorter (center vertically)
    if target_h > content_h:
        full = Image.new("RGB", (W, target_h), C_BG)
        top_pad = (target_h - content_h) // 2
        full.paste(img.crop((0, 0, W, content_h)), (0, top_pad))
        # Redraw bottom border on extended canvas
        d2 = ImageDraw.Draw(full)
        d2.rectangle([0, target_h - 8, W, target_h], fill=C_BORDER)
        return full.convert("P", palette=Image.ADAPTIVE, colors=128)

    draw.rectangle([0, target_h - 8, W, target_h], fill=C_BORDER)
    return img.crop((0, 0, W, target_h)).convert("P", palette=Image.ADAPTIVE, colors=128)



PALETTES = [
    # Navy Blue / Gold (Current)
    {
        "C_BG": (12, 20, 69), "C_BOX": (22, 34, 100), "C_BORDER": (255, 195, 0),
        "C_LABEL": (255, 195, 0), "C_TEXT": (255, 255, 255), "C_BRAND": (126, 184, 255),
        "C_SHINE": (255, 255, 255), "C_LASTDATE_1": (230, 150, 0), "C_LASTDATE_2": (255, 210, 50)
    },
    # Crimson Red / Orange
    {
        "C_BG": (40, 5, 10), "C_BOX": (65, 15, 25), "C_BORDER": (255, 120, 120),
        "C_LABEL": (255, 120, 120), "C_TEXT": (255, 255, 255), "C_BRAND": (255, 180, 180),
        "C_SHINE": (255, 255, 255), "C_LASTDATE_1": (200, 30, 30), "C_LASTDATE_2": (255, 80, 80)
    },
    # Deep Forest Green
    {
        "C_BG": (5, 35, 20), "C_BOX": (15, 55, 35), "C_BORDER": (150, 255, 150),
        "C_LABEL": (150, 255, 150), "C_TEXT": (255, 255, 255), "C_BRAND": (180, 255, 180),
        "C_SHINE": (255, 255, 255), "C_LASTDATE_1": (20, 180, 50), "C_LASTDATE_2": (80, 255, 100)
    },
    # Purple Cyberpunk
    {
        "C_BG": (25, 10, 45), "C_BOX": (45, 20, 75), "C_BORDER": (200, 100, 255),
        "C_LABEL": (200, 100, 255), "C_TEXT": (255, 255, 255), "C_BRAND": (220, 150, 255),
        "C_SHINE": (255, 255, 255), "C_LASTDATE_1": (150, 50, 200), "C_LASTDATE_2": (220, 100, 255)
    },
    # Sleek Charcoal Black
    {
        "C_BG": (15, 15, 15), "C_BOX": (30, 30, 30), "C_BORDER": (255, 215, 0),
        "C_LABEL": (255, 215, 0), "C_TEXT": (255, 255, 255), "C_BRAND": (200, 200, 200),
        "C_SHINE": (255, 255, 255), "C_LASTDATE_1": (218, 165, 32), "C_LASTDATE_2": (255, 215, 0)
    }
]

def create_animated_short(job_data: dict) -> str:
    """
    Generate an animated GIF for a job post.
    Returns the path to the saved GIF, or empty string on failure.
    Completely safe — wrapped internally, never raises.
    """
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        
        # Apply Random Theme
        import random
        theme = random.choice(PALETTES)
        global C_BG, C_BOX, C_BORDER, C_LABEL, C_TEXT, C_BRAND, C_SHINE, C_LASTDATE_1, C_LASTDATE_2
        C_BG = theme["C_BG"]
        C_BOX = theme["C_BOX"]
        C_BORDER = theme["C_BORDER"]
        C_LABEL = theme["C_LABEL"]
        C_TEXT = theme["C_TEXT"]
        C_BRAND = theme["C_BRAND"]
        C_SHINE = theme["C_SHINE"]
        C_LASTDATE_1 = theme["C_LASTDATE_1"]
        C_LASTDATE_2 = theme["C_LASTDATE_2"]


        title = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "job")
        safe  = re.sub(r"[^a-zA-Z0-9\s-]", "", title)
        safe  = re.sub(r"\s+", "_", safe.strip())[:40]
        outpath = os.path.join(OUTPUT_DIR, f"JobsCheck_{safe}.gif")

        print(f"[SHORTS] Rendering {FRAMES} frames...")

        frames = [_draw_frame(job_data, i).convert("RGBA") for i in range(FRAMES)]

        # Convert to P-mode (palette) for small GIF size
        pal_frames = [f.convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]

        pal_frames[0].save(
            outpath,
            save_all=True,
            append_images=pal_frames[1:],
            loop=0,
            duration=FRAME_DELAY,
            optimize=True,
        )

        size_kb = os.path.getsize(outpath) // 1024
        print(f"[SHORTS] SAVED -> {outpath} ({size_kb} KB)")
        return outpath

    except Exception as e:
        print(f"[SHORTS] WARNING: Animation skipped (post is safe): {e}")
        return ""


# ── STANDALONE TEST ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    test_data = {
        "ORGANIZATION_BOARD": "Indian Navy",
        "JOB_TITLE": "Indian Navy Agniveer MR Musician Recruitment 2026: Apply for 300 Vacancies",
        "POST_NAME": "Agniveer MR Musician",
        "TOTAL_POST": "300",
        "EDUCATIONAL_QUALIFICATION": "10th Pass",
        "PAY_SCALE": "20000 - 40000",
        "SALARY_MIN": "20000",
        "AGE_AS_ON_DATE": "Born between 01 July 2004 - 31 Dec 2008",
        "GENERAL_FEE": "Rs. 60/- + 18% GST",
        "MODE_OF_SELECTION": "Written Test, Physical Fitness, Medical",
        "JOB_LOCATION": "All India",
        "LAST_DATE": "26 Apr 2026",
    }
    out = create_animated_short(test_data)
    if out:
        print(f"Test GIF created: {out}")
