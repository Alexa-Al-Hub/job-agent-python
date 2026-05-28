import asyncio
import random
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from loguru import logger
from scrapers.base import BaseScraper, JobListing
from config import (
    GLASSDOOR_EMAIL, GLASSDOOR_PASSWORD,
    MIN_DELAY_SECONDS, MAX_DELAY_SECONDS
)


class GlassdoorScraper(BaseScraper):
    platform = "glassdoor"

    async def _login(self, page):
        """Log in to Glassdoor."""
        logger.info("[Glassdoor] Logging in...")
        await page.goto("https://www.glassdoor.com/profile/login_input.htm", wait_until="networkidle")
        await asyncio.sleep(2)

        await page.fill("input[name='username']", GLASSDOOR_EMAIL)
        await page.click("button[name='submit']")
        await asyncio.sleep(2)

        await page.fill("input[name='password']", GLASSDOOR_PASSWORD)
        await page.click("button[name='submit']")
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(random.uniform(3, 5))

        logger.info("[Glassdoor] Login attempt complete")
        return True

    async def scrape(self) -> list[JobListing]:
        jobs = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            await stealth_async(page)

            try:
                await self._login(page)

                # Search for .NET developer remote jobs
                search_url = "https://www.glassdoor.com/Job/united-states-net-developer-jobs-SRCH_IL.0,13_IN1_KO14,28.htm?remoteWorkType=1"
                logger.info(f"[Glassdoor] Searching jobs...")
                await page.goto(search_url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(random.uniform(2, 4))

                # Extract job listings
                job_cards = page.locator("li.JobsList_jobListItem__wjTHv")
                count = await job_cards.count()

                # Fallback selector
                if count == 0:
                    job_cards = page.locator("[data-test='jobListing']")
                    count = await job_cards.count()

                logger.info(f"[Glassdoor] Found {count} job cards")

                for i in range(min(count, 25)):
                    try:
                        card = job_cards.nth(i)
                        await card.click()
                        await asyncio.sleep(random.uniform(1, 2))

                        title_el = card.locator("a.JobCard_jobTitle__GLyJ1")
                        if await title_el.count() == 0:
                            title_el = card.locator("a[data-test='job-title']")
                        title = await title_el.inner_text() if await title_el.count() > 0 else ""

                        company_el = card.locator("span.EmployerProfile_compactEmployerName__9MGcV")
                        if await company_el.count() == 0:
                            company_el = card.locator("[data-test='emp-name']")
                        company = await company_el.inner_text() if await company_el.count() > 0 else ""

                        href = await title_el.get_attribute("href") if await title_el.count() > 0 else ""
                        full_url = f"https://www.glassdoor.com{href}" if href and not href.startswith("http") else href

                        # Get description from detail panel
                        desc_el = page.locator("div.JobDetails_jobDescription__uW_fK")
                        if await desc_el.count() == 0:
                            desc_el = page.locator("[class*='jobDescription']")
                        description = await desc_el.inner_text() if await desc_el.count() > 0 else ""

                        salary_el = card.locator("[data-test='detailSalary']")
                        salary = await salary_el.inner_text() if await salary_el.count() > 0 else ""

                        if not title or not self.matches_criteria(title):
                            continue

                        jobs.append(JobListing(
                            platform=self.platform,
                            title=title.strip(),
                            company=company.strip(),
                            url=full_url.strip() if full_url else "",
                            description=description.strip(),
                            salary=salary.strip(),
                        ))
                    except Exception as e:
                        logger.warning(f"[Glassdoor] Error parsing card {i}: {e}")
                        continue

            except Exception as e:
                logger.error(f"[Glassdoor] Scraping error: {e}")

            await browser.close()

        logger.info(f"[Glassdoor] Total jobs collected: {len(jobs)}")
        return jobs
