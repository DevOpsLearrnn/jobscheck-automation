import sys

# Force IPv4 socket resolution
try:
    import src.utils.ipv4_patch
except ImportError:
    try:
        import ipv4_patch
    except ImportError:
        pass

# Reconfigure stdout/stderr to support Unicode (UTF-8) on Windows
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

import argparse
from main import process_links
from src.scraper import (
    get_competitor_latest_job_links, get_fja_latest_job_links, 
    get_rr_latest_job_links, get_gulf_job_links, get_career_page_links,
    get_jagran_josh_links, get_indgovtjobs_links,
    get_sarkariexam_links, get_govtjobs_india_links, get_careerpower_links,
    get_private_india_links, get_parexel_job_links, get_linkedin_job_links,
    get_admit_card_links, get_result_links, get_answer_key_links, get_syllabus_links
)
import os
import traceback

def run_competitor_automation():
    parser = argparse.ArgumentParser(description="JobsCheck Automation Runner")
    parser.add_argument(
        "--mode", choices=["all", "private", "gulf", "career", "updates"], default="all",
        help="all=govt jobs, private=private jobs, gulf=Gulf/Middle-East jobs, career=Company career page APIs, updates=Admit Card/Results/Answer Key/Syllabus"
    )
    parser.add_argument(
        "--source",
        choices=[
            # Private mode
            "all", "parexel", "linkedin", "careers",
            # Gulf mode
            "linkedin_gulf",   # LinkedIn with Gulf city filters (Dubai, Riyadh, Doha...)
        ],
        default="all",
        help="Source to use. Gulf mode: linkedin_gulf. For eMigrate, use run_emigrate.py instead."
    )
    parser.add_argument(
        "--limit", type=int, default=5,
        help="Max number of jobs to post (0 = no limit)"
    )
    args = parser.parse_args()
    
    mode = args.mode
    source = args.source
    
    try:
        print(f"Starting JobsCheck Automation [MODE: {mode.upper()}]...")
        links = []
        
        # ── GOVERNMENT JOBS ──────────────────────────────────────────
        if mode == "all":
            l_val = args.limit if args.limit > 0 else 100
            print(">>> Searching SarkariResult...", flush=True)
            links.extend(get_competitor_latest_job_links(limit=l_val))
            print(">>> Searching FreeJobAlert...", flush=True)
            links.extend(get_fja_latest_job_links(limit=l_val))
            print(">>> Searching RojgarResult...", flush=True)
            links.extend(get_rr_latest_job_links(limit=l_val))
            print(">>> Searching JagranJosh...", flush=True)
            links.extend(get_jagran_josh_links(limit=l_val))
            print(">>> Searching IndGovtJobs...", flush=True)
            links.extend(get_indgovtjobs_links(limit=l_val))
            print(">>> Searching SarkariExam...", flush=True)
            links.extend(get_sarkariexam_links(limit=l_val))
            print(">>> Searching CareerPower...", flush=True)
            links.extend(get_careerpower_links(limit=l_val))
            print(">>> Searching GovtJobsIndia...", flush=True)
            links.extend(get_govtjobs_india_links(limit=l_val))
        
        # ── PRIVATE JOBS ─────────────────────────────────────────────
        if mode == "private":
            print(f">>> Searching Private Jobs [SOURCE: {source.upper()}]...", flush=True)
            l_val = args.limit if args.limit > 0 else 100
            li_val = 5 if args.limit == 0 else (args.limit if args.limit > 0 else 5)
            if source == "all":
                print(">>> Searching Parexel Careers...", flush=True)
                links.extend(get_parexel_job_links(limit=l_val))
                print(">>> Searching LinkedIn Jobs...", flush=True)
                links.extend(get_linkedin_job_links(limit=li_val))
                print(">>> Searching Corporate Career Pages...", flush=True)
                links.extend(get_career_page_links(limit=l_val))
            elif source == "parexel":
                links.extend(get_parexel_job_links(limit=l_val))
            elif source == "linkedin":
                links.extend(get_linkedin_job_links(limit=li_val))
            elif source == "careers":
                links.extend(get_career_page_links(limit=l_val))
            
        # ── GULF JOBS ─────────────────────────────────────────────────
        # Sources:
        #   linkedin_gulf → LinkedIn public search with Gulf city/location filters
        #   all           → linkedin_gulf (default, most reliable)
        #   For eMigrate.gov.in → use separate run_emigrate.py (copy-paste tool)
        if mode == "gulf":
            l_val = args.limit if args.limit > 0 else 100
            li_val = 5 if args.limit == 0 else (args.limit if args.limit > 0 else 5)
            try:
                from src.scrapers.gulf_scraper import get_linkedin_gulf_links, get_all_gulf_links
            except ImportError as ie:
                print(f"[WARN] Gulf scraper import failed: {ie}")
                links.extend(get_gulf_job_links(limit=l_val))
            else:
                print(f">>> Gulf Jobs [SOURCE: {source.upper()}]", flush=True)
                print(">>> LinkedIn Gulf Locations (Dubai / Riyadh / Doha / Kuwait)...", flush=True)
                links.extend(get_linkedin_gulf_links(limit=li_val))
        
        # ── COMPANY CAREER JOBS ───────────────────────────────────────
        if mode == "career":
            print(">>> Running Company Career Page APIs automation...", flush=True)
            try:
                import subprocess
                cmd = [sys.executable, "run_career.py"]
                if args.limit > 0:
                    cmd.extend(["--limit", str(args.limit)])
                subprocess.run(cmd, check=True)
            except Exception as e:
                print(f"[ERROR] Failed to run company career postings: {e}")
            return

        # ── GOVT UPDATES (Admit Card, Results, Answer Key, Syllabus) ──
        if mode == "updates":
            l_val = args.limit if args.limit > 0 else 10
            print(">>> [UPDATES] Searching Admit Cards...", flush=True)
            links.extend(get_admit_card_links(limit=l_val))
            print(">>> [UPDATES] Searching Results...", flush=True)
            links.extend(get_result_links(limit=l_val))
            print(">>> [UPDATES] Searching Answer Keys...", flush=True)
            links.extend(get_answer_key_links(limit=l_val))
            print(">>> [UPDATES] Searching Syllabus...", flush=True)
            links.extend(get_syllabus_links(limit=l_val))
            
        # ── RUN ──────────────────────────────────────────────────────
        if not links:
            print(f"[X] No links found for mode: {mode}", flush=True)
        else:
            # Filter unique
            links = list(dict.fromkeys(links))
            print(f"\n[TOTAL] Found {len(links)} unique links. Starting extraction...", flush=True)
            limit_val = args.limit if args.limit > 0 else None
            process_links(links, limit=limit_val, is_update_mode=(mode == "updates"))
            
    except Exception:
        print(f"\n[CRITICAL ERROR] The script crashed:")
        print(traceback.format_exc())
    finally:
        print("\nScript finished.")

if __name__ == "__main__":
    run_competitor_automation()
