"""
summariser.py
Summarise document text using Groq API (free, no region restrictions).
Get your free API key at: https://console.groq.com
"""

import os
import textwrap

from groq import Groq

# Initialise client — picks up GROQ_API_KEY from environment
_client = Groq(api_key=os.environ["GROQ_API_KEY"])

# Approximate character ceiling for the document text we send
MAX_INPUT_CHARS = 60_000

SYSTEM_PROMPT = textwrap.dedent("""
    You are an expert document analyst.
    When given document text, produce a concise summary in bullet-point format.
    Each bullet should be a clear, standalone insight.
    Use plain language — no jargon.
    Aim for 5–10 bullets unless the document is very short or very long.
    Do NOT include any preamble like "Here is a summary"; start directly with the bullets.
""").strip()


def summarise_text(text: str) -> str:
    """
    Call Groq to summarise `text` and return the bullet-point summary string.

    Args:
        text:  Raw document text extracted by docx_parser.

    Returns:
        Bullet-point summary as a plain string.

    Raises:
        ValueError: If the API returns an empty response.
        Exception:  Propagates any Groq API errors to the caller.
    """
    # Truncate if the document is extremely long
    if len(text) > MAX_INPUT_CHARS:
        text = text[:MAX_INPUT_CHARS] + "\n\n[… document truncated for summarisation …]"

    response = _client.chat.completions.create(
        model="llama-3.3-70b-versatile",   # fast, free, highly capable
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Please summarise the following document:\n\n{text}"},
        ],
        temperature=0.3,
        max_tokens=1024,
    )

    summary = response.choices[0].message.content
    if not summary or not summary.strip():
        raise ValueError("Groq returned an empty summary.")

    return summary.strip()
