import anthropic
from loguru import logger
from config import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

TAILOR_PROMPT = """You are a professional CV/resume writer. Your task is to adapt the given CV to better match a specific job posting.

RULES:
1. ONLY emphasize and reorder existing skills and experience — NEVER invent new skills or experience
2. Adjust the PROFILE/SUMMARY section to echo keywords from the job posting
3. Reorder TECHNICAL SKILLS to lead with what the vacancy asks for
4. In EXPERIENCE section, emphasize the most relevant bullet points (reorder, slightly reword for emphasis)
5. Keep the overall structure and formatting identical
6. Keep it truthful — only reframe and prioritize existing content
7. Return the full modified CV text (all sections)

JOB POSTING:
---
{job_description}
---

CURRENT CV:
---
{cv_text}
---

Return the tailored CV text. Keep the same section headers and structure. Only modify content within sections to better match the job posting."""


def tailor_cv(cv_text: str, job_description: str) -> str:
    """Use Claude to tailor CV text to match a job description."""
    logger.info("Tailoring CV with Claude API...")

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": TAILOR_PROMPT.format(
                    job_description=job_description,
                    cv_text=cv_text
                )
            }
        ]
    )

    tailored_text = message.content[0].text
    logger.info("CV tailored successfully")
    return tailored_text
