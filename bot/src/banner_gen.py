from PIL import Image, ImageDraw, ImageFont
import hashlib
import os
import re

try:
    from src.utils.font_helper import get_best_font
except ImportError:
    try:
        from font_helper import get_best_font
    except ImportError:
        def get_best_font(size=20, bold=False):
            return ImageFont.load_default()


# Curated high-contrast palettes: (bg_top, bg_bottom, accent, badge_bg, pill_bg, tag_label)
_DOMAIN_THEMES = [
    (
        ("police", "crpf", "bsf", "cisf", "itbp", "army", "navy", "air force", "defence", "constable", "psi", "lrd", "nda", "cds", "agniveer", "ssc gd"),
        {
            "top": (15, 23, 42),
            "bottom": (30, 58, 138),
            "accent": (245, 158, 11),
            "badge_bg": (220, 38, 38),
            "pill_bg": (16, 185, 129),
            "label": "DEFENCE & POLICE",
        },
    ),
    (
        ("bank", "rbi", "sbi", "ibps", "nabard", "sidbi", "punjab and sind", "lic", "insurance", "finance", "specialist officer", "grade a", "grade b"),
        {
            "top": (6, 44, 48),
            "bottom": (15, 118, 110),
            "accent": (52, 211, 153),
            "badge_bg": (16, 185, 129),
            "pill_bg": (245, 158, 11),
            "label": "BANKING & FINANCE",
        },
    ),
    (
        ("railway", "rrb", "dmrc", "metro", "becil", "ntpc", "alp", "technician", "rail", "irctc"),
        {
            "top": (24, 24, 58),
            "bottom": (67, 56, 202),
            "accent": (249, 115, 22),
            "badge_bg": (234, 88, 12),
            "pill_bg": (16, 185, 129),
            "label": "RAILWAY & METRO",
        },
    ),
    (
        ("admit card", "hall ticket", "call letter", "exam date"),
        {
            "top": (59, 7, 100),
            "bottom": (126, 34, 206),
            "accent": (250, 204, 21),
            "badge_bg": (217, 70, 239),
            "pill_bg": (16, 185, 129),
            "label": "ADMIT CARD",
        },
    ),
    (
        ("result", "merit list", "answer key", "cut off", "scorecard"),
        {
            "top": (6, 78, 59),
            "bottom": (4, 120, 87),
            "accent": (253, 224, 71),
            "badge_bg": (234, 179, 8),
            "pill_bg": (37, 99, 235),
            "label": "RESULT & KEY",
        },
    ),
    (
        ("isro", "drdo", "bhel", "ongc", "iocl", "gail", "software", "developer", "engineer", "executive it", "data", "cloud", "devops", "tech"),
        {
            "top": (12, 20, 69),
            "bottom": (29, 78, 216),
            "accent": (56, 189, 248),
            "badge_bg": (14, 165, 233),
            "pill_bg": (16, 185, 129),
            "label": "TECH & ENGINEERING",
        },
    ),
]

_FALLBACK_THEMES = [
    {"top": (10, 26, 92), "bottom": (29, 78, 216), "accent": (56, 189, 248), "badge_bg": (37, 99, 235), "pill_bg": (16, 185, 129), "label": "JOB ALERT 2026"},
    {"top": (30, 27, 75), "bottom": (79, 70, 229), "accent": (251, 191, 36), "badge_bg": (99, 102, 241), "pill_bg": (16, 185, 129), "label": "RECRUITMENT 2026"},
    {"top": (69, 10, 10), "bottom": (153, 27, 27), "accent": (251, 191, 36), "badge_bg": (220, 38, 38), "pill_bg": (16, 185, 129), "label": "LATEST VACANCY"},
    {"top": (17, 24, 39), "bottom": (51, 65, 85), "accent": (52, 211, 153), "badge_bg": (16, 185, 129), "pill_bg": (37, 99, 235), "label": "CAREER UPDATE"},
    {"top": (49, 16, 66), "bottom": (107, 33, 168), "accent": (244, 114, 182), "badge_bg": (168, 85, 247), "pill_bg": (16, 185, 129), "label": "NEW OPENING"},
]


def _pick_theme_and_layout(job_title: str, company_name: str = None, is_private: bool = False):
    text = f"{job_title or ''} {company_name or ''}".lower()
    seed_bytes = hashlib.sha256(text.encode("utf-8", errors="ignore")).digest()
    layout_idx = (seed_bytes[0] + seed_bytes[7] + len(text)) % 4

    for keywords, theme in _DOMAIN_THEMES:
        if any(kw in text for kw in keywords):
            chosen = dict(theme)
            # Subtle per-title color variation when same category posts appear consecutively
            if seed_bytes[1] % 2 == 1:
                chosen["top"], chosen["bottom"] = (
                    tuple(max(0, c - 6) for c in chosen["top"]),
                    tuple(min(245, c + 10) for c in chosen["bottom"]),
                )
            return chosen, layout_idx

    chosen = dict(_FALLBACK_THEMES[seed_bytes[2] % len(_FALLBACK_THEMES)])
    if is_private:
        chosen["label"] = "PRIVATE / MNC"
    return chosen, layout_idx


def _extract_monogram(job_title: str, company_name: str = None) -> str:
    src = (company_name or "").strip()
    if not src or src.lower() in ("not mentioned", "n/a"):
        src = job_title or "JC"
    # Prefer uppercase acronym inside parentheses like (GPRB) or (DMRC)
    m = re.search(r"\(([A-Z0-9]{2,6})\)", src)
    if m:
        return m.group(1)[:4]
    words = [w for w in re.findall(r"[A-Za-z0-9]+", src) if w.lower() not in ("of", "and", "the", "for", "in", "apply", "online", "recruitment")]
    if not words:
        return "JC"
    if words[0].isupper() and 2 <= len(words[0]) <= 5:
        return words[0]
    initials = "".join(w[0].upper() for w in words[:3])
    return initials or "JC"


def _draw_gradient(base: Image.Image, top_color: tuple, bottom_color: tuple, diagonal: bool = False):
    width, height = base.size
    draw = ImageDraw.Draw(base)
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * t)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * t)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * t)
        draw.line((0, y, width, y), fill=(r, g, b))
    if diagonal:
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        odraw = ImageDraw.Draw(overlay)
        odraw.polygon([(width // 2, 0), (width, 0), (width, height), (width // 3, height)], fill=(255, 255, 255, 14))
        base.paste(Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB"))


def _draw_decorations(base: Image.Image, layout_idx: int, accent: tuple):
    width, height = base.size
    overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)

    if layout_idx == 0:
        # Soft rings in top-right and bottom-left
        od.ellipse([(width - 230, -90), (width + 70, 210)], outline=accent + (45,), width=4)
        od.ellipse([(width - 180, -40), (width + 20, 160)], fill=accent + (20,))
        od.ellipse([(-80, height - 160), (140, height + 60)], fill=(255, 255, 255, 16))
    elif layout_idx == 1:
        # Subtle dot matrix + glowing frame
        for gx in range(36, width - 20, 36):
            for gy in range(28, height - 20, 36):
                od.ellipse([(gx, gy), (gx + 3, gy + 3)], fill=(255, 255, 255, 22))
        od.rounded_rectangle([(22, 18), (width - 22, height - 18)], radius=20, outline=accent + (95,), width=2)
    elif layout_idx == 2:
        # Bold left accent stripe + right geometric glow
        od.rectangle([(0, 0), (14, height)], fill=accent + (255,))
        od.ellipse([(width - 260, height - 240), (width + 60, height + 80)], fill=accent + (26,))
    else:
        # Top-bottom cinematic bands + subtle diagonal accent
        od.rectangle([(0, 0), (width, 6)], fill=accent + (255,))
        od.rectangle([(0, height - 6), (width, height)], fill=accent + (255,))
        od.ellipse([(width // 2 - 260, -140), (width // 2 + 260, 180)], fill=(255, 255, 255, 14))

    composited = Image.alpha_composite(base.convert("RGBA"), overlay).convert("RGB")
    base.paste(composited)


def _format_vacancies(vacancies) -> str:
    if not vacancies or str(vacancies).strip().lower() in ("not mentioned", "n/a", "none", ""):
        return ""
    v = str(vacancies).strip()
    if not v.lower().endswith(("posts", "vacancies", "post", "vacancy")):
        return f"Vacancies: {v}"
    return v


def _wrap_fit_lines(draw: ImageDraw.Draw, text: str, max_width: int, max_height: int, start_size: int = 38, min_size: int = 16):
    font_size = start_size
    selected_font = ImageFont.load_default()
    lines = [text]
    while font_size >= min_size:
        try:
            selected_font = get_best_font(font_size, bold=True)
        except Exception:
            selected_font = ImageFont.load_default()

        words = text.split()
        lines = []
        current = []
        for word in words:
            current.append(word)
            test = " ".join(current)
            try:
                w = draw.textlength(test, font=selected_font)
            except Exception:
                w = len(test) * (font_size * 0.6)
            if w > max_width and len(current) > 1:
                lines.append(" ".join(current[:-1]))
                current = [word]
        if current:
            lines.append(" ".join(current))

        line_h = font_size + 10
        if len(lines) * line_h <= max_height:
            break
        font_size -= 2

    return selected_font, font_size, lines


def _draw_pill(draw: ImageDraw.Draw, cx: int, cy: int, text: str, font, bg_color: tuple, text_color=(255, 255, 255), height: int = 32, pad_x: int = 24, left_aligned: bool = False):
    try:
        tw = draw.textlength(text, font=font)
    except Exception:
        tw = len(text) * 8
    bw = int(tw + pad_x)
    bx = cx if left_aligned else (cx - bw // 2)
    by = cy - height // 2
    draw.rounded_rectangle([(bx, by), (bx + bw, by + height)], radius=height // 2, fill=bg_color)
    draw.text((bx + bw // 2, cy), text, font=font, fill=text_color, anchor="mm")
    return bw


def create_job_banner(job_title, output_path="banner.webp", logo_path=None, vacancies=None, company_name=None):
    width, height = 800, 420
    is_private = bool(logo_path or company_name)
    theme, layout_idx = _pick_theme_and_layout(job_title, company_name=company_name, is_private=is_private)

    base = Image.new("RGB", (width, height), theme["top"])
    _draw_gradient(base, theme["top"], theme["bottom"], diagonal=(layout_idx % 2 == 0))
    _draw_decorations(base, layout_idx, theme["accent"])
    draw = ImageDraw.Draw(base)

    try:
        brand_font = get_best_font(14, bold=True)
        tag_font = get_best_font(13, bold=True)
        comp_font = get_best_font(22, bold=True)
        sub_font = get_best_font(16, bold=False)
        badge_font = get_best_font(15, bold=True)
        mono_font = get_best_font(26, bold=True)
    except Exception:
        brand_font = tag_font = comp_font = sub_font = badge_font = mono_font = ImageFont.load_default()

    has_logo = False
    logo_img = None
    if logo_path and os.path.exists(logo_path):
        try:
            logo_img = Image.open(logo_path)
            logo_img.thumbnail((124, 124), Image.Resampling.LANCZOS)
            if logo_img.mode != "RGBA":
                logo_img = logo_img.convert("RGBA")
            has_logo = True
        except Exception as e:
            print(f"[BANNER] Warning: could not overlay logo: {e}")

    vac_text = _format_vacancies(vacancies)

    if has_logo and logo_img is not None:
        # Private / Corporate job banner with logo + dynamic theme & layout
        _draw_pill(draw, 44, 38, "JOBSCHECK.IN", brand_font, (255, 255, 255, ), text_color=theme["top"], height=26, pad_x=20, left_aligned=True)
        _draw_pill(draw, width - 44 - int(draw.textlength(theme["label"], font=tag_font) + 22), 38, theme["label"], tag_font, theme["badge_bg"], height=26, pad_x=22, left_aligned=True)

        cx, cy = width // 2, 136
        box_w, box_h = 154, 154
        if layout_idx == 2:
            # Left-side logo card + right-side text for variety
            cx, cy = 148, 210
            draw.rounded_rectangle([(cx - box_w // 2, cy - box_h // 2), (cx + box_w // 2, cy + box_h // 2)], radius=22, fill=(255, 255, 255))
            lw, lh = logo_img.size
            base.paste(logo_img, (cx - lw // 2, cy - lh // 2), logo_img)
            draw = ImageDraw.Draw(base)

            if not company_name or str(company_name).lower() in ("not mentioned", "n/a", ""):
                company_name = job_title.split()[0] if job_title else "JOB ALERT"
            company_clean = re.sub(r"[^a-zA-Z0-9\s\-&]", "", str(company_name)).strip().upper()[:28]
            draw.text((260, 122), company_clean, font=comp_font, fill=theme["accent"], anchor="lm")

            selected_font, font_size, lines = _wrap_fit_lines(draw, job_title, width - 300, 145, start_size=30, min_size=16)
            y_text = 165
            for line in lines:
                draw.text((260, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="lm")
                y_text += font_size + 8

            pill_label = vac_text or "Apply Online"
            bw = _draw_pill(draw, 260, 345, pill_label, badge_font, theme["pill_bg"], height=34, pad_x=26, left_aligned=True)
            _draw_pill(draw, 260 + bw + 14, 345, "APPLY NOW ->", badge_font, theme["accent"], text_color=(15, 23, 42), height=34, pad_x=24, left_aligned=True)
        else:
            draw.rounded_rectangle([(cx - box_w // 2, cy - box_h // 2), (cx + box_w // 2, cy + box_h // 2)], radius=20, fill=(255, 255, 255))
            lw, lh = logo_img.size
            base.paste(logo_img, (cx - lw // 2, cy - lh // 2), logo_img)
            draw = ImageDraw.Draw(base)

            if not company_name or str(company_name).lower() in ("not mentioned", "n/a", ""):
                company_name = job_title.split()[0] if job_title else "JOB ALERT"
            company_clean = re.sub(r"[^a-zA-Z0-9\s\-&]", "", str(company_name)).strip().upper()
            if len(company_clean) > 30:
                company_clean = company_clean[:28] + ".."
            draw.text((width // 2, 244), company_clean, font=comp_font, fill=(255, 255, 255), anchor="mm")

            # Short clean role subtitle
            short_title = job_title if len(job_title) <= 58 else job_title[:55] + "..."
            draw.text((width // 2, 280), short_title, font=sub_font, fill=(219, 234, 254), anchor="mm")

            pill_label = vac_text or "Apply Now"
            _draw_pill(draw, width // 2, 340, pill_label, badge_font, theme["pill_bg"], height=36, pad_x=28)
    else:
        # Government / No-logo layout: 4 genuinely distinct visual layouts
        monogram = _extract_monogram(job_title, company_name)

        if layout_idx == 0:
            # Layout 0: Split Header Bar + Monogram Badge + Left-aligned Hero Title + Dual Bottom Pills
            _draw_pill(draw, 44, 42, "JOBSCHECK.IN", brand_font, (255, 255, 255), text_color=theme["top"], height=26, pad_x=20, left_aligned=True)
            _draw_pill(draw, 200, 42, theme["label"], tag_font, theme["badge_bg"], height=26, pad_x=20, left_aligned=True)

            # Right-top monogram seal (auto-sized padding for 2-5 char acronyms)
            m_font = mono_font if len(monogram) <= 3 else get_best_font(21, bold=True)
            try:
                mw = draw.textlength(monogram, font=m_font)
            except Exception:
                mw = len(monogram) * 15
            box_w_m = max(76, int(mw + 28))
            draw.rounded_rectangle([(width - 42 - box_w_m, 26), (width - 42, 86)], radius=14, fill=theme["accent"])
            draw.text((width - 42 - box_w_m // 2, 56), monogram, font=m_font, fill=(15, 23, 42), anchor="mm")

            selected_font, font_size, lines = _wrap_fit_lines(draw, job_title, width - 104, 210, start_size=36, min_size=18)
            line_h = font_size + 10
            total_h = len(lines) * line_h
            y_text = 98 + (210 - total_h) // 2 + (font_size // 2)
            for line in lines:
                draw.text((48, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="lm")
                y_text += line_h

            next_x = 48
            if vac_text:
                bw = _draw_pill(draw, next_x, 360, vac_text, badge_font, theme["pill_bg"], height=34, pad_x=26, left_aligned=True)
                next_x += bw + 14
            _draw_pill(draw, next_x, 360, "APPLY ONLINE ->", badge_font, theme["accent"], text_color=(15, 23, 42), height=34, pad_x=24, left_aligned=True)

        elif layout_idx == 1:
            # Layout 1: Framed Editorial Card + Top Dual Badges + Centered Title + Bottom Pill
            _draw_pill(draw, width // 2 - 90, 46, "JOBSCHECK.IN", brand_font, (255, 255, 255), text_color=theme["top"], height=26, pad_x=20)
            _draw_pill(draw, width // 2 + 85, 46, theme["label"], tag_font, theme["badge_bg"], height=26, pad_x=20)

            selected_font, font_size, lines = _wrap_fit_lines(draw, job_title, width - 130, 225, start_size=36, min_size=18)
            line_h = font_size + 10
            total_h = len(lines) * line_h
            y_text = 86 + (225 - total_h) // 2 + (font_size // 2)
            for line in lines:
                draw.text((width // 2, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="mm")
                y_text += line_h

            if vac_text:
                _draw_pill(draw, width // 2, 358, vac_text, badge_font, theme["pill_bg"], height=34, pad_x=28)
            else:
                _draw_pill(draw, width // 2, 358, "CHECK DETAILS ->", badge_font, theme["accent"], text_color=(15, 23, 42), height=34, pad_x=26)

        elif layout_idx == 2:
            # Layout 2: Left Monogram Shield + Accent Stripe + Right Content Block
            m_font2 = get_best_font(32 if len(monogram) <= 3 else 24, bold=True)
            draw.rounded_rectangle([(42, 130), (162, 240)], radius=24, fill=theme["accent"])
            draw.text((102, 185), monogram, font=m_font2, fill=(15, 23, 42), anchor="mm")
            draw.text((102, 266), "JOBSCHECK.IN", font=tag_font, fill=(203, 213, 225), anchor="mm")

            _draw_pill(draw, 190, 56, theme["label"], tag_font, theme["badge_bg"], height=28, pad_x=22, left_aligned=True)

            selected_font, font_size, lines = _wrap_fit_lines(draw, job_title, width - 235, 220, start_size=34, min_size=17)
            line_h = font_size + 10
            total_h = len(lines) * line_h
            y_text = 92 + (220 - total_h) // 2 + (font_size // 2)
            for line in lines:
                draw.text((190, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="lm")
                y_text += line_h

            next_x = 190
            if vac_text:
                bw = _draw_pill(draw, next_x, 356, vac_text, badge_font, theme["pill_bg"], height=34, pad_x=26, left_aligned=True)
                next_x += bw + 14
            _draw_pill(draw, next_x, 356, "APPLY NOW", badge_font, (255, 255, 255), text_color=theme["top"], height=34, pad_x=24, left_aligned=True)

        else:
            # Layout 3: Centered Spotlight Hero with Top Ribbon & Bottom Dual Pills
            _draw_pill(draw, width // 2, 42, f"JOBSCHECK.IN  |  {theme['label']}", tag_font, theme["badge_bg"], height=28, pad_x=26)

            selected_font, font_size, lines = _wrap_fit_lines(draw, job_title, width - 110, 235, start_size=38, min_size=18)
            line_h = font_size + 10
            total_h = len(lines) * line_h
            y_text = 80 + (235 - total_h) // 2 + (font_size // 2)
            for line in lines:
                draw.text((width // 2, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="mm")
                y_text += line_h

            if vac_text:
                _draw_pill(draw, width // 2 - 115, 356, vac_text, badge_font, theme["pill_bg"], height=34, pad_x=26)
                _draw_pill(draw, width // 2 + 115, 356, "APPLY ONLINE ->", badge_font, theme["accent"], text_color=(15, 23, 42), height=34, pad_x=24)
            else:
                _draw_pill(draw, width // 2, 356, "APPLY ONLINE ->", badge_font, theme["accent"], text_color=(15, 23, 42), height=34, pad_x=28)

    base.save(output_path, "WEBP", quality=88)
    print(f"Banner generated: {output_path} ({os.path.getsize(output_path)//1024} KB)")
    return output_path


if __name__ == "__main__":
    create_job_banner("CRPF Constable Technical & Tradesman Recruitment 2026", "test_banner.webp")
