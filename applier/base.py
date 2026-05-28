from abc import ABC, abstractmethod


class BaseApplier(ABC):
    """Abstract base class for job application automation."""

    platform: str = "unknown"

    @abstractmethod
    async def apply(self, job_url: str, cv_path: str) -> bool:
        """
        Apply to a job.
        Returns True if application was submitted successfully.
        """
        pass
