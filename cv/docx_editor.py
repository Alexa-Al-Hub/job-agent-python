import os
import shutil
from datetime import datetime
from docx import Document
from loguru import logger
from config import BASE_CV_PATH, OUTPUT_DIR


def read_cv_text() -> str:
    """Read all text from the base CV .docx file."""
    doc = Document(BASE_CV_PATH)
    full_text = []
    for para in doc.paragraphs:
        full_text.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                full_text.append(cell.text)
    return "\n".join(full_text)


def create_tailored_cv(tailored_text: str, company: str) -> str:
    """
    Create a tailored CV .docx file.
    Strategy: copy the base CV and replace paragraph text with tailored content.
    This preserves formatting while updating content.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    date_str = datetime.now().strftime("%Y%m%d_%H%M")
    safe_company = "".join(c for c in company if c.isalnum() or c in " -_").strip().replace(" ", "_")
    filename = f"{safe_company}_{date_str}.docx"
    output_path = os.path.join(OUTPUT_DIR, filename)

    # Copy base CV to preserve formatting
    shutil.copy2(BASE_CV_PATH, output_path)

    # Open the copy and update text content
    doc = Document(output_path)
    tailored_lines = tailored_text.split("\n")
    tailored_iter = iter(tailored_lines)

    # Replace paragraph text while keeping formatting
    for para in doc.paragraphs:
        if para.text.strip():
            try:
                new_text = next(tailored_iter)
                # Skip empty lines in tailored text
                while not new_text.strip():
                    new_text = next(tailored_iter)
                # Preserve runs formatting but update text
                if para.runs:
                    # Clear all runs except first, put all text in first run
                    para.runs[0].text = new_text
                    for run in para.runs[1:]:
                        run.text = ""
                else:
                    para.text = new_text
            except StopIteration:
                break

    doc.save(output_path)
    logger.info(f"Tailored CV saved: {output_path}")
    return output_path
