import asyncio
import random
from playwright.async_api import async_playwright, Page
from playwright_stealth import stealth_async
from loguru import logger
from applier.base import BaseApplier
from config import GLASSDOOR_EMAIL, GLASSDOOR_PASSWORD, DRY_RUN


class GlassdoorApplier(BaseApplier):
    platform = "glassdoor"

    async def apply(self, job_url: str, cv_path: str) -> bool:
        logger.info(f"[Glassdoor Apply] Job: {job_url}")

        if DRY_RUN:
            logger.info("[Glassdoor Apply] DRY RUN — would fill application form")
            return True

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()
            await stealth_async(page)

            try:
                # Login
                await page.goto("https://www.glassdoor.com/profile/login_input.htm", wait_until="networkidle")
                await page.fill("input[name='username']", GLASSDOOR_EMAIL)
                await page.click("button[name='submit']")
                await asyncio.sleep(2)
                await page.fill("input[name='password']", GLASSDOOR_PASSWORD)
                await page.click("button[name='submit']")
                await asyncio.sleep(random.uniform(3, 5))

                # Navigate to job
                await page.goto(job_url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(random.uniform(2, 3))

                # Click Apply button
                apply_btn = page.locator("button[data-test='applyButton'], button:has-text('Apply')")
                if await apply_btn.count() > 0:
                    await apply_btn.first.click()
                    await asyncio.sleep(random.uniform(2, 3))

                    # Upload CV
                    file_input = page.locator("input[type='file']")
                    if await file_input.count() > 0:
                        await file_input.set_input_files(cv_path)
                        await asyncio.sleep(2)

                    # Submit
                    submit_btn = page.locator("button[type='submit']:has-text('Submit'), button:has-text('Submit Application')")
                    if await submit_btn.count() > 0:
                        await submit_btn.first.click()
                        logger.info("[Glassdoor Apply] Application submitted!")
                        await asyncio.sleep(2)
                        await browser.close()
                        return True

                logger.warning("[Glassdoor Apply] Could not complete application")
                await browser.close()
                return False

            except Exception as e:
                logger.error(f"[Glassdoor Apply] Error: {e}")
                await browser.close()
                return False
