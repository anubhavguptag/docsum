"""
DocSum – FastAPI backend
Accepts a .docx upload + email address, summarises with OpenAI, emails the result.
"""

import os
import uuid
import logging
import tempfile
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.docx_parser import extract_text
from backend.summariser import summarise_text
from backend.emailer import send_email

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
log = logging.getLogger(__name__)

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="DocSum API",
    description="Upload a Word doc → get an LLM summary emailed to you.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten this in production if needed
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

# Serve the single-page frontend from /frontend/static
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR / "static")), name="static")

MAX_FILE_BYTES = 10 * 1024 * 1024   # 10 MB


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_ui():
    """Serve the HTML frontend."""
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/summarise")
async def summarise(
    file: UploadFile = File(..., description="A .docx Word document"),
    email: str = Form(..., description="Recipient email address"),
):
    """
    1. Validate the uploaded file.
    2. Extract text with python-docx.
    3. Summarise with OpenAI.
    4. Email the summary.
    5. Return a success payload.
    """

    # ── 1. Validate ───────────────────────────────────────────────────────────
    if not file.filename or not file.filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are accepted.")

    content = await file.read()
    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds the 10 MB limit.")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    log.info("Received file '%s' (%d bytes) for %s", file.filename, len(content), email)

    # ── 2. Extract text ───────────────────────────────────────────────────────
    # Write to a named temp file so python-docx can read it
    suffix = f"_{uuid.uuid4().hex}.docx"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        try:
            text = extract_text(tmp_path)
        except Exception as exc:
            log.error("Text extraction failed: %s", exc)
            raise HTTPException(status_code=422, detail=f"Could not read document: {exc}")

        if not text.strip():
            raise HTTPException(status_code=422, detail="Document appears to be empty.")

        # ── 3. Summarise ──────────────────────────────────────────────────────
        try:
            summary = summarise_text(text)
        except Exception as exc:
            log.error("LLM summarisation failed: %s", exc)
            raise HTTPException(status_code=502, detail=f"Summarisation failed: {exc}")

        # ── 4. Email ──────────────────────────────────────────────────────────
        try:
            send_email(to_address=email, summary=summary, filename=file.filename)
        except Exception as exc:
            log.error("Email delivery failed: %s", exc)
            raise HTTPException(status_code=502, detail=f"Email could not be sent: {exc}")

    finally:
        # ── 5. Clean up temp file ─────────────────────────────────────────────
        try:
            os.unlink(tmp_path)
        except OSError:
            pass

    log.info("Summary emailed successfully to %s", email)
    return {
        "success": True,
        "message": f"Summary emailed to {email}.",
        "summary_preview": summary[:400] + ("…" if len(summary) > 400 else ""),
    }
