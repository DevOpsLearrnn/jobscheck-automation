"""
category_mapper.py
Maps job data to EXACT WordPress category names from jobscheck.in

ACTUAL WORDPRESS CATEGORIES:
  10th Pass, 12th Pass, Admit Cards, All India Govt Jobs,
  Banking Jobs, Central Govt Jobs / PSU, Defence Jobs,
  Fresher Jobs, Graduation Jobs, Post Graduation,
  Private Jobs, Railway Jobs, Results, Work From Home,
  B.E./B.Tech, Diploma
"""

# Base — always added to every govt job post
BASE_CATEGORIES = ["All India Govt Jobs"]

# Education → list of matching WP category names (required → higher eligible)
EDUCATION_MAP = [
    (
        ["phd", "ph.d", "doctorate", "m.tech", "mtech", "m.e.", "m.sc",
         "msc", "ma ", "mba", "m.com", "mcom", "post graduate",
         "postgraduate", "master's", "master degree"],
        ["Post Graduation"],
    ),
    (
        ["b.tech", "btech", "b.e.", " be ", "engineering degree",
         "engineering graduate", "gate", "b.e "],
        ["B.E./B.Tech", "Graduation Jobs", "Post Graduation"],
    ),
    (
        ["degree", "graduate", "graduation", "b.sc", "bsc", "b.a",
         " ba ", "b.com", "bcom", "llb", "b.ed", "bed",
         "any degree", "any graduate", "bachelor"],
        ["Graduation Jobs", "Post Graduation"],
    ),
    (
        ["diploma", "iti ", "i.t.i", "polytechnic", "vocational",
         "ncvt", "scvt", "trade certificate"],
        ["Diploma", "12th Pass", "Graduation Jobs", "Post Graduation"],
    ),
    (
        ["12th", "12 th", "intermediate", "higher secondary",
         "senior secondary", "hsc", "plus two", "+2", "puc"],
        ["12th Pass", "Graduation Jobs", "Post Graduation"],
    ),
    (
        ["10th", "10 th", "matriculation", "matric", "ssc",
         "secondary", "high school"],
        ["10th Pass", "12th Pass", "Graduation Jobs", "Post Graduation"],
    ),
    (
        ["8th", "8 th", "middle school", "class 8"],
        ["10th Pass", "12th Pass", "Graduation Jobs", "Post Graduation"],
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
         "home based", "virtual", "online work"],
        ["Work From Home"],
    ),
    (
        ["private", "mnc", "corporation", "pvt", "company",
         "startup", "industry", "it company"],
        ["Private Jobs"],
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
]

# Add "Fresher Jobs" for all education levels where experience is NOT required
FRESHER_KEYWORDS = ["fresher", "no experience", "0 year", "0-1 year",
                    "fresh graduate", "10th", "12th", "iti"]


def get_categories(qualification_text: str, job_title: str = "", job_type: str = "") -> list:
    """
    Returns a deduplicated list of EXACT WordPress category names.
    Isolates Results, Admit Cards, and Syllabus into single-category posts.
    """
    combined = f"{qualification_text} {job_title} {job_type}".lower()
    
    # 0. EXCLUSIVE CATEGORY CHECK (Isolation Logic)
    exclusive_map = [
        (["result", "score card", "merit list", "selection list", "cutoff", "marks"], "Results"),
        (["admit card", "hall ticket", "exam city", "exam date", "call letter"], "Admit Cards"),
        (["syllabus", "exam pattern"], "Syllabus")
    ]
    
    for keywords, category in exclusive_map:
        if any(kw in combined for kw in keywords):
            print(f"[CATS] Exclusive Category Detected: {category}. Isolating.")
            return [category]

    # Standard Job Mapping Logic
    result = set(BASE_CATEGORIES)
    qual_lower = qualification_text.lower()

    # 1. Education-based categories
    edu_cats = []
    for keywords, cats in EDUCATION_MAP:
        if any(kw in qual_lower for kw in keywords):
            edu_cats = cats
            break   # Take the FIRST (highest) match

    for c in edu_cats:
        result.add(c)

    # 2. Job-type-based categories
    for keywords, cats in JOB_TYPE_MAP:
        if any(kw in combined for kw in keywords):
            for c in cats:
                result.add(c)

    # 3. Fresher Jobs — add if entry-level keywords found
    if any(kw in combined for kw in FRESHER_KEYWORDS):
        result.add("Fresher Jobs")

    # 4. If no education match at all, default to Fresher Jobs
    if not edu_cats:
        result.add("Fresher Jobs")

    # Return as list — base categories first
    ordered = list(BASE_CATEGORIES)
    for c in sorted(result - set(BASE_CATEGORIES)):
        ordered.append(c)
    return ordered
