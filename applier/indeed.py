import asyncio
import random
from playwright.async_api import async_playwright
from playwright_stealth import stealth_async
from loguru import logger
from applier.base import BaseApplier
from config import DRY_RUN


class IndeedApplier(BaseApplier):
    platform = "indeed"

    async def apply(self, job_url: str, cv_path: str) -> bool:
        logger.info(f"[Indeed Apply] Job: {job_url}")

        if DRY_RUN:
            logger.info("[Indeed Apply] DRY RUN — would fill application form")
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
                await page.goto(job_url, wait_until="networkidle", timeout=30000)
                await asyncio.sleep(random.uniform(2, 3))

                # Click Apply Now button
                apply_btn = page.locator("button#indeedApplyButton, a.indeed-apply-button, button:has-text('Apply now')")
                if await apply_btn.count() > 0:
                    await apply_btn.first.click()
                    await asyncio.sleep(random.uniform(2, 3))

                    # Upload resume
                    file_input = page.locator("input[type='file']")
                    if await file_input.count() > 0:
                        await file_input.set_input_files(cv_path)
                        await asyncio.sleep(2)

                    # Click continue/submit buttons
                    for _ in range(5):
                        submit = page.locator("button:has-text('Submit'), button:has-text('Continue'), button[type='submit']")
                        if await submit.count() > 0:
                            await submit.first.click()
                            await asyncio.sleep(random.uniform(1, 2))

                    logger.info("[Indeed Apply] Application flow completed")
                    await browser.close()
                    return True
                else:
                    logger.warning("[Indeed Apply] No apply button found — may redirect to external site")
                    await browser.close()
                    return False

            except Exception as e:
                logger.error(f"[Indeed Apply] Error: {e}")
                await browser.close()
                return False
