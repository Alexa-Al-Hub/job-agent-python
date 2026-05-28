import asyncio
import random
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from loguru import logger
from scrapers.base import BaseScraper, JobListing
from config import MIN_DELAY_SECONDS, MAX_DELAY_SECONDS, SEARCH_KEYWORDS


class IndeedScraper(BaseScraper):
    platform = "indeed"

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

            for keyword in SEARCH_KEYWORDS[:2]:
                try:
                    # Indeed search URL with remote filter
                    search_url = (
                        f"https://www.indeed.com/jobs?"
                        f"q={keyword.replace(' ', '+')}"
                        f"&l=Remote"
                        f"&sc=0kf%3Aattr(DSQF7)%3B"  # Remote filter
                        f"&fromage=7"  # Last 7 days
                    )
                    logger.info(f"[Indeed] Searching: {keyword}")
                    await page.goto(search_url, wait_until="networkidle", timeout=30000)
                    await asyncio.sleep(random.uniform(2, 4))

                    # Extract job cards
                    job_cards = page.locator("div.job_seen_beacon")
                    count = await job_cards.count()

                    if count == 0:
                        job_cards = page.locator("div.jobsearch-ResultsList > div")
                        count = await job_cards.count()

                    logger.info(f"[Indeed] Found {count} job cards for '{keyword}'")

                    for i in range(min(count, 20)):
                        try:
                            card = job_cards.nth(i)

                            title_el = card.locator("h2.jobTitle a, a[data-jk]")
                            title = await title_el.inner_text() if await title_el.count() > 0 else ""

                            company_el = card.locator("span[data-testid='company-name'], span.companyName")
                            company = await company_el.inner_text() if await company_el.count() > 0 else ""

                            href = await title_el.get_attribute("href") if await title_el.count() > 0 else ""
                            full_url = f"https://www.indeed.com{href}" if href and not href.startswith("http") else href

                            salary_el = card.locator("div.salary-snippet-container, div.metadata.salary-snippet-container")
                            salary = await salary_el.inner_text() if await salary_el.count() > 0 else ""

                            # Click to get description
                            if await title_el.count() > 0:
                                await title_el.click()
                                await asyncio.sleep(random.uniform(1, 2))

                            desc_el = page.locator("div#jobDescriptionText, div.jobsearch-JobComponent-description")
                            description = await desc_el.inner_text() if await desc_el.count() > 0 else ""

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
                            logger.warning(f"[Indeed] Error parsing card {i}: {e}")
                            continue

                except Exception as e:
                    logger.error(f"[Indeed] Error searching '{keyword}': {e}")

                await asyncio.sleep(random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS))

            await browser.close()

        logger.info(f"[Indeed] Total jobs collected: {len(jobs)}")
        return jobs
