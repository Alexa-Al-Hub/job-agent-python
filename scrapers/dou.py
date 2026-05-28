import asyncio
import random
from playwright.async_api import async_playwright
from loguru import logger
from scrapers.base import BaseScraper, JobListing
from config import MIN_DELAY_SECONDS, MAX_DELAY_SECONDS


class DouScraper(BaseScraper):
    platform = "dou"

    URLS = [
        "https://jobs.dou.ua/vacancies/?category=.NET&exp=3-5&remote",
        "https://jobs.dou.ua/vacancies/?category=.NET&exp=5plus&remote",
    ]

    async def scrape(self) -> list[JobListing]:
        jobs = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()

            for url in self.URLS:
                logger.info(f"[DOU] Scraping: {url}")
                try:
                    await page.goto(url, wait_until="networkidle", timeout=30000)

                    # Click "More vacancies" button until all loaded
                    for _ in range(10):
                        more_btn = page.locator("a.more-btn")
                        if await more_btn.is_visible():
                            await more_btn.click()
                            await asyncio.sleep(random.uniform(1, 2))
                        else:
                            break

                    # Extract job listings
                    vacancy_items = page.locator("li.l-vacancy")
                    count = await vacancy_items.count()
                    logger.info(f"[DOU] Found {count} listings on page")

                    for i in range(count):
                        item = vacancy_items.nth(i)
                        try:
                            title_el = item.locator("a.vt")
                            title = await title_el.inner_text()
                            link = await title_el.get_attribute("href")

                            company_el = item.locator("a.company")
                            company = await company_el.inner_text() if await company_el.count() > 0 else ""

                            salary_el = item.locator("span.salary")
                            salary = await salary_el.inner_text() if await salary_el.count() > 0 else ""

                            # Get short description from listing
                            desc_el = item.locator("div.sh-info")
                            short_desc = await desc_el.inner_text() if await desc_el.count() > 0 else ""

                            if not self.matches_criteria(title):
                                logger.debug(f"[DOU] Skipping (criteria): {title}")
                                continue

                            jobs.append(JobListing(
                                platform=self.platform,
                                title=title.strip(),
                                company=company.strip(),
                                url=link.strip(),
                                description=short_desc.strip(),
                                salary=salary.strip(),
                            ))
                        except Exception as e:
                            logger.warning(f"[DOU] Error parsing listing {i}: {e}")
                            continue

                except Exception as e:
                    logger.error(f"[DOU] Error scraping {url}: {e}")

                await asyncio.sleep(random.uniform(MIN_DELAY_SECONDS, MAX_DELAY_SECONDS))

            # Fetch full descriptions for each job
            for job in jobs:
                try:
                    await page.goto(job.url, wait_until="networkidle", timeout=20000)
                    desc_el = page.locator("div.b-typo.vacancy-section")
                    if await desc_el.count() > 0:
                        job.description = await desc_el.first.inner_text()
                    await asyncio.sleep(random.uniform(1, 3))
                except Exception as e:
                    logger.warning(f"[DOU] Error fetching description for {job.url}: {e}")

            await browser.close()

        logger.info(f"[DOU] Total jobs collected: {len(jobs)}")
        return jobs
