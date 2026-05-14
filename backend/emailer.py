"""
emailer.py
Send the document summary via Gmail SMTP.
"""

import os
import smtplib
import textwrap
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText


def send_email(to_address: str, summary: str, filename: str) -> None:
    """
    Send the summary to `to_address` via Gmail SMTP (TLS on port 587).

    Environment variables required:
        GMAIL_USER     – sender's Gmail address
        GMAIL_PASSWORD – Gmail App Password (not the account password)

    Args:
        to_address: Recipient email address.
        summary:    Bullet-point summary string.
        filename:   Original .docx filename (for context in the email body).

    Raises:
        EnvironmentError: If required env vars are missing.
        smtplib.SMTPException: On SMTP-level errors.
    """
    gmail_user = os.environ.get("GMAIL_USER")
    gmail_password = os.environ.get("GMAIL_PASSWORD")

    if not gmail_user or not gmail_password:
        raise EnvironmentError(
            "GMAIL_USER and GMAIL_PASSWORD environment variables must be set."
        )

    # ── Build the email ───────────────────────────────────────────────────────
    msg = MIMEMultipart("alternative")
    msg["Subject"] = "Document Summary"
    msg["From"] = gmail_user
    msg["To"] = to_address

    # Plain-text body
    plain_body = textwrap.dedent(f"""
        Hi,

        Here is the summary of your document: {filename}

        {summary}

        —
        Sent by DocSum
    """).strip()

    # HTML body (nicer in most email clients)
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

    msg.attach(MIMEText(plain_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    # ── Send ──────────────────────────────────────────────────────────────────
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as server:
        server.ehlo()
        server.starttls()
        server.login(gmail_user, gmail_password)
        server.sendmail(gmail_user, to_address, msg.as_string())
