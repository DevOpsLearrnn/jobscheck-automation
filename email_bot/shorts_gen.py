"""
shorts_gen.py  —  ELITE ANIMATED JOB CARD
Creates a vertical animated GIF for YouTube Shorts / Instagram Reels.
- FULL 9:16 (1080x1920) — no blank space
- Effects on EVERY element: labels, box values, borders, last date
- Diagonal shine sweep across the WHOLE card
- Box labels cycle through Gold → Orange → White
- Box border brightness pulses
- Last Date banner pulses Gold → Deep Orange
- ZERO API calls. Completely crash-safe.
"""

import os, re, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SIZE        = (1080, 1920)
FRAMES      = 36
FRAME_DELAY = 60        # ms → ~2.2s loop

# ── Colours ─────────────────────────────────────────────────────────────────
C_BG         = (8,  17,  60)
C_BG2        = (15, 30,  90)   # slightly lighter for gradient rows
C_BOX        = (18, 30,  88)
C_GOLD       = (255, 200,  20)
C_ORANGE     = (255, 130,   0)
C_WHITE      = (255, 255, 255)
C_BRAND      = (140, 190, 255)
C_DARK       = (5,  12,  45)
C_LD_A       = (225, 145,   0)
C_LD_B       = (255, 215,  50)

FONT_B = "C:\\Windows\\Fonts\\arialbd.ttf"
FONT_R = "C:\\Windows\\Fonts\\arial.ttf"
OUTPUT_DIR = "shorts"


# ── Helpers ──────────────────────────────────────────────────────────────────

def _f(size, bold=True):
    try:    return ImageFont.truetype(FONT_B if bold else FONT_R, size)
    except: return ImageFont.load_default()


def _clean(v, default="N/A"):
    if not v or str(v).strip().lower() in ("not mentioned", "na", "n/a", ""):
        return default
    return re.sub(r"<[^>]+>", " ", str(v)).strip()[:70]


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


def _wrap(text, font, draw, max_w):
    words, lines, cur = str(text).split(), [], []
    for w in words:
        if draw.textlength(" ".join(cur + [w]), font=font) <= max_w:
            cur.append(w)
        else:
            if cur: lines.append(" ".join(cur))
            cur = [w]
    if cur: lines.append(" ".join(cur))
    return lines


def _lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def _sine(frame, speed=1.0, phase=0.0):
    """Returns 0..1 sine wave value."""
    return (math.sin(2 * math.pi * (frame / FRAMES) * speed + phase) + 1) / 2


def _cycle_label_color(frame, phase=0.0):
    """Cycle label badge: Gold → Orange → Gold."""
    t = _sine(frame, speed=1.3, phase=phase)
    return _lerp_color(C_GOLD, C_ORANGE, t)


def _cycle_value_color(frame, phase=0.0):
    """Cycle value text: White → LightBlue → White."""
    t = _sine(frame, speed=0.8, phase=phase)
    return _lerp_color(C_WHITE, (200, 230, 255), t)


def _pulse_border(frame, phase=0.0):
    """Cycle box border: Gold → Orange."""
    t = _sine(frame, speed=1.0, phase=phase)
    return _lerp_color(C_GOLD, C_ORANGE, t)


def _shine_alpha(frame, x, width):
    """Return per-pixel shine alpha for a diagonal sweep across full card."""
    # sweeps from left (-300) to right (width+300) over FRAMES
    cx = -300 + int((width + 600) * frame / FRAMES)
    dist = abs(x - cx)
    beam = 220
    if dist > beam: return 0
    return int(180 * (1 - dist / beam))


# ── Full-Screen Drawing ──────────────────────────────────────────────────────

def _draw_frame(job_data: dict, frame: int) -> Image.Image:
    W, H = SIZE
    img  = Image.new("RGB", SIZE, C_BG)
    draw = ImageDraw.Draw(img, "RGBA")

    # ── BACKGROUND GRADIENT (full height stripes) ────────────────────────
    for y in range(H):
        t = y / H
        c = _lerp_color(C_BG, C_BG2, t)
        draw.line([(0, y), (W, y)], fill=c)

    # ── FULL CARD DIAGONAL SHINE (sweeps entire 1920px height) ───────────
    x_center = -300 + int((W + 600) * frame / FRAMES)
    beam_w = 250
    for dx in range(-beam_w, beam_w):
        x = x_center + dx
        if x < 0 or x >= W: continue
        alpha = int(55 * (1 - abs(dx) / beam_w))
        draw.line([(x, 0), (x, H)], fill=(255, 255, 255, alpha))

    # ── TOP BORDER (pulsing colour) ───────────────────────────────────────
    bc = _pulse_border(frame, phase=0)
    draw.rectangle([0, 0, W, 10], fill=bc)
    draw.rectangle([0, 14, W, 18], fill=_lerp_color(bc, C_DARK, 0.5))

    # ── FONTS ─────────────────────────────────────────────────────────────
    f_org    = _f(56, True)
    f_title  = _f(65, True)
    f_brand  = _f(36, False)
    f_label  = _f(30, True)
    f_value  = _f(38, False)
    f_apply  = _f(50, True)
    f_ld_lbl = _f(44, True)
    f_ld_val = _f(68, True)

    # ── ORG NAME ─────────────────────────────────────────────────────────
    org = _clean(job_data.get("ORGANIZATION_BOARD"), "JobsCheck")[:40].upper()
    org_color = _cycle_label_color(frame, phase=0)
    draw.text((W // 2, 60), org, font=f_org, fill=org_color, anchor="mm")

    # ── JOB TITLE ─────────────────────────────────────────────────────────
    title = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "Sarkari Naukri 2026")
    title_lines = _wrap(title, f_title, draw, W - 80)
    ty = 115
    title_col = _cycle_value_color(frame, phase=0.5)
    for line in title_lines[:3]:
        draw.text((W // 2, ty), line, font=f_title, fill=title_col, anchor="mm")
        ty += 72

    # ── APPLY NOW BUTTON ──────────────────────────────────────────────────
    btn_y = ty + 28
    btn_col = _pulse_border(frame, phase=math.pi / 2)
    draw.rounded_rectangle([W//2-210, btn_y, W//2+210, btn_y+72], radius=36, fill=btn_col)
    draw.text((W // 2, btn_y + 36), "APPLY NOW", font=f_apply, fill=C_DARK, anchor="mm")

    # ── DIVIDER ────────────────────────────────────────────────────────────
    div_y = btn_y + 88
    div_col = _cycle_label_color(frame, phase=1.0)
    draw.rectangle([40, div_y, W - 40, div_y + 3], fill=div_col)

    # ── INFO BOXES ─────────────────────────────────────────────────────────
    gap   = 22
    col_w = (W - gap * 3) // 2
    row_h = 195
    box_x = [gap, gap + col_w + gap]

    box_data = [
        ("Post Name",  _clean(job_data.get("POST_NAME"),                            "See Notification")),
        ("Total Post", _clean(job_data.get("TOTAL_POST"),                           "N/A")),
        ("Education",  _clean(job_data.get("EDUCATIONAL_QUALIFICATION"),            "See Notification")),
        ("Salary",     _clean(job_data.get("PAY_SCALE") or job_data.get("SALARY_MIN"), "As per Norms")),
        ("Age Limit",  _get_age_str(job_data)),
        ("Fees",       _clean(job_data.get("GENERAL_FEE"),                         "See Notification")),
        ("Selection",  _clean(job_data.get("MODE_OF_SELECTION"),                   "See Notification")),
        ("Location",   _clean(job_data.get("JOB_LOCATION"),                        "All India")),
    ]

    start_y = div_y + 18
    for idx, (label, value) in enumerate(box_data):
        col = idx % 2
        row = idx // 2
        bx  = box_x[col]
        by  = start_y + row * (row_h + gap)

        # Phase offset so each box animates at a slightly different time
        phase_offset = idx * (math.pi / 4)

        # Box background with subtle row alternation
        box_bg = C_BOX if row % 2 == 0 else (20, 35, 95)
        draw.rounded_rectangle([bx, by, bx+col_w, by+row_h], radius=20,
                                fill=box_bg,
                                outline=_pulse_border(frame, phase=phase_offset),
                                width=3)

        # Label badge — cycling color per box
        lbl_col  = _cycle_label_color(frame, phase=phase_offset)
        badge_w  = int(draw.textlength(label, font=f_label)) + 28
        draw.rounded_rectangle([bx+14, by-16, bx+14+badge_w, by+18],
                                radius=12, fill=lbl_col)
        draw.text((bx + 14 + badge_w // 2, by + 1),
                  label, font=f_label, fill=C_DARK, anchor="mm")

        # Value text — cycling color per box
        val_col = _cycle_value_color(frame, phase=phase_offset + 1.0)
        val_lines = _wrap(value, f_value, draw, col_w - 28)
        vy = by + 30
        for vline in val_lines[:3]:
            draw.text((bx + col_w // 2, vy), vline,
                      font=f_value, fill=val_col, anchor="mt")
            vy += 44

    # ── LAST DATE BANNER ──────────────────────────────────────────────────
    ld_y     = start_y + 4 * (row_h + gap) + 22
    ld_t     = _sine(frame, speed=1.5)
    ld_bg    = _lerp_color(C_LD_A, C_LD_B, ld_t)
    ld_border= _lerp_color(C_WHITE, C_GOLD, ld_t)

    draw.rounded_rectangle([gap, ld_y, W - gap, ld_y + 160],
                            radius=35, fill=ld_bg, outline=C_DARK, width=0)
    # Glow ring effect
    draw.rounded_rectangle([gap - 4, ld_y - 4, W - gap + 4, ld_y + 164],
                            radius=38, fill=None, outline=ld_border, width=4)

    last_date = _clean(job_data.get("LAST_DATE"), "Check Official Site")
    ld_txt_col = _lerp_color(C_DARK, (40, 20, 0), ld_t)
    draw.text((W // 2, ld_y + 30), "LAST DATE:", font=f_ld_lbl, fill=ld_txt_col, anchor="mt")
    draw.text((W // 2, ld_y + 82), last_date,    font=f_ld_val, fill=ld_txt_col, anchor="mt")

    # ── BRAND + WEBSITE ───────────────────────────────────────────────────
    footer_y = ld_y + 185
    brand_col = _cycle_value_color(frame, phase=2.0)
    draw.text((W // 2, footer_y), "jobscheck.in", font=f_brand, fill=brand_col, anchor="mm")

    # ── BOTTOM BORDER ─────────────────────────────────────────────────────
    end_y = footer_y + 44
    draw.rectangle([0, end_y, W, end_y + 10], fill=bc)
    draw.rectangle([0, end_y + 14, W, end_y + 18], fill=_lerp_color(bc, C_DARK, 0.5))

    # ── PAD TO EXACT 9:16 (1080x1920) ────────────────────────────────────
    content_h = end_y + 22
    if content_h < H:
        padded = Image.new("RGB", SIZE, C_BG)
        top = (H - content_h) // 2
        padded.paste(img.crop((0, 0, W, content_h)), (0, top))
        # Re-draw top+bottom border on padded canvas
        pd = ImageDraw.Draw(padded)
        pd.rectangle([0, top,             W, top + 10],       fill=bc)
        pd.rectangle([0, top + 14,        W, top + 18],       fill=_lerp_color(bc, C_DARK, 0.5))
        pd.rectangle([0, top+content_h-20, W, top+content_h-10], fill=bc)
        return padded

    return img.crop((0, 0, W, min(content_h, H)))


PALETTES = [
    # Navy Gold (Original)
    {
        "C_BG": (8, 17, 60), "C_BG2": (15, 30, 90), "C_BOX": (18, 30, 88),
        "C_GOLD": (255, 200, 20), "C_ORANGE": (255, 130, 0), "C_WHITE": (255, 255, 255),
        "C_BRAND": (140, 190, 255), "C_DARK": (5, 12, 45), 
        "C_LD_A": (225, 145, 0), "C_LD_B": (255, 215, 50)
    },
    # Deep Crimson Red
    {
        "C_BG": (40, 5, 10), "C_BG2": (60, 10, 20), "C_BOX": (70, 15, 25),
        "C_GOLD": (255, 180, 50), "C_ORANGE": (255, 100, 50), "C_WHITE": (255, 255, 255),
        "C_BRAND": (255, 150, 150), "C_DARK": (20, 0, 5), 
        "C_LD_A": (200, 50, 0), "C_LD_B": (255, 100, 0)
    },
    # Forest Green / Emerald
    {
        "C_BG": (5, 35, 20), "C_BG2": (10, 50, 30), "C_BOX": (15, 60, 35),
        "C_GOLD": (200, 255, 100), "C_ORANGE": (100, 255, 150), "C_WHITE": (255, 255, 255),
        "C_BRAND": (150, 255, 180), "C_DARK": (2, 20, 10), 
        "C_LD_A": (50, 200, 80), "C_LD_B": (100, 255, 120)
    },
    # Cyber Purple / Neon
    {
        "C_BG": (25, 10, 45), "C_BG2": (40, 15, 70), "C_BOX": (45, 20, 75),
        "C_GOLD": (255, 100, 255), "C_ORANGE": (200, 50, 255), "C_WHITE": (255, 255, 255),
        "C_BRAND": (255, 150, 255), "C_DARK": (15, 5, 30), 
        "C_LD_A": (180, 0, 255), "C_LD_B": (255, 50, 255)
    },
    # Royal Black / Golden
    {
        "C_BG": (15, 15, 15), "C_BG2": (25, 25, 25), "C_BOX": (30, 30, 30),
        "C_GOLD": (255, 215, 0), "C_ORANGE": (218, 165, 32), "C_WHITE": (255, 255, 255),
        "C_BRAND": (255, 223, 0), "C_DARK": (5, 5, 5), 
        "C_LD_A": (218, 165, 32), "C_LD_B": (255, 215, 0)
    }
]

# ── Main Entry ───────────────────────────────────────────────────────────────

def create_animated_short(job_data: dict) -> str:
    """
    Generate an animated GIF for a job post.
    Returns output path, or '' on failure.
    """
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        
        import random
        theme = random.choice(PALETTES)
        global C_BG, C_BG2, C_BOX, C_GOLD, C_ORANGE, C_WHITE, C_BRAND, C_DARK, C_LD_A, C_LD_B
        C_BG = theme["C_BG"]
        C_BG2 = theme["C_BG2"]
        C_BOX = theme["C_BOX"]
        C_GOLD = theme["C_GOLD"]
        C_ORANGE = theme["C_ORANGE"]
        C_WHITE = theme["C_WHITE"]
        C_BRAND = theme["C_BRAND"]
        C_DARK = theme["C_DARK"]
        C_LD_A = theme["C_LD_A"]
        C_LD_B = theme["C_LD_B"]

        title = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "job")
        safe  = re.sub(r"[^a-zA-Z0-9\s-]", "", title)
        safe  = re.sub(r"\s+", "_", safe.strip())[:40]
        outpath = os.path.join(OUTPUT_DIR, f"JobsCheck_{safe}.gif")

        print(f"[SHORTS] Rendering {FRAMES} frames...")

        # Build palette-optimised frames
        raw    = [_draw_frame(job_data, i) for i in range(FRAMES)]
        # Resize all to exactly 1080x1920 (some may vary by 1px)
        frames = [f.resize(SIZE, Image.LANCZOS).convert("P", palette=Image.ADAPTIVE, colors=200)
                  for f in raw]

        frames[0].save(
            outpath,
            save_all=True,
            append_images=frames[1:],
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


# ── Standalone Test ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    test = {
        "ORGANIZATION_BOARD":       "Indian Navy",
        "JOB_TITLE":                "Indian Navy Agniveer MR Musician Recruitment 2026: Apply for 300 Vacancies",
        "POST_NAME":                "Agniveer MR Musician",
        "TOTAL_POST":               "300",
        "EDUCATIONAL_QUALIFICATION":"10th Pass",
        "PAY_SCALE":                "20,000 - 40,000",
        "SALARY_MIN":               "20000",
        "AGE_AS_ON_DATE":           "Born 01 Jul 2004 - 31 Dec 2008",
        "GENERAL_FEE":              "Rs. 60/- + 18% GST",
        "MODE_OF_SELECTION":        "Written, Physical Fitness, Medical",
        "JOB_LOCATION":             "All India",
        "LAST_DATE":                "26 Apr 2026",
    }
    p = create_animated_short(test)
    if p:
        print(f"Test GIF: {p}")
