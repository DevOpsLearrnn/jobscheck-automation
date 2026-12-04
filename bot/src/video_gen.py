import os
import re
import glob
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from moviepy.editor import VideoFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips

# Pillow 10+ removed ANTIALIAS — patch it so older moviepy still works
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.LANCZOS

# ── Constants ─────────────────────────────────────────────────────────────────
SRC_DIR = os.path.dirname(os.path.abspath(__file__))
BOT_DIR = os.path.dirname(SRC_DIR)
OUTPUT_DIR = os.path.join(BOT_DIR, "shorts")
CLIPS_DIR = os.path.join(SRC_DIR, "Clips", "Type 1")
BG_DIR = os.path.join(SRC_DIR, "Clips", "Background")

def _clean(val, default="N/A") -> str:
    if not val or str(val).strip().lower() in ("not mentioned", "na", "n/a", "", "none", "null", "not specified"):
        return default
    return re.sub(r"<[^>]+>", " ", str(val)).strip()[:80]

def _font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = [
        # ── Windows paths ──────────────────────────────────────
        r"C:\Windows\Fonts\arialbd.ttf",    # Arial Bold
        r"C:\Windows\Fonts\arial.ttf",       # Arial Regular
        r"C:\Windows\Fonts\calibrib.ttf",    # Calibri Bold
        r"C:\Windows\Fonts\calibri.ttf",     # Calibri Regular
        r"C:\Windows\Fonts\verdanab.ttf",    # Verdana Bold
        r"C:\Windows\Fonts\verdana.ttf",     # Verdana Regular
        r"C:\Windows\Fonts\segoeui.ttf",     # Segoe UI
        # ── Linux paths (GitHub Actions ubuntu-latest) ─────────
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
        # ── Relative fallback ───────────────────────────────────
        "arialbd.ttf", "arial.ttf",
    ]
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    # Last resort: load_default with size (Pillow 10+)
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()

def _wrap(text: str, font, draw: ImageDraw.Draw, max_width: int) -> list:
    words = text.split()
    lines, line = [], ""
    for w in words:
        test = (line + " " + w).strip()
        if draw.textlength(test, font=font) <= max_width:
            line = test
        else:
            if line: lines.append(line)
            line = w
    if line: lines.append(line)
    return lines

def get_random_bg(field_type, is_tech_job):
    """Returns a random background video path based on category rules."""
    if not os.path.exists(BG_DIR):
        return None
        
    all_bgs = os.listdir(BG_DIR)
    
    salary_bgs = [f for f in all_bgs if f.lower().startswith("salary") and f.endswith(".mp4")]
    tech_bgs = [f for f in all_bgs if f.lower().startswith("tech") and f.endswith(".mp4")]
    normal_bgs = [f for f in all_bgs if f.lower().startswith("normal") and f.endswith(".mp4")]
    
    chosen = None
    if field_type == "salary" and salary_bgs:
        chosen = random.choice(salary_bgs)
    elif is_tech_job and tech_bgs:
        chosen = random.choice(tech_bgs)
    elif normal_bgs:
        chosen = random.choice(normal_bgs)
    
    if chosen:
        return os.path.join(BG_DIR, chosen)
    return None

# Target output resolution — must match Type 1 clips
TARGET_W, TARGET_H = 1080, 1920

# ── Card design constants ───────────────────────────────────────────────────
# Semi-transparent frosted card behind the text
CARD_FILL        = (10, 15, 50, 210)    # Deep navy, 82% opacity
CARD_BORDER      = (255, 200, 0, 255)   # Golden border
CARD_BORDER_W    = 6
CARD_RADIUS      = 40
BADGE_FILL       = (255, 195, 0, 255)   # Golden badge for label
BADGE_TEXT       = (10, 15, 50, 255)    # Dark text on badge
VALUE_COLOR      = (255, 255, 255, 255) # White value text
SHADOW_COLOR     = (0, 0, 0, 180)       # Drop shadow
BRAND_COLOR      = (126, 184, 255, 255) # Light blue brand

# Card occupies centre 80% of width, and auto-heights
CARD_MARGIN_X    = 80    # px from each side
CARD_PAD_Y       = 50    # vertical padding inside card
CARD_PAD_X       = 60    # horizontal padding inside card

# ── Premium thumbnail color palettes (bg_top, bg_bot, glass_tint) ──────────
_THUMB_PALETTES = [
    ((4, 10, 45),   (20, 5, 60),    (15, 30, 60)),   # deep navy blue
    ((45, 8, 8),    (70, 15, 15),   (55, 10, 10)),   # dark maroon-red
    ((5, 35, 15),   (10, 55, 25),   (8, 45, 20)),    # deep forest green
    ((30, 8, 55),   (55, 10, 80),   (40, 10, 65)),   # dark purple-violet
    ((5, 40, 45),   (10, 60, 65),   (8, 50, 55)),    # deep teal
    ((45, 28, 5),   (65, 40, 5),    (55, 35, 8)),    # dark brown-gold
]


def _create_suspense_thumbnail(job_data: dict, logo_path: str = "", duration: float = 5.0, is_update: bool = False):
    """
    Creates a full-screen 1080x1920 vertical poster ImageClip with all key job/update details.
    Design: Gradient BG → Glass panel → Company name → Type badge → Details rows → CTA button → JobsCheck brand
    """
    try:
        import hashlib
        W, H = TARGET_W, TARGET_H
        img = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(img, "RGBA")

        # ── 1. Background ────────────────────────────────────────────────────
        assets_dir = os.path.join(os.path.dirname(__file__), "..", "assets")
        # Pick a random premium color palette for variety
        palette = _THUMB_PALETTES[random.randint(0, len(_THUMB_PALETTES) - 1)]
        top_col, bot_col, glass_col = palette

        bg_path = os.path.join(assets_dir, "studio_bg.png")
        if os.path.exists(bg_path):
            bg = Image.open(bg_path).convert("RGBA")
            bg_w = int(bg.width * (H / bg.height))
            bg = bg.resize((bg_w, H), Image.LANCZOS)
            cx = bg.width // 2
            bg = bg.crop((cx - W//2, 0, cx + W//2, H))
            bg = bg.filter(ImageFilter.GaussianBlur(10))
            # Tint the background with the palette color
            tint = Image.new("RGBA", (W, H), top_col + (160,))
            img.paste(bg, (0, 0))
            img.paste(tint, (0, 0), tint)
        else:
            for y in range(H):
                t = y / H
                r = int(top_col[0] + (bot_col[0] - top_col[0]) * t)
                g = int(top_col[1] + (bot_col[1] - top_col[1]) * t)
                b = int(top_col[2] + (bot_col[2] - top_col[2]) * t)
                draw.line([(0, y), (W, y)], fill=(r, g, b))

        # ── 2. Glass Panel on Left ──────────────────────────────────────────
        panel_w = 700
        panel_overlay = Image.new("RGBA", (panel_w, H), glass_col + (190,))
        img.paste(panel_overlay, (0, 0), panel_overlay)
        # Glass Edge Highlight
        draw.line([(panel_w, 0), (panel_w, H)], fill=(200, 220, 255, 120), width=4)
        draw.line([(panel_w-4, 0), (panel_w-4, H)], fill=(100, 150, 255, 60), width=6)

        # ── 3. Top Title ─────────────────────────────────────────────────────
        company = job_data.get("ORGANIZATION_BOARD") or job_data.get("JOB_TYPE") or "GOVT JOB"
        company = re.sub(r"<[^>]+>", "", str(company)).strip().upper()
        if len(company) > 25: company = company[:23] + ".."
        
        f_title1 = _font(85, bold=True)
        f_title2 = _font(85, bold=True)
        draw.text((W//2, 100), company, font=f_title1, fill=(255, 255, 255), anchor="mm")
        line2_text = "LATEST UPDATE" if is_update else "RECRUITMENT 2026"
        draw.text((W//2 - 40, 200), line2_text, font=f_title2, fill=(255, 255, 255), anchor="mm")
        
        # Fire emoji
        fire_path = os.path.join(assets_dir, "fire.png")
        if os.path.exists(fire_path):
            fire = Image.open(fire_path).convert("RGBA").resize((80, 80), Image.LANCZOS)
            try:
                tw = int(draw.textlength(line2_text, font=f_title2))
                img.paste(fire, (int(W//2 - 40 + tw//2 + 20), 160), fire)
            except:
                pass

        # ── 4. Watermark Logo ────────────────────────────────────────────────
        if logo_path and os.path.exists(logo_path):
            try:
                logo = Image.open(logo_path).convert("RGBA")
                logo.thumbnail((600, 600), Image.LANCZOS)
                alpha = logo.split()[3]
                alpha = alpha.point(lambda p: p * 0.55)
                logo.putalpha(alpha)
                lx = (panel_w - logo.width) // 2
                ly = 400
                img.paste(logo, (lx, ly), logo)
                f_wm = _font(42, bold=True)
                draw.text((panel_w//2, ly + logo.height + 20), company, font=f_wm, fill=(255,255,255,180), anchor="mm")
            except:
                pass

        # ── 5. Slanted Banner (BIG UPDATE!) ──────────────────────────────────
        banner_w, banner_h = 950, 180
        banner = Image.new("RGBA", (banner_w, banner_h), (0,0,0,0))
        b_draw = ImageDraw.Draw(banner)
        b_draw.rectangle([0, 0, banner_w, banner_h], fill=(255, 215, 0, 255))
        b_draw.rectangle([10, 10, banner_w, banner_h], fill=None, outline=(180, 130, 0, 255), width=6)
        
        f_upd = _font(110, bold=True)
        upd_text = "BIG UPDATE!"
        b_draw.text((banner_w//2 - 60, banner_h//2), upd_text, font=f_upd, fill=(0, 0, 0), anchor="mm")
        
        # Shocked emoji
        shock_path = os.path.join(assets_dir, "shocked.png")
        if os.path.exists(shock_path):
            shock = Image.open(shock_path).convert("RGBA").resize((110, 110), Image.LANCZOS)
            try:
                uw = int(b_draw.textlength(upd_text, font=f_upd))
                banner.paste(shock, (int(banner_w//2 - 60 + uw//2 + 20), banner_h//2 - 55), shock)
            except:
                pass

        banner = banner.rotate(6, resample=Image.BICUBIC, expand=True)
        img.paste(banner, (50, 760), banner)

        # ── 6. Details Panel (full info rows) ──────────────────────────────
        # Panel starts AFTER "BIG UPDATE" banner (which is at y≈850-1050)
        # so banner stays fully visible above the panel
        jp_y = 1090
        jp_w = 680
        jp_h = 730
        jp_x = 25

        draw.rounded_rectangle([jp_x, jp_y, jp_x + jp_w, jp_y + jp_h], radius=20, fill=(10, 20, 50, 240))
        draw.rounded_rectangle([jp_x-4, jp_y-4, jp_x + jp_w+4, jp_y + jp_h+4], radius=24, outline=(212, 175, 55, 220), width=4)
        draw.rounded_rectangle([jp_x+4, jp_y+4, jp_x + jp_w-4, jp_y + jp_h-4], radius=16, outline=(212, 175, 55, 80), width=2)

        f_lbl  = _font(38, bold=True)
        f_val  = _font(40, bold=False)
        row_h  = 95
        pad_x  = 40
        row_y  = jp_y + 35
        lbl_color = (255, 215, 0, 255)    # golden labels
        val_color = (230, 240, 255, 255)  # light blue-white values
        sep_color = (100, 130, 180, 120)  # subtle separator

        def _trunc(text, maxlen=28):
            text = re.sub(r"<[^>]+>", "", str(text or "")).strip()
            return text[:maxlen-2] + ".." if len(text) > maxlen else text

        if is_update:
            # For results / admit cards — show update-relevant info
            update_title = job_data.get("JOB_TITLE") or job_data.get("POST_NAME") or "Latest Update"
            update_title = re.sub(r"<[^>]+>", "", str(update_title)).strip()
            f_upt = _font(46, bold=True)
            words = update_title.split()
            lines_u, line_u = [], ""
            tmp_draw = ImageDraw.Draw(Image.new("RGBA", (jp_w - 2*pad_x + 100, 100)))
            for w in words:
                test = (line_u + " " + w).strip()
                if tmp_draw.textlength(test, font=f_upt) <= jp_w - 2*pad_x:
                    line_u = test
                else:
                    if line_u: lines_u.append(line_u)
                    line_u = w
            if line_u: lines_u.append(line_u)
            for ln in lines_u[:3]:
                draw.text((jp_x + pad_x, row_y), ln, font=f_upt, fill=(255, 255, 255))
                row_y += 58
            row_y += 15
            draw.line([(jp_x + pad_x, row_y), (jp_x + jp_w - pad_x, row_y)], fill=sep_color, width=2)
            row_y += 15

            org = _trunc(job_data.get("ORGANIZATION_BOARD") or job_data.get("JOB_TYPE") or "")
            if org:
                draw.text((jp_x + pad_x, row_y), "EXAM BOARD", font=f_lbl, fill=lbl_color)
                row_y += 44
                draw.text((jp_x + pad_x, row_y), org, font=f_val, fill=val_color)
                row_y += row_h
                draw.line([(jp_x + pad_x, row_y - 18), (jp_x + jp_w - pad_x, row_y - 18)], fill=sep_color, width=1)

            date_val = job_data.get("LAST_DATE") or job_data.get("APPLICATION_LAST_DATE") or job_data.get("EXAM_DATE") or ""
            date_val = _trunc(date_val, 26)
            if date_val:
                draw.text((jp_x + pad_x, row_y), "DATE", font=f_lbl, fill=lbl_color)
                row_y += 44
                draw.text((jp_x + pad_x, row_y), date_val, font=f_val, fill=val_color)
                row_y += row_h
                draw.line([(jp_x + pad_x, row_y - 18), (jp_x + jp_w - pad_x, row_y - 18)], fill=sep_color, width=1)

        else:
            # For standard recruitment posts — show Posts, Qualification, Salary, Last Date, Location
            rows = []
            total_post = _trunc(job_data.get("TOTAL_POST") or "")
            qual       = _trunc(job_data.get("QUALIFICATION") or job_data.get("EDUCATION_QUALIFICATION") or "As per rules", 28)
            salary     = _trunc(job_data.get("SALARY") or job_data.get("PAY_SCALE") or "As per norms", 28)
            last_date  = _trunc(job_data.get("LAST_DATE") or job_data.get("APPLICATION_LAST_DATE") or "Check Notification", 26)
            location   = _trunc(job_data.get("LOCATION") or job_data.get("JOB_LOCATION") or "All India", 26)

            if total_post: rows.append(("TOTAL POSTS", total_post))
            rows.append(("QUALIFICATION", qual))
            rows.append(("SALARY", salary))
            rows.append(("LAST DATE", last_date))
            rows.append(("LOCATION", location))

            for lbl, val in rows:
                if row_y + row_h > jp_y + jp_h - 100:
                    break  # don't overflow panel
                draw.text((jp_x + pad_x, row_y), lbl, font=f_lbl, fill=lbl_color)
                row_y += 44
                draw.text((jp_x + pad_x, row_y), val, font=f_val, fill=val_color)
                row_y += 58
                draw.line([(jp_x + pad_x, row_y), (jp_x + jp_w - pad_x, row_y)], fill=sep_color, width=1)
                row_y += 12

        # ── CTA Button at bottom of panel ──────────────────────────────────
        btn_text = "VIEW DETAILS" if is_update else "APPLY ONLINE NOW"
        btn_w, btn_h = jp_w - 50, 80
        btn_x = jp_x + 25
        btn_y = jp_y + jp_h - btn_h - 25
        draw.rounded_rectangle([btn_x, btn_y, btn_x+btn_w, btn_y+btn_h], radius=btn_h//2, fill=(212, 175, 55, 255))
        draw.rounded_rectangle([btn_x+4, btn_y+4, btn_x+btn_w-4, btn_y+btn_h-4], radius=(btn_h-8)//2, outline=(50, 30, 0, 180), width=3)
        f_btn = _font(40, bold=True)
        draw.text((btn_x + btn_w//2, btn_y + btn_h//2 - 2), btn_text, font=f_btn, fill=(15, 20, 30), anchor="mm")

        # ── JobsCheck branding at very bottom ──────────────────────────────
        f_brand = _font(42, bold=True)
        draw.text((W//2, jp_y + jp_h + 28), "jobscheck.in", font=f_brand, fill=(126, 184, 255, 220), anchor="mm")

        # ── 7. Circular Reaction Overlay (bottom-right, overlapping panel) ──
        reaction_files = glob.glob(os.path.join(assets_dir, "reaction*.*"))
        if reaction_files:
            reaction_path = random.choice(reaction_files)
            try:
                rxn = Image.open(reaction_path).convert("RGBA")
                size = min(rxn.size)
                left = (rxn.width - size) // 2
                top = (rxn.height - size) // 2
                rxn = rxn.crop((left, top, left + size, top + size))

                r_size = 480
                rxn = rxn.resize((r_size, r_size), Image.LANCZOS)
                mask = Image.new("L", (r_size, r_size), 0)
                mask_draw = ImageDraw.Draw(mask)
                mask_draw.ellipse((0, 0, r_size, r_size), fill=255)

                circular_rxn = Image.new("RGBA", (r_size, r_size), (0,0,0,0))
                circular_rxn.paste(rxn, (0, 0), mask=mask)

                border_size = r_size + 40
                border_bg = Image.new("RGBA", (border_size, border_size), (0,0,0,0))
                b_draw = ImageDraw.Draw(border_bg)

                b_draw.ellipse((5, 5, border_size-5, border_size-5), fill=(0,0,0,150))
                b_draw.ellipse((10, 10, border_size-10, border_size-10), fill=(180, 200, 220, 255))
                b_draw.ellipse((16, 16, border_size-16, border_size-16), fill=(70, 100, 150, 255))
                b_draw.ellipse((24, 24, border_size-24, border_size-24), fill=(220, 230, 250, 255))

                border_bg.paste(circular_rxn, (20, 20), mask=mask)
                rxn_x = W - border_size + 80   # right edge, partially off screen
                rxn_y = jp_y + jp_h - border_size + 100  # bottom of panel
                img.paste(border_bg, (rxn_x, rxn_y), border_bg)
            except Exception as e:
                print(f"Reaction err: {e}")

        # ── 8. Convert to ImageClip ──────────────────────────────────────────
        img_array = np.array(img.convert("RGB"))
        return ImageClip(img_array).set_duration(duration)

    except Exception as e:
        import traceback
        traceback.print_exc()


def _auto_font_size(text: str, max_width: int, max_lines: int = 3,
                    size_max: int = 90, size_min: int = 56) -> int:
    """Pick the largest font size where the text wraps within max_lines."""
    draw_tmp = ImageDraw.Draw(Image.new("RGBA", (max_width + 200, 100)))
    for size in range(size_max, size_min - 1, -4):
        font = _font(size, bold=True)
        lines = _wrap(text, font, draw_tmp, max_width)
        if len(lines) <= max_lines:
            return size
    return size_min


def _draw_card_overlay(img: Image.Image, label: str, value: str) -> Image.Image:
    """
    Draw a premium frosted-glass card in the vertical centre of `img`.
    - Golden badge on top with the LABEL
    - White VALUE text below, auto-sized and wrapped
    Returns the composited RGBA image.
    """
    W, H = img.size
    draw = ImageDraw.Draw(img, "RGBA")

    card_x0 = CARD_MARGIN_X
    card_x1 = W - CARD_MARGIN_X
    inner_w  = card_x1 - card_x0 - 2 * CARD_PAD_X

    # ── Choose font size that fits value in ≤3 lines ─────────────────────
    val_font_size = _auto_font_size(value, inner_w, max_lines=3,
                                    size_max=90, size_min=56)
    f_val   = _font(val_font_size, bold=True)
    f_label = _font(max(48, val_font_size - 12), bold=True)
    f_brand = _font(40, bold=False)

    val_lines   = _wrap(value, f_val, draw, inner_w)
    line_h      = int(val_font_size * 1.35)
    total_val_h = len(val_lines) * line_h

    # Badge height
    badge_h = int(f_label.size * 1.8) if hasattr(f_label, 'size') else 70

    # Total card height = badge + padding + value text + padding
    card_inner_h = badge_h + CARD_PAD_Y + total_val_h + CARD_PAD_Y
    card_h       = card_inner_h + CARD_BORDER_W * 2

    card_y0 = (H - card_h) // 2
    card_y1 = card_y0 + card_h

    # ── Draw frosted card ─────────────────────────────────────────────────
    draw.rounded_rectangle(
        [card_x0, card_y0, card_x1, card_y1],
        radius=CARD_RADIUS,
        fill=CARD_FILL,
        outline=CARD_BORDER,
        width=CARD_BORDER_W,
    )

    # ── Golden label badge (centred at top of card) ───────────────────────
    label_text = label.upper()
    label_w  = int(draw.textlength(label_text, font=f_label))
    badge_w  = label_w + 60
    badge_x0 = (W - badge_w) // 2
    badge_x1 = badge_x0 + badge_w
    badge_y0 = card_y0 - badge_h // 2
    badge_y1 = badge_y0 + badge_h

    draw.rounded_rectangle(
        [badge_x0, badge_y0, badge_x1, badge_y1],
        radius=badge_h // 2,
        fill=BADGE_FILL,
    )
    draw.text(
        (W // 2, (badge_y0 + badge_y1) // 2),
        label_text, font=f_label, fill=BADGE_TEXT, anchor="mm"
    )

    # ── Value lines (centred inside card) ─────────────────────────────────
    text_start_y = card_y0 + badge_h + CARD_PAD_Y
    for line in val_lines:
        # Shadow
        draw.text((W // 2 + 3, text_start_y + 3), line,
                  font=f_val, fill=SHADOW_COLOR, anchor="mt")
        # Main text
        draw.text((W // 2, text_start_y), line,
                  font=f_val, fill=VALUE_COLOR, anchor="mt")
        text_start_y += line_h

    # ── Brand watermark just below the card ──────────────────────────────
    draw.text((W // 2, card_y1 + 28), "jobscheck.in",
              font=f_brand, fill=BRAND_COLOR, anchor="mt")

    return img


def _parse_label_value(text: str):
    """Split 'Label:\nValue' into (label, value). Handles missing newline."""
    if "\n" in text:
        parts = text.split("\n", 1)
        return parts[0].strip(), parts[1].strip()
    return "Info", text.strip()


def create_animated_slide(text: str, bg_path: str, duration=2.0, font_size=90) -> CompositeVideoClip:
    """
    Premium card slide over a video background.
    - BG always upscaled to 1080x1920
    - Card auto-sizes font so text always fits
    - Label shown in golden badge, value in white
    """
    try:
        raw_clip = VideoFileClip(bg_path)
        actual_dur = min(duration, raw_clip.duration)
        bg_clip = raw_clip.subclip(0, actual_dur)

        # Always resize bg to 1080x1920
        if bg_clip.size != [TARGET_W, TARGET_H]:
            bg_clip = bg_clip.resize((TARGET_W, TARGET_H))

        label, value = _parse_label_value(text)

        # Transparent overlay canvas
        overlay = Image.new("RGBA", (TARGET_W, TARGET_H), (0, 0, 0, 0))
        overlay = _draw_card_overlay(overlay, label, value)

        img_array = np.array(overlay)
        txt_clip = ImageClip(img_array).set_duration(bg_clip.duration)

        return CompositeVideoClip([bg_clip, txt_clip])
    except Exception as e:
        print(f"[!] Error creating animated slide with {bg_path}: {e}")
        return create_text_slide(text, duration=duration)


def create_text_slide(text: str, duration=2.0, w=1080, h=1920, font_size=90) -> ImageClip:
    """
    Fallback slide (no video bg). Same premium card design on a dark gradient.
    """
    # Dark gradient background
    bg = Image.new("RGBA", (TARGET_W, TARGET_H), (12, 18, 45, 255))
    # Subtle lighter strip in centre for depth
    strip = Image.new("RGBA", (TARGET_W, TARGET_H // 3), (20, 30, 70, 255))
    bg.paste(strip, (0, TARGET_H // 3))

    label, value = _parse_label_value(text)
    bg = _draw_card_overlay(bg, label, value)

    img_array = np.array(bg.convert("RGB"))
    return ImageClip(img_array).set_duration(duration)

def append_clip_and_slide(clips_list, clip_path, slide_text, field_type, is_tech_job):
    if not os.path.exists(clip_path):
        return
    try:
        video = VideoFileClip(clip_path)
        clips_list.append(video)
        if slide_text:
            bg_path = get_random_bg(field_type, is_tech_job)
            if bg_path:
                slide = create_animated_slide(slide_text, bg_path, duration=2.0)
            else:
                # Always use TARGET_W x TARGET_H so text size matches the main clips
                slide = create_text_slide(slide_text, duration=2.0, w=TARGET_W, h=TARGET_H)
            clips_list.append(slide)
    except Exception as e:
        print(f"[!] Error processing {clip_path}: {e}")

def get_conversational_text(field_type, data):
    """Formats the data to match the voiceover script naturally."""
    if not data or str(data).strip().lower() in ("n/a", "not mentioned", "none", "not specified"):
        return ""
        
    data = str(data).strip()
    
    if field_type == "position":
        return f"Hiring For:\n{data}"
    elif field_type == "company":
        return f"Company:\n{data}"
    elif field_type == "posts":
        return f"Total Vacancies:\n{data} Posts"
    elif field_type == "qualification":
        return f"Required:\n{data}"
    elif field_type == "experience":
        d_lower = data.lower()
        if "fresher" in d_lower or "0" in d_lower or "any" in d_lower:
            return "Good News!\nFreshers Can Also Apply"
        else:
            return f"Experience Needed:\n{data}"
    elif field_type == "salary":
        return f"Salary Package:\n{data}"
    elif field_type == "selection":
        return f"Selection Process:\n{data}"
    elif field_type == "start_date":
        return f"Apply From:\n{data}"
    elif field_type == "last_date":
        return f"Apply Before:\n{data}"
    return data

def create_animated_video(job_data: dict, post_url: str = "", logo_path: str = "", banner_path: str = "") -> str:
    """
    - For UPDATE posts (admit card, result, syllabus etc.): single detailed poster (5s) + ending
    - For JOB posts: original multi-clip logic (company → position → posts → qualification → salary → dates) + ending
    """
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        title = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "job")
        safe = re.sub(r"[^a-zA-Z0-9\s-]", "", title)
        safe = re.sub(r"\s+", "_", safe.strip())[:40]
        final_mp4_path = os.path.join(OUTPUT_DIR, f"JobsCheck_{safe}.mp4")

        # Determine if it's a tech job
        tech_keywords = ["software", "developer", "it", "data", "engineer", "computer", "programmer", "network"]
        is_tech = any(k in title.lower() for k in tech_keywords)

        # Determine if it's an update post rather than a new recruitment
        update_keywords = ["admit card", "result", "syllabus", "answer key", "cut off",
                           "merit list", "counselling", "exam date", "hall ticket"]
        is_update = any(k in title.lower() for k in update_keywords)

        print(f"[VIDEO] Composing video for: {title} (Tech: {is_tech}, Update: {is_update})")
        clips_to_concat = []

        if is_update:
            # ── UPDATE posts: single detailed poster (5 seconds) ─────────────
            poster_clip = _create_suspense_thumbnail(
                job_data, logo_path=logo_path, duration=5.0, is_update=True
            )
            if poster_clip is not None:
                clips_to_concat.append(poster_clip)
                print("[VIDEO] Update poster created (5s)")
            else:
                clips_to_concat.append(create_text_slide(f"LATEST UPDATE:\n{title}", duration=5.0))
        else:
            # ── JOB posts: original multi-clip logic ──────────────────────────
            # Prepend suspense thumbnail (1s)
            thumb_clip = _create_suspense_thumbnail(job_data, logo_path=logo_path, duration=1.0, is_update=False)
            if thumb_clip is not None:
                clips_to_concat.append(thumb_clip)
                print("[VIDEO] Prepended suspense thumbnail (1s)")

            company = _clean(job_data.get("ORGANIZATION_BOARD") or job_data.get("JOB_TYPE"), "")
            if company:
                text = get_conversational_text("company", company)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "01_company.mp4"), text, "company", is_tech)

            position = _clean(job_data.get("JOB_TITLE") or job_data.get("POST_NAME"), "")
            if position:
                text = get_conversational_text("position", position)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "02_position.mp4"), text, "position", is_tech)

            total_post = _clean(job_data.get("TOTAL_POST"), "")
            if total_post:
                text = get_conversational_text("posts", total_post)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "03_total_post.mp4"), text, "posts", is_tech)

            qualification = _clean(job_data.get("QUALIFICATION") or job_data.get("EDUCATION_QUALIFICATION"), "")
            if qualification:
                text = get_conversational_text("qualification", qualification)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "04_qualification.mp4"), text, "qualification", is_tech)

            experience = _clean(job_data.get("EXPERIENCE"), "")
            if experience:
                text = get_conversational_text("experience", experience)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "05_experience.mp4"), text, "experience", is_tech)

            salary = _clean(job_data.get("SALARY") or job_data.get("PAY_SCALE"), "")
            if salary:
                text = get_conversational_text("salary", salary)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "06_salary.mp4"), text, "salary", is_tech)

            start_date = _clean(job_data.get("APPLICATION_START_DATE") or job_data.get("NOTIFICATION_DATE"), "")
            if start_date:
                text = get_conversational_text("start_date", start_date)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "07_start_date.mp4"), text, "start_date", is_tech)

            last_date = _clean(job_data.get("LAST_DATE") or job_data.get("APPLICATION_LAST_DATE"), "")
            if last_date:
                text = get_conversational_text("last_date", last_date)
                append_clip_and_slide(clips_to_concat, os.path.join(CLIPS_DIR, "08_last_date.mp4"), text, "last_date", is_tech)

        # ── Ending clip for both types ───────────────────────────────────────
        ending_path = os.path.join(CLIPS_DIR, "09_ending.mp4")
        if os.path.exists(ending_path):
            clips_to_concat.append(VideoFileClip(ending_path))

        if not clips_to_concat:
            print("[!] No clips were generated.")
            return ""

        print(f"[VIDEO] Rendering {len(clips_to_concat)} clip(s)...")
        final_video = concatenate_videoclips(clips_to_concat, method="compose")
        final_video.write_videofile(final_mp4_path, fps=30, codec="libx264", audio_codec="aac", threads=4, logger=None)

        for c in clips_to_concat:
            c.close()
        final_video.close()

        print(f"[VIDEO] SUCCESS: Video ready: {final_mp4_path}")
        return final_mp4_path
    except Exception as e:
        print(f"[!] Video generation failed: {e}")
        import traceback; traceback.print_exc()
    return ""

if __name__ == "__main__":
    test_data = {
        "JOB_TITLE": "Software Engineer",
        "ORGANIZATION_BOARD": "Tech Corp",
        "TOTAL_POST": "50",
        "QUALIFICATION": "B.Tech / MCA",
        "EXPERIENCE": "Fresher",
        "SALARY": "6 LPA",
        "APPLICATION_START_DATE": "18 Aug 2026",
        "LAST_DATE": "30 Aug 2026"
    }
    out = create_animated_video(test_data)
    print(f"Output: {out}")
