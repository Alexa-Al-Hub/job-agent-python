import os
from dotenv import load_dotenv

load_dotenv()

# API Keys
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Credentials
LINKEDIN_EMAIL = os.getenv("LINKEDIN_EMAIL")
LINKEDIN_PASSWORD = os.getenv("LINKEDIN_PASSWORD")
GLASSDOOR_EMAIL = os.getenv("GLASSDOOR_EMAIL")
GLASSDOOR_PASSWORD = os.getenv("GLASSDOOR_PASSWORD")

# Agent settings
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
MAX_APPLICATIONS_PER_DAY = int(os.getenv("MAX_APPLICATIONS_PER_DAY", "10"))

# Search criteria
SEARCH_KEYWORDS = [
    ".NET developer",
    "C# developer",
    "Backend .NET",
    "ASP.NET Core developer",
]

EXPERIENCE_YEARS = 4
TARGET_LEVEL = "middle"

# Location
REMOTE_ONLY = True
MARKETS = ["ukraine", "us", "international"]

# Filters
EXCLUDE_TITLE_KEYWORDS = ["senior", "lead", "principal", "architect", "junior", "intern"]
MUST_INCLUDE_KEYWORDS = []  # At least one must be in description if set
BONUS_KEYWORDS = []  # No domain preference — accept all

# Blacklisted companies (add as needed)
BLACKLIST_COMPANIES = []

# Salary range (USD, for US market filtering)
MIN_SALARY_USD = 80000
MAX_SALARY_USD = 150000

# Rate limiting
MIN_DELAY_SECONDS = 3
MAX_DELAY_SECONDS = 8
DELAY_BETWEEN_APPLICATIONS = 30  # seconds between apply actions

# Paths
BASE_CV_PATH = os.path.join(os.path.dirname(__file__), "cv", "base_cv.docx")
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "output", "tailored_cvs")
DB_PATH = os.path.join(os.path.dirname(__file__), "storage", "jobs.db")
LOG_PATH = os.path.join(os.path.dirname(__file__), "logs", "agent.log")
