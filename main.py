#!/usr/bin/env python3
"""
AI Job Application Agent
Scrapes .NET Developer vacancies, tailors CV using Claude API, and applies automatically.
"""

import asyncio
import sys
import os
import random

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from loguru import logger
from config import (
    DRY_RUN, MAX_APPLICATIONS_PER_DAY, LOG_PATH,
    DELAY_BETWEEN_APPLICATIONS, BLACKLIST_COMPANIES, BASE_CV_PATH
)
from storage.db import (
    init_db, insert_job, update_status,
    get_jobs_by_status, get_today_application_count
)
from scrapers.dou import DouScraper
from scrapers.linkedin import LinkedInScraper
from scrapers.glassdoor import GlassdoorScraper
from scrapers.indeed import IndeedScraper
from cv.tailor import tailor_cv
from cv.docx_editor import read_cv_text, create_tailored_cv
from applier.dou import DouApplier
from applier.linkedin import LinkedInApplier
from applier.glassdoor import GlassdoorApplier
from applier.indeed import IndeedApplier

# Configure logging
logger.remove()
logger.add(sys.stderr, level="INFO", format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add(LOG_PATH, level="DEBUG", rotation="10 MB")


def get_applier(platform: str):
    appliers = {
        "dou": DouApplier(),
        "linkedin": LinkedInApplier(),
        "glassdoor": GlassdoorApplier(),
        "indeed": IndeedApplier(),
    }
    return appliers.get(platform)


async def run_scrapers() -> int:
    """Run all scrapers and store new jobs in DB."""
    # Testing mode: only DOU + Indeed (no auth required)
    scrapers = [
        DouScraper(),
        # LinkedInScraper(),   # requires login
        # GlassdoorScraper(),  # requires login
        IndeedScraper(),
    ]

    new_jobs = 0
    for scraper in scrapers:
        try:
            logger.info(f"Running {scraper.platform} scraper...")
            jobs = await scraper.scrape()
            for job in jobs:
                # Filter blacklisted companies
                if job.company.lower() in [c.lower() for c in BLACKLIST_COMPANIES]:
                    logger.debug(f"Skipping blacklisted: {job.company}")
                    continue

                job_id = insert_job(
                    platform=job.platform,
                    title=job.title,
                    company=job.company,
                    url=job.url,
                    description=job.description,
                    salary=job.salary,
                )
                if job_id:
                    new_jobs += 1
                    logger.info(f"  NEW: {job.title} @ {job.company} ({job.platform})")
        except Exception as e:
            logger.error(f"Scraper {scraper.platform} failed: {e}")

    logger.info(f"Scraping complete. {new_jobs} new jobs found.")
    return new_jobs


async def process_applications():
    """Tailor CV and apply to new jobs."""
    jobs = get_jobs_by_status("found")
    if not jobs:
        logger.info("No new jobs to process.")
        return

    base_cv_text = read_cv_text()
    applied_count = get_today_application_count()

    logger.info(f"Processing {len(jobs)} jobs. Already applied today: {applied_count}")

    for job in jobs:
        if applied_count >= MAX_APPLICATIONS_PER_DAY:
            logger.warning(f"Daily limit reached ({MAX_APPLICATIONS_PER_DAY}). Stopping.")
            break

        job_id = job["id"]
        platform = job["platform"]
        title = job["title"]
        company = job["company"]
        url = job["url"]
        description = job["description"]

        logger.info(f"Processing: {title} @ {company} ({platform})")

        # Step 1: Tailor CV (skip if no API key, use base CV)
        from config import ANTHROPIC_API_KEY
        if ANTHROPIC_API_KEY and not ANTHROPIC_API_KEY.startswith("your_"):
            try:
                tailored_text = tailor_cv(base_cv_text, description)
                cv_path = create_tailored_cv(tailored_text, company)
                update_status(job_id, "cv_tailored", cv_path)
                logger.info(f"  CV tailored: {cv_path}")
            except Exception as e:
                logger.error(f"  CV tailoring failed: {e}")
                cv_path = BASE_CV_PATH
                logger.info(f"  Using base CV instead")
        else:
            cv_path = BASE_CV_PATH
            update_status(job_id, "cv_tailored", cv_path)
            logger.info(f"  Skipping CV tailoring (no API key) — using base CV")

        # Step 2: Apply
        applier = get_applier(platform)
        if not applier:
            logger.warning(f"  No applier for platform: {platform}")
            continue

        try:
            success = await applier.apply(url, cv_path)
            if success:
                update_status(job_id, "applied", cv_path)
                applied_count += 1
                logger.info(f"  Applied successfully! ({applied_count}/{MAX_APPLICATIONS_PER_DAY} today)")
            else:
                update_status(job_id, "apply_failed", cv_path)
                logger.warning(f"  Application failed")
        except Exception as e:
            logger.error(f"  Application error: {e}")
            update_status(job_id, "apply_failed", cv_path)

        # Rate limiting between applications
        delay = DELAY_BETWEEN_APPLICATIONS + random.uniform(0, 10)
        logger.debug(f"  Waiting {delay:.0f}s before next application...")
        await asyncio.sleep(delay)


async def main():
    """Main orchestrator."""
    logger.info("=" * 60)
    logger.info("AI Job Application Agent — Starting")
    logger.info(f"Mode: {'DRY RUN' if DRY_RUN else 'LIVE'}")
    logger.info("=" * 60)

    # Initialize database
    init_db()

    # Step 1: Scrape new jobs
    await run_scrapers()

    # Step 2: Process and apply
    await process_applications()

    # Summary
    from storage.db import get_today_application_count
    total_today = get_today_application_count()
    logger.info("=" * 60)
    logger.info(f"Done! Applications today: {total_today}")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
