import asyncio
import random
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from loguru import logger
from scrapers.base import BaseScraper, JobListing
from config import (
    LINKEDIN_EMAIL, LINKEDIN_PASSWORD,
    SEARCH_KEYWORDS, MIN_DELAY_SECONDS, MAX_DELAY_SECONDS
)


class LinkedInScraper(BaseScraper):
    platform = "linkedin"

    async def _login(self, page):
        """Log in to LinkedIn."""
        logger.info("[LinkedIn] Logging in...")
        await page.goto("https://www.linkedin.com/login", wait_until="networkidle")
        await page.fill("#username", LINKEDIN_EMAIL)
        await page.fill("#password", LINKEDIN_PASSWORD)
        await page.click("button[type='submit']")
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(random.uniform(3, 5))

        # Check if login succeeded
        if "feed" in page.url or "mynetwork" in page.url or "jobs" in page.url:
            logger.info("[LinkedIn] Login successful")
            return True
        else:
            logger.error(f"[LinkedIn] Login may have failed. Current URL: {page.url}")
            return False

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

            if not await self._login(page):
                await browser.close()
                return jobs

            # Search for each keyword
            for keyword in SEARCH_KEYWORDS[:2]:  # Limit to avoid rate limits
                try:
                    search_url = (
                        f"https://www.linkedin.com/jobs/search/?"
                        f"keywords={keyword.replace(' ', '%20')}"
                        f"&f_WT=2"  # Remote
                        f"&f_E=3%2C4"  # Mid-Senior level (Associate + Mid-Senior)
                        f"&sortBy=DD"  # Most recent
                    )
                    logger.info(f"[LinkedIn] Searching: {keyword}")
                    await page.goto(search_url, wait_until="networkidle", timeout=30000)
                    await asyncio.sleep(random.uniform(2, 4))

                    # Scroll to load more results
                    for _ in range(3):
                        await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                        await asyncio.sleep(random.uniform(1, 2))

                    # Extract job cards
                    job_cards = page.locator("div.job-card-container")
                    count = await job_cards.count()
                    logger.info(f"[LinkedIn] Found {count} job cards for '{keyword}'")

                    for i in range(min(count, 25)):  # Limit per keyword
                        try:
                            card = job_cards.nth(i)
                            await card.click()
                            await asyncio.sleep(random.uniform(1, 2))

                            title_el = card.locator("a.job-card-list__title")
                            title = await title_el.inner_text() if await title_el.count() > 0 else ""

                            company_el = card.locator("span.job-card-container__primary-description")
                            company = await company_el.inner_text() if await company_el.count() > 0 else ""

                            link_el = card.locator("a.job-card-list__title")
                            href = await link_el.get_attribute("href") if await link_el.count() > 0 else ""
                            full_url = f"https://www.linkedin.com{href}" if href and not href.startswith("http") else href

                            # Get job description from detail panel
                            desc_el = page.locator("div.jobs-description-content__text")
                            description = ""
                            if await desc_el.count() > 0:
                                description = await desc_el.inner_text()

                            if not title or not self.matches_criteria(title):
                                continue

                            jobs.append(JobListing(
                                platform=self.platform,
                                title=title.strip(),
                                company=company.strip(),
                                url=full_url.strip() if full_url else "",
                                description=description.strip(),
                            ))
                        except Exception as e:
                            logger.warning(f"[LinkedIn] Error parsing card {i}: {e}")
                            continue

                except Exception as e:
                    logger.error(f"[LinkedIn] Error searching '{keyword}': {e}")

                await asyncio.sleep(random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS))

            await browser.close()

        logger.info(f"[LinkedIn] Total jobs collected: {len(jobs)}")
        return jobs
