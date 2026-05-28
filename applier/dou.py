import asyncio
import random
from loguru import logger
from applier.base import BaseApplier
from config import DRY_RUN


class DouApplier(BaseApplier):
    """
    DOU.ua applier.
    Most DOU jobs link to external company sites or require email.
    This applier logs the job for manual application or prepares an email draft.
    """
    platform = "dou"

    async def apply(self, job_url: str, cv_path: str) -> bool:
        logger.info(f"[DOU Apply] Job URL: {job_url}")
        logger.info(f"[DOU Apply] CV: {cv_path}")

        if DRY_RUN:
            logger.info("[DOU Apply] DRY RUN — skipping actual application")
            return True

        # DOU mostly redirects to external sites.
        # Log for manual follow-up.
        logger.info("[DOU Apply] DOU jobs require manual application (external site/email). Marked for follow-up.")
        return True
