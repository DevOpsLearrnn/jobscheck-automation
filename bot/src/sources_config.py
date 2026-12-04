'''Configuration for Jobscheck source tiers and priorities'''

# Tier 1 – Official Government Sources (Highest Priority)
GOVERNMENT_SOURCES = [
    {
        "country": "UAE",
        "name": "UAE Government Jobs",
        "base_url": "https://www.government.ae/en/search/jobs",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "UAE",
        "name": "MOHRE Careers UAE",
        "base_url": "https://www.mohre.gov.ae/en/jobs",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "Saudi Arabia",
        "name": "Jadarat Saudi Jobs",
        "base_url": "https://jadarat.sa/en/jobs",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "Qatar",
        "name": "Qatar Government Careers",
        "base_url": "https://www.qatarcareers.gov.qa/en/search",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "Oman",
        "name": "Oman Jobs Portal",
        "base_url": "https://omanjobs.gov.om/en",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "Bahrain",
        "name": "Bahrain Government Jobs",
        "base_url": "https://jobs.bahrain.bh/en",
        "priority": 5,
        "type": "government",
    },
    {
        "country": "Kuwait",
        "name": "Kuwait Government Portal",
        "base_url": "https://www.kuwaitjobs.gov.kw/en",
        "priority": 5,
        "type": "government",
    },
]

# Tier 2 – Gulf Private Job Portals (High Volume)
PRIVATE_GULF_SOURCES = [
    {"name": "Bayt", "base_url": "https://www.bayt.com/en/gulf/", "priority": 4, "type": "private"},
    {"name": "Naukrigulf", "base_url": "https://www.naukrigulf.com/", "priority": 4, "type": "private"},
    {"name": "GulfTalent", "base_url": "https://www.gulftalent.com/", "priority": 4, "type": "private"},
    {"name": "ArabJobs", "base_url": "https://www.arabjobs.com/", "priority": 4, "type": "private"},
    {"name": "Gulf Careers", "base_url": "https://www.gulfcareers.com/", "priority": 4, "type": "private"},
]

# Tier 3 – Official Company Career Pages (Premium Content)
COMPANY_CAREER_SOURCES = [
    {"name": "Aramco Careers", "base_url": "https://www.aramco.com/en/careers", "priority": 5, "type": "company"},
    {"name": "Emirates Careers", "base_url": "https://www.emiratesgroupcareers.com/", "priority": 5, "type": "company"},
    {"name": "Qatar Airways Careers", "base_url": "https://careers.qatarairways.com/", "priority": 5, "type": "company"},
    {"name": "ADNOC Careers", "base_url": "https://www.adnoc.ae/en/careers", "priority": 5, "type": "company"},
    {"name": "NEOM Careers", "base_url": "https://www.neom.com/en-us/careers", "priority": 5, "type": "company"},
]

# Tier 4 – Verified Recruitment Agent Sources (Broker/Agency)
AGENT_SOURCES = [
    {"name": "eMigrate", "base_url": "https://emigrate.gov.in/", "priority": 4, "type": "agent"},
    {"name": "Registered Agent Directory", "base_url": "https://ra-directory.mea.gov.in/", "priority": 4, "type": "agent"},
]

# Consolidated list used by the scheduler – ordered by priority (high to low)
ALL_SOURCES = (
    GOVERNMENT_SOURCES +
    PRIVATE_GULF_SOURCES +
    COMPANY_CAREER_SOURCES +
    AGENT_SOURCES
)

def get_source_by_name(name: str):
    """Return the source dict matching *name* or ``None`` if not found."""
    for src in ALL_SOURCES:
        if src["name"].lower() == name.lower():
            return src
    return None
