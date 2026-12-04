import os
from PIL import ImageFont

def get_best_font(size=20, bold=False):
    """
    Finds and loads the best available TrueType font on the system.
    Falls back to ImageFont.load_default() if no TTF font is found.
    """
    # Common system fonts to try
    font_paths = []
    
    if os.name == 'nt':
        # Windows standard fonts
        if bold:
            font_paths.extend([
                "C:\\Windows\\Fonts\\arialbd.ttf",
                "C:\\Windows\\Fonts\\segoeuib.ttf",
                "C:\\Windows\\Fonts\\calibrib.ttf",
            ])
        else:
            font_paths.extend([
                "C:\\Windows\\Fonts\\arial.ttf",
                "C:\\Windows\\Fonts\\segoeui.ttf",
                "C:\\Windows\\Fonts\\calibri.ttf",
            ])
    else:
        # Linux/macOS standard fonts
        if bold:
            font_paths.extend([
                # Linux (Debian/Ubuntu/Alpine)
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
                "/usr/share/fonts/fonts-go/Go-Bold.ttf",
                # macOS
                "/Library/Fonts/Arial Bold.ttf",
                "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ])
        else:
            font_paths.extend([
                # Linux
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
                "/usr/share/fonts/fonts-go/Go.ttf",
                # macOS
                "/Library/Fonts/Arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/System/Library/Fonts/Helvetica.ttc",
            ])

    # Try hardcoded candidate paths
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue

    # Fallback: search recursively in /usr/share/fonts on Linux/macOS
    if os.name != 'nt':
        search_dirs = ["/usr/share/fonts", "/Library/Fonts", "/System/Library/Fonts"]
        for search_dir in search_dirs:
            if os.path.exists(search_dir):
                for root, _, files in os.walk(search_dir):
                    for file in files:
                        if file.endswith(".ttf"):
                            try:
                                font_path = os.path.join(root, file)
                                return ImageFont.truetype(font_path, size)
                            except Exception:
                                continue

    # Last resort fallback (ignores size, but ensures program doesn't crash)
    return ImageFont.load_default()
