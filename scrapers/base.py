from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class JobListing:
    platform: str
    title: str
    company: str
    url: str
    description: str = ""
    salary: str = ""


class BaseScraper(ABC):
    """Abstract base class for all job scrapers."""

    platform: str = "unknown"

    @abstractmethod
    async def scrape(self) -> list[JobListing]:
        """Scrape job listings and return a list of JobListing objects."""
        pass

    def matches_criteria(self, title: str, description: str = "") -> bool:
        """Check if a job matches our search criteria."""
        from config import EXCLUDE_TITLE_KEYWORDS, BLACKLIST_COMPANIES

        title_lower = title.lower()

        # Exclude by title keywords
        for kw in EXCLUDE_TITLE_KEYWORDS:
            if kw.lower() in title_lower:
                return False

        return True
