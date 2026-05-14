"""
emailer.py
Send the document summary via Resend API (works on all cloud platforms).
Get your free API key at: https://resend.com
Free tier: 3,000 emails/month
"""

import os
import textwrap
import httpx  # already installed as part of our dependencies


def send_email(to_address: str, summary: str, filename: str) -> None:
    """
    Send the summary to `to_address` via Resend API.

    Environment variables required:
        RESEND_API_KEY  – your Resend API key (starts with re_)

    Args:
        to_address: Recipient email address.
        summary:    Bullet-point summary string.
        filename:   Original .docx filename (for context in the email body).

    Raises:
        EnvironmentError: If required env vars are missing.
        Exception: On API-level errors.
    """
    resend_api_key = os.environ.get("RESEND_API_KEY")

    if not resend_api_key:
        raise EnvironmentError(
            "RESEND_API_KEY environment variable must be set."
        )

    # ── Build plain text body ─────────────────────────────────────────────────
    plain_body = textwrap.dedent(f"""
        Hi,

        Here is the summary of your document: {filename}

        {summary}

        —
        Sent by DocSum
    """).strip()

    # ── Build HTML body ───────────────────────────────────────────────────────
    bullet_html = "".join(
        f"<li>{line.lstrip('•- ').strip()}</li>\n"
        for line in summary.splitlines()
        if line.strip()
    )
    html_body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333; max-width: 680px; margin: auto;">
        <h2 style="color: #4A90D9;">📄 Document Summary</h2>
        <p>Here is the summary of your document: <strong>{filename}</strong></p>
        <ul style="line-height: 1.8;">
          {bullet_html}
        </ul>
        <hr style="margin-top: 32px;" />
        <p style="font-size: 12px; color: #999;">Sent by DocSum</p>
      </body>
    </html>
    """

    # ── Send via Resend API ───────────────────────────────────────────────────
    response = httpx.post(
        "https://api.resend.com/emails",
        headers={
            "Authorization": f"Bearer {resend_api_key}",
            "Content-Type": "application/json",
        },
        json={
            "from": "DocSum <onboarding@resend.dev>",  # use resend's default sender
            "to": [to_address],
            "subject": "Document Summary",
            "text": plain_body,
            "html": html_body,
        },
        timeout=15,
    )

    if response.status_code != 200:
        raise Exception(
            f"Resend API error {response.status_code}: {response.text}"
        )
