"""
docx_parser.py
Extract all readable text from a .docx file using python-docx.
"""

from docx import Document


def extract_text(file_path: str) -> str:
    """
    Open a .docx file and return all paragraph text joined by newlines.

    Args:
        file_path: Absolute path to the .docx file on disk.

    Returns:
        Plain-text content of the document.

    Raises:
        Exception: Propagates any python-docx or IO errors to the caller.
    """
    doc = Document(file_path)

    lines: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            lines.append(text)

    # Also extract text from tables (each cell counts as a line)
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                lines.append(" | ".join(row_cells))

    return "\n".join(lines)
