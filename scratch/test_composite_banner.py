import os
import sys

# Add bot to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from bot.src.banner_gen import create_job_banner

logo_path = os.path.join(os.path.dirname(__file__), "..", "bot", "logos", "Flipkart_fav_6faa1fd3.png")
title = "Flipkart Software Engineer Development Lead Recruitment 2026"
vacancies = "350 Posts"

output_path = os.path.join(os.path.dirname(__file__), "test_composite_banner.webp")
create_job_banner(title, output_path, logo_path=logo_path, vacancies=vacancies)
print(f"Generated test banner at: {output_path}")
