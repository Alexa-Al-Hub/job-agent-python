import asyncio
import random
from playwright.async_api import async_playwright, Page
from playwright_stealth import stealth_async
from loguru import logger
from applier.base import BaseApplier
from config import LINKEDIN_EMAIL, LINKEDIN_PASSWORD, DRY_RUN, EXPERIENCE_YEARS


class LinkedInApplier(BaseApplier):
    platform = "linkedin"

    async def _login(self, page: Page) -> bool:
        await page.goto("https://www.linkedin.com/login", wait_until="networkidle")
        await page.fill("#username", LINKEDIN_EMAIL)
        await page.fill("#password", LINKEDIN_PASSWORD)
        await page.click("button[type='submit']")
        await page.wait_for_load_state("networkidle")
        await asyncio.sleep(random.uniform(3, 5))
        return "feed" in page.url or "jobs" in page.url

    async def apply(self, job_url: str, cv_path: str) -> bool:
        logger.info(f"[LinkedIn Apply] Job: {job_url}")

        if DRY_RUN:
            logger.info("[LinkedIn Apply] DRY RUN — would fill Easy Apply form")
            return True

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            )
            page = await context.new_page()
            await stealth_async(page)

            if not await self._login(page):
                logger.error("[LinkedIn Apply] Login failed")
                await browser.close()
                return False

            try:
                await page.goto(job_url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(random.uniform(2, 3))

                # Click Easy Apply button
                easy_apply_btn = page.locator("button.jobs-apply-button")
                if await easy_apply_btn.count() == 0:
                    logger.warning("[LinkedIn Apply] No Easy Apply button found — external application")
                    await browser.close()
                    return False

                await easy_apply_btn.click()
                await asyncio.sleep(random.uniform(2, 3))

                # Handle multi-step form
                for step in range(10):  # Max 10 steps
                    # Upload CV if file input visible
                    file_input = page.locator("input[type='file']")
                    if await file_input.count() > 0:
                        await file_input.set_input_files(cv_path)
                        await asyncio.sleep(1)

                    # Fill common text inputs (years of experience, etc.)
                    text_inputs = page.locator("input[type='text']:visible")
                    for i in range(await text_inputs.count()):
                        inp = text_inputs.nth(i)
                        label = await inp.get_attribute("aria-label") or ""
                        if not await inp.input_value():
                            if "year" in label.lower() or "experience" in label.lower():
                                await inp.fill(str(EXPERIENCE_YEARS))
                            elif "phone" in label.lower():
                                await inp.fill("+380000000000")

                    # Try to click Next or Submit
                    submit_btn = page.locator("button[aria-label='Submit application']")
                    if await submit_btn.count() > 0:
                        await submit_btn.click()
                        logger.info("[LinkedIn Apply] Application submitted!")
                        await asyncio.sleep(2)
                        await browser.close()
                        return True

                    next_btn = page.locator("button[aria-label='Continue to next step']")
                    if await next_btn.count() > 0:
                        await next_btn.click()
                        await asyncio.sleep(random.uniform(1, 2))
                    else:
                        # Try review button
                        review_btn = page.locator("button[aria-label='Review your application']")
                        if await review_btn.count() > 0:
                            await review_btn.click()
                            await asyncio.sleep(random.uniform(1, 2))
                        else:
                            break

                logger.warning("[LinkedIn Apply] Could not complete application flow")
                await browser.close()
                return False

            except Exception as e:
                logger.error(f"[LinkedIn Apply] Error: {e}")
                await browser.close()
                return False
