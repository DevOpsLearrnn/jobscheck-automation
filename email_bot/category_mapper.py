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

# Base — always added to every govt job post
BASE_CATEGORIES = ["All India Govt Jobs"]

# Education → list of matching WP category names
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
        ["B.E./B.Tech", "Graduation Jobs"],
    ),
    (
        ["degree", "graduate", "graduation", "b.sc", "bsc", "b.a",
         " ba ", "b.com", "bcom", "llb", "b.ed", "bed",
         "any degree", "any graduate", "bachelor"],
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
         "home based", "virtual", "online work"],
        ["Work From Home"],
    ),
    (
        ["private", "mnc", "corporation", "pvt", "company",
         "startup", "industry", "it company"],
        ["Private Jobs"],
    ),
    (
        ["dubai", "uae", "qatar", "oman", "kuwait", "saudi", "middle east",
         "bahrain", "doha", "riyadh", "abu dhabi", "gulf"],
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
]

# Add "Fresher Jobs" for all education levels where experience is NOT required
FRESHER_KEYWORDS = ["fresher", "no experience", "0 year", "0-1 year",
                    "fresh graduate", "10th", "12th", "iti"]


def get_categories(qualification_text: str, job_title: str = "", job_type: str = "", is_private: bool = False, is_gulf: bool = False, post_type: str = "RECRUITMENT") -> list:
    """
    Returns a deduplicated list of EXACT WordPress category names.
    Isolates Results, Admit Cards, and Syllabus into single-category posts.
    """
    # Sterilize inputs to avoid NoneType errors
    qualification_text = str(qualification_text or "")
    job_title = str(job_title or "")
    job_type = str(job_type or "")
    post_type = str(post_type or "RECRUITMENT")

    combined = f"{qualification_text} {job_title} {job_type}".lower()
    title_lower = job_title.lower()
    
    # 0. EXCLUSIVE CATEGORY CHECK (Isolation Logic)
    is_result_type = post_type == "RESULT"
    is_result_title = any(kw in title_lower for kw in ["result", "score card", "merit list", "selection list", "cutoff", "marks"])
    has_recruitment_keywords = any(kw in title_lower for kw in ["recruitment", "apply online", "vacancy", "vacancies", "bharti", "online form"])
    is_coming_soon = "coming soon" in combined or "coming soon" in title_lower

    if (is_result_type or is_result_title) and not has_recruitment_keywords:
        if not is_coming_soon:
            print(f"[CATS] Exclusive Category Detected: Results. Isolating.")
            return ["Results"]

    # ADMIT CARD LOGIC
    is_admit_type = post_type == "ADMIT_CARD"
    is_admit_title = any(kw in title_lower for kw in ["admit card", "hall ticket", "exam city", "exam date", "call letter"])
    
    if (is_admit_type or is_admit_title) and not has_recruitment_keywords:
        print(f"[CATS] Exclusive Category Detected: Admit Cards. Isolating.")
        return ["Admit Cards"]

    # SYLLABUS LOGIC
    is_syllabus_type = post_type == "SYLLABUS"
    is_syllabus_title = any(kw in title_lower for kw in ["syllabus", "exam pattern"])
    
    if (is_syllabus_type or is_syllabus_title) and not has_recruitment_keywords:
        print(f"[CATS] Exclusive Category Detected: Syllabus. Isolating.")
        return ["Syllabus"]

    # Standard Job Mapping Logic
    result = set(BASE_CATEGORIES)
    if is_private: result.add("Private Jobs")
    if is_gulf: result.add("Gulf Jobs")
    
    qual_lower = qualification_text.lower()

    # 1. Education-based categories
    edu_found = False
    for keywords, cats in EDUCATION_MAP:
        if any(kw in qual_lower for kw in keywords):
            edu_found = True
            for c in cats:
                result.add(c)

    # 2. Job-type-based categories
    for keywords, cats in JOB_TYPE_MAP:
        # Avoid adding "Results" or "Admit Cards" categories here if it's a RECRUITMENT post
        if post_type == "RECRUITMENT" and any(kw in cats for kw in ["Results", "Admit Cards", "Syllabus"]):
            continue
            
        if any(kw in combined for kw in keywords):
            for c in cats:
                result.add(c)

    # 3. Fresher Jobs — add if entry-level keywords found
    if any(kw in combined for kw in FRESHER_KEYWORDS):
        result.add("Fresher Jobs")

    # 4. If no education match at all, default to Fresher Jobs
    if not edu_found:
        result.add("Fresher Jobs")

    # 5. Gulf/Private Jobs — skip "All India Govt Jobs" if it's not a Govt Job
    if "Gulf Jobs" in result or "Private Jobs" in result:
        result.discard("All India Govt Jobs")

    # 6. Final cleanup: 
    if post_type == "RECRUITMENT":
        result.discard("Results")
        result.discard("Admit Cards")
        result.discard("Syllabus")
        
    if is_coming_soon:
        result.discard("Results")
        result.discard("Admit Cards")

    # Return as list — base categories first
    ordered = list(BASE_CATEGORIES)
    for c in sorted(result - set(BASE_CATEGORIES)):
        ordered.append(c)
    return ordered
