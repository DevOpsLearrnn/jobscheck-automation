from PIL import Image, ImageDraw, ImageFont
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

def create_job_banner(job_title, output_path="banner.webp", logo_path=None, vacancies=None, company_name=None):
    # 1. Create a 800x420 canvas (Lightweight Social Sharing Size)
    width, height = 800, 420
    # Pearl Blue Gradient approximation
    top_color = (10, 26, 92)      # Navy #0a1a5c
    bottom_color = (26, 58, 140)  # Lighter navy
    
    base = Image.new('RGB', (width, height), top_color)
    draw = ImageDraw.Draw(base)
    
    # 2. Add subtle gradient (manually)
    for y in range(height):
        r = int(top_color[0] + (bottom_color[0] - top_color[0]) * y / height)
        g = int(top_color[1] + (bottom_color[1] - top_color[1]) * y / height)
        b = int(top_color[2] + (bottom_color[2] - top_color[2]) * y / height)
        draw.line((0, y, width, y), fill=(r, g, b))

    # 3. Load Fonts dynamically
    try:
        brand_font = get_best_font(15, bold=True)
        comp_font = get_best_font(22, bold=True)
        badge_font = get_best_font(16, bold=True)
        title_font = get_best_font(32, bold=True)
    except Exception:
        brand_font = ImageFont.load_default()
        comp_font = ImageFont.load_default()
        badge_font = ImageFont.load_default()
        title_font = ImageFont.load_default()

    # Draw Brand Name at the top
    draw.text((width//2, 30), "JOBSCHECK.IN", font=brand_font, fill=(126, 184, 255), anchor="mm")

    has_logo = False
    if logo_path and os.path.exists(logo_path):
        try:
            logo_img = Image.open(logo_path)
            # Make the logo much larger (130x130 max dimensions)
            logo_img.thumbnail((130, 130), Image.Resampling.LANCZOS)
            
            # Position for the white logo card (centered, Y=135)
            cx = width // 2
            cy = 135
            box_w, box_h = 160, 160
            
            # Draw rounded background card for logo
            draw.rounded_rectangle(
                [(cx - box_w//2, cy - box_h//2), (cx + box_w//2, cy + box_h//2)],
                radius=18,
                fill=(255, 255, 255)
            )
            
            # Center logo inside card
            lw, lh = logo_img.size
            px = cx - lw // 2
            py = cy - lh // 2
            
            # Paste with transparency mask if RGBA
            if logo_img.mode != 'RGBA':
                logo_img = logo_img.convert('RGBA')
            base.paste(logo_img, (px, py), logo_img)
            has_logo = True
        except Exception as e:
            print(f"[BANNER] Warning: could not overlay logo: {e}")

    # 4. Draw Private Job Details (No long job title to avoid cropped text on feed)
    if has_logo:
        # Draw Company Name below logo card (centered at Y = 245)
        if not company_name or str(company_name).lower() in ("not mentioned", "n/a", ""):
            # Fallback to first word of title
            company_name = job_title.split()[0] if job_title else "JOB ALERT"
        
        # Clean company name: remove commas, colons and make upper
        company_clean = re.sub(r"[^a-zA-Z0-9\s\-&]", "", str(company_name)).strip().upper()
        # Cap length to keep layout neat
        if len(company_clean) > 30:
            company_clean = company_clean[:28] + ".."
            
        draw.text((width//2, 245), company_clean, font=comp_font, fill=(255, 255, 255), anchor="mm")
        
        # Draw Vacancies Badge centered at the bottom (Y = 300)
        vacancies_text = "Apply Now"
        if vacancies and str(vacancies).lower() not in ("not mentioned", "n/a", ""):
            vacancies_text = str(vacancies).strip()
            if not vacancies_text.lower().endswith("posts") and not vacancies_text.lower().endswith("vacancies"):
                vacancies_text = f"Vacancies: {vacancies_text}"
        
        try:
            text_w = draw.textlength(vacancies_text, font=badge_font)
        except Exception:
            text_w = len(vacancies_text) * 9
            
        bx_w = int(text_w + 24)
        bx_h = 36
        bx_x = (width - bx_w) // 2
        bx_y = 300
        
        try:
            # Emerald green badge
            draw.rounded_rectangle(
                [(bx_x, bx_y), (bx_x + bx_w, bx_y + bx_h)],
                radius=18,
                fill=(16, 185, 129)
            )
            draw.text(
                (width // 2, bx_y + bx_h // 2),
                vacancies_text,
                font=badge_font,
                fill=(255, 255, 255),
                anchor="mm"
            )
        except Exception as e:
            print(f"[BANNER] Warning: could not draw vacancy badge: {e}")

    else:
        # Government/No-Logo layout (original text banner)
        vacancies_text = ""
        vacancies_y_top = height - 55
        if vacancies and str(vacancies).lower() not in ("not mentioned", "n/a", ""):
            vacancies_text = str(vacancies).strip()
            if not vacancies_text.lower().endswith("posts") and not vacancies_text.lower().endswith("vacancies"):
                vacancies_text = f"Vacancies: {vacancies_text}"
                
            try:
                text_w = draw.textlength(vacancies_text, font=badge_font)
            except Exception:
                text_w = len(vacancies_text) * 8
            
            bx_w = int(text_w + 24)
            bx_h = 30
            bx_x = (width - bx_w) // 2
            bx_y = height - 60
            vacancies_y_top = bx_y
            
            try:
                draw.rounded_rectangle(
                    [(bx_x, bx_y), (bx_x + bx_w, bx_y + bx_h)],
                    radius=15,
                    fill=(16, 185, 129)
                )
                draw.text(
                    (width // 2, bx_y + bx_h // 2),
                    vacancies_text,
                    font=badge_font,
                    fill=(255, 255, 255),
                    anchor="mm"
                )
            except Exception as e:
                print(f"[BANNER] Warning: could not draw vacancy badge: {e}")

        # Wrap and fit text for Govt Jobs
        title_y_start = 80
        max_title_height = vacancies_y_top - title_y_start - 10
        
        font_size = 40
        lines = []
        selected_font = None
        
        while font_size >= 16:
            try:
                selected_font = get_best_font(font_size, bold=True)
            except Exception:
                selected_font = ImageFont.load_default()
                
            words = job_title.split()
            lines = []
            current_line = []
            for word in words:
                current_line.append(word)
                try:
                    w = draw.textlength(" ".join(current_line), font=selected_font)
                except Exception:
                    w = len(" ".join(current_line)) * (font_size * 0.6)
                    
                if w > width - 120:
                    lines.append(" ".join(current_line[:-1]))
                    current_line = [word]
            lines.append(" ".join(current_line))
            
            line_height = font_size + 8
            total_height = len(lines) * line_height
            
            if total_height <= max_title_height:
                break
            font_size -= 2

        line_height = font_size + 8
        total_height = len(lines) * line_height
        y_text = title_y_start + (max_title_height - total_height) // 2 + (font_size // 2)
        
        for line in lines:
            draw.text((width//2, y_text), line, font=selected_font, fill=(255, 255, 255), anchor="mm")
            y_text += line_height

    # Save as high-quality WebP (quality=85 to prevent blurriness)
    base.save(output_path, "WEBP", quality=85)
    print(f"Banner generated: {output_path} ({os.path.getsize(output_path)//1024} KB)")
    return output_path

if __name__ == "__main__":
    create_job_banner("CRPF Constable Technical & Tradesman Recruitment 2026", "test_banner.webp")
