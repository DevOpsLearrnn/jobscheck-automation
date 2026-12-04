"""
category_mapper.py
Maps job data to EXACT WordPress category names from jobscheck.in

ACTUAL WORDPRESS CATEGORIES:
  10th Pass, 12th Pass, Admit Cards, All India Govt Jobs,
  Banking Jobs, Central Govt Jobs / PSU, Defence Jobs,
  Fresher Jobs, Graduation Jobs, Post Graduation,
  Private Jobs, Railway Jobs, Results, Work From Home

EDUCATION HIERARCHY:
  Post Grad → Graduation Jobs + 12th Pass + 10th Pass
  Graduation/BSc/BA/BCom → Graduation Jobs + 12th Pass + 10th Pass
  Engineering/BTech → Graduation Jobs + 12th Pass + 10th Pass
  ITI/Diploma → 12th Pass + 10th Pass
  12th Pass → 12th Pass + 10th Pass
  10th Pass → 10th Pass

JOB TYPE EXTRAS (added on top of education):
  Banking/Bank/IBPS/SBI/RBI → Banking Jobs
  Railway/RRB/RRC → Railway Jobs
  Defence/Army/Navy/Air Force/CRPF/BSF/CISF/Police → Defence Jobs
  PSU/Central Govt → Central Govt Jobs / PSU
  Remote/WFH/TELE → Work From Home
  Private/MNC → Private Jobs
"""

import re

# Base — always added to every govt job post
BASE_CATEGORIES = ["All India Govt Jobs"]

# Education → list of matching WP category names
EDUCATION_MAP = [
    (
        ["phd", "ph.d", "doctorate", "m.tech", "mtech", "m.e.", "m.sc",
         "msc", "ma ", "mba", "m.com", "mcom", "post graduate",
         "postgraduate", "master's", "master degree", "md", "m.d.", "ms", "m.s.", "dm", "d.m.", "mch", "m.ch."],
        ["Post Graduation"],
    ),
    (
        ["b.tech", "btech", "b.e.", " be ", "engineering degree",
         "engineering graduate", "gate", "b.e "],
        ["B.E./B.Tech", "Graduation Jobs"],
    ),
    (
        ["degree", "graduate", "graduation", "b.sc", "bsc", "b.a",
         " ba ", "b.com", "bcom", "llb", "b.ed", "bed",
         "any degree", "any graduate", "bachelor", "mbbs", "m.b.b.s.", "bds", "b.d.s.", "bams", "bhms", "pharm", "b.pharm", "bpharm", "pharma"],
        ["Graduation Jobs"],
    ),
    (
        ["diploma", "iti ", "i.t.i", "polytechnic", "vocational",
         "ncvt", "scvt", "trade certificate"],
        ["Diploma"],
    ),
    (
        ["12th", "12 th", "intermediate", "higher secondary",
         "senior secondary", "hsc", "plus two", "+2", "puc"],
        ["12th Pass"],
    ),
    (
        ["10th", "10 th", "matriculation", "matric", "ssc",
         "secondary", "high school"],
        ["10th Pass"],
    ),
    (
        ["8th", "8 th", "middle school", "class 8"],
        ["10th Pass"],
    ),
]

# Job type keywords → extra WP categories to add
JOB_TYPE_MAP = [
    (
        ["bank", "banking", "ibps", "sbi", "rbi", "nabard",
         "financial", "finance", "nsdl", "sidbi"],
        ["Banking Jobs"],
    ),
    (
        ["railway", "rrb", "rrc", "rail", "indian railways",
         "metro rail", "dmrc", "nmrc"],
        ["Railway Jobs"],
    ),
    (
        ["army", "navy", "air force", "defence", "defense",
         "crpf", "bsf", "cisf", "itbp", "ssb", "capf", "nda",
         "cds", "military", "soldier", "constable", "police",
         "agniveer", "agnivath", "paramilitary"],
        ["Defence Jobs"],
    ),
    (
        ["psu", "public sector", "central govt", "ministry",
         "bharat petroleum", "bpcl", "hpcl", "ongc", "sail",
         "ntpc", "nhpc", "npcil", "bharatnet", "nalco", "gail",
         "coal india", "ncl", "secl", "bccl", "aai", "airport"],
        ["Central Govt Jobs / PSU"],
    ),
    (
        ["work from home", "remote", "wfh", "telecommute",
         "home based", "virtual", "online work", "work at home", "fully remote"],
        ["Work From Home"],
    ),
    (
        ["part time", "part-time", "parttime", "part time job"],
        ["Part Time Jobs"],
    ),
    (
        ["internship", "intern", "trainee", "apprentice", "summer intern"],
        ["Internship"],
    ),
    (
        ["bpo", "customer support", "customer service", "chat support", "call center", "telecaller", "customer care"],
        ["BPO / Customer Support"],
    ),
    (
        ["sales", "business development", "bde", "bdm", "telesales", "marketing", "digital marketing", "seo"],
        ["Sales & Marketing"],
    ),
    (
        ["software", "developer", "programmer", "coder", "it job", "tech job", "data analyst", "frontend", "backend", "full stack"],
        ["IT & Software"],
    ),
    (
        ["hr", "human resources", "recruitment", "recruiter", "talent acquisition"],
        ["HR Jobs"],
    ),
    (
        ["data entry", "back office", "typist", "clerk", "admin", "data processing"],
        ["Data Entry & Back Office"],
    ),
    (
        ["accountant", "finance", "account", "ca", "chartered accountant", "auditor"],
        ["Finance & Accounting"],
    ),
    (
        ["private", "mnc", "corporation", "pvt", "company",
         "startup", "industry", "it company"],
        ["Private Jobs"],
    ),
    (
        ["dubai", "uae", "qatar", "oman", "kuwait", "saudi", "middle east",
         "bahrain", "doha", "riyadh", "abu dhabi", "gulf", "neom", "aramco",
         "adnoc", "emirates airline", "naukrigulf", "gulftalent"],
        ["Gulf Jobs"],
    ),
    (
        ["result", "score card", "merit list", "selection list", "cutoff", "cut-off", "marks"],
        ["Results"],
    ),
    (
        ["admit card", "hall ticket", "exam city", "exam date", "call letter"],
        ["Admit Cards"],
    ),
    (
        ["syllabus", "exam pattern", "selection criteria"],
        ["Syllabus"],
    ),
    (
        ["bihar", "patna", "bpsc", "btsce", "bssc"],
        ["Bihar Jobs"],
    ),
    (
        ["uttar pradesh", "uttarpradesh", "uppsc", "upsssc", "lucknow", "noida", "kanpur"],
        ["Uttar Pradesh"],
    ),
    (
        ["jharkhand", "ranchi", "jpsc", "jssc"],
        ["Jharkhand"],
    ),
]

# Add "Fresher Jobs" for all education levels where experience is NOT required
FRESHER_KEYWORDS = ["fresher", "no experience", "0 year", "0-1 year",
                    "fresh graduate", "10th", "12th", "iti"]

def is_keyword_in_text(kw, text):
    kw_clean = kw.strip().lower()
    if len(kw_clean) <= 4:
        # Short keyword: check with word boundaries to avoid false substring matches
        pattern = rf"\b{re.escape(kw_clean)}\b"
        return bool(re.search(pattern, text))
    else:
        # Long keyword: standard substring check
        return kw_clean in text

def get_categories(qualification_text: str, job_title: str = "", job_type: str = "", is_private: bool = False, is_gulf: bool = False, post_type: str = "RECRUITMENT", is_wfh: bool = False, is_part_time: bool = False) -> list:
    """
    Returns a deduplicated list of EXACT WordPress category names.
    Maps Admit Cards, Results, and Syllabus with Department/State tags,
    and assigns education levels to all jobs (including Private/Gulf).
    """
    # Sterilize inputs to avoid NoneType errors
    qualification_text = str(qualification_text or "")
    job_title = str(job_title or "")
    job_type = str(job_type or "")
    post_type = str(post_type or "RECRUITMENT")

    combined = f"{qualification_text} {job_title} {job_type}".lower()
    title_lower = job_title.lower()
    
    # 0. IDENTIFY UPDATE TYPES (Admit Cards, Results, Syllabus)
    is_result_type = post_type in ["RESULT", "ANSWER_KEY"]
    is_result_title = any(is_keyword_in_text(kw, title_lower) for kw in ["result", "score card", "merit list", "selection list", "cutoff", "marks", "answer key"])
    has_recruitment_keywords = any(is_keyword_in_text(kw, title_lower) for kw in ["apply online", "vacancy", "vacancies", "bharti", "online form"])
    is_coming_soon = "coming soon" in combined or "coming soon" in title_lower

    is_result = (is_result_type or is_result_title) and not has_recruitment_keywords and not is_coming_soon
    
    is_admit_type = post_type == "ADMIT_CARD"
    is_admit_title = any(is_keyword_in_text(kw, title_lower) for kw in ["admit card", "hall ticket", "exam city", "exam date", "call letter"])
    is_admit = (is_admit_type or is_admit_title) and not has_recruitment_keywords

    is_syllabus_type = post_type == "SYLLABUS"
    is_syllabus_title = any(is_keyword_in_text(kw, title_lower) for kw in ["syllabus", "exam pattern"])
    is_syllabus = (is_syllabus_type or is_syllabus_title) and not has_recruitment_keywords

    is_update = is_result or is_admit or is_syllabus

    result = set()

    # If it is an Admit Card, Result, or Syllabus (Update type)
    if is_update:
        if is_result:
            result.add("Results")
        if is_admit:
            result.add("Admit Cards")
        if is_syllabus:
            result.add("Syllabus")

        # Allow department/state tags to match, but exclude general govt categories
        allowed_update_cats = ["Railway Jobs", "Banking Jobs", "Defence Jobs", "Central Govt Jobs / PSU", "Bihar Jobs", "Uttar Pradesh", "Jharkhand"]
        for keywords, cats in JOB_TYPE_MAP:
            if any(is_keyword_in_text(kw, combined) for kw in keywords):
                for c in cats:
                    if c in allowed_update_cats:
                        result.add(c)
        return sorted(list(result))

    # Standard Job Mapping Logic (Recruitments)
    is_corporate_or_gulf = is_private or is_gulf
    if not is_corporate_or_gulf:
        result.update(BASE_CATEGORIES)
        
    if is_private:
        result.add("Private Jobs")
    if is_gulf:
        result.add("Gulf Jobs")
    if is_wfh:
        result.add("Work From Home")
    if is_part_time:
        result.add("Part Time Jobs")

    qual_lower = qualification_text.lower()

    # 1. Education-based categories — For ALL jobs (Govt, Private, Gulf)
    edu_found = False
    for keywords, cats in EDUCATION_MAP:
        if any(is_keyword_in_text(kw, qual_lower) for kw in keywords):
            edu_found = True
            for c in cats:
                result.add(c)

    # 2. Job-type-based categories
    for keywords, cats in JOB_TYPE_MAP:
        if cats == ["Results"] or cats == ["Admit Cards"] or cats == ["Syllabus"]:
            continue
        
        # Govt posts: DO NOT allow Private, BPO, Sales, IT, HR, Data Entry, Finance
        if not is_corporate_or_gulf:
            corporate_cats = [
                ["Private Jobs"], ["Internship"], ["BPO / Customer Support"], 
                ["Sales & Marketing"], ["IT & Software"], ["HR Jobs"], 
                ["Data Entry & Back Office"], ["Finance & Accounting"], ["Gulf Jobs"]
            ]
            if cats in corporate_cats:
                continue

        # Gulf posts: ONLY allow Gulf Jobs from JOB_TYPE_MAP, skip others
        if is_gulf and cats != ["Gulf Jobs"]:
            continue

        # Private posts: ONLY allow Private Jobs, Work From Home, Part Time from JOB_TYPE_MAP
        if is_private and not is_gulf:
            allowed_private = [
                ["Private Jobs"], ["Work From Home"], ["Part Time Jobs"], ["Internship"],
                ["BPO / Customer Support"], ["Sales & Marketing"], ["IT & Software"],
                ["HR Jobs"], ["Data Entry & Back Office"], ["Finance & Accounting"]
            ]
            if cats not in allowed_private:
                continue

        if any(is_keyword_in_text(kw, combined) for kw in keywords):
            for c in cats:
                result.add(c)

    # 3. Fresher Jobs — ONLY for Govt jobs
    if not is_corporate_or_gulf:
        if any(is_keyword_in_text(kw, combined) for kw in FRESHER_KEYWORDS):
            result.add("Fresher Jobs")

    # 4. If no education match at all, default to Fresher Jobs (Govt jobs only)
    if not edu_found and not is_corporate_or_gulf:
        result.add("Fresher Jobs")

    # Return as list — base categories first (only if applicable)
    ordered = []
    if not is_corporate_or_gulf:
        ordered = list(BASE_CATEGORIES)

    # Append other categories in alphabetical order
    for c in sorted(result - set(BASE_CATEGORIES)):
        ordered.append(c)

    return ordered

