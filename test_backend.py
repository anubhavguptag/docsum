"""
tests/test_backend.py
Unit tests for docx_parser, summariser, and emailer.
Run with:  pytest tests/ -v
"""

import os
import sys
import tempfile
import types
from unittest.mock import MagicMock, patch

import pytest

# Ensure the project root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


# ── docx_parser ───────────────────────────────────────────────────────────────

class TestExtractText:
    """Tests for backend.docx_parser.extract_text"""

    def _make_mock_doc(self, paragraphs=None, tables=None):
        """Return a mock Document object."""
        doc = MagicMock()
        paras = []
        for text in (paragraphs or []):
            p = MagicMock()
            p.text = text
            paras.append(p)
        doc.paragraphs = paras

        tbl_list = []
        for rows_data in (tables or []):
            tbl = MagicMock()
            rows = []
            for row_data in rows_data:
                row = MagicMock()
                cells = []
                for cell_text in row_data:
                    c = MagicMock()
                    c.text = cell_text
                    cells.append(c)
                row.cells = cells
                rows.append(row)
            tbl.rows = rows
            tbl_list.append(tbl)
        doc.tables = tbl_list
        return doc

    @patch("backend.docx_parser.Document")
    def test_basic_extraction(self, mock_doc_cls):
        mock_doc_cls.return_value = self._make_mock_doc(
            paragraphs=["Hello world", "  ", "Second paragraph"]
        )
        from backend.docx_parser import extract_text
        result = extract_text("dummy.docx")
        assert "Hello world" in result
        assert "Second paragraph" in result
        # Blank paragraph should be stripped
        assert "\n\n" not in result

    @patch("backend.docx_parser.Document")
    def test_table_extraction(self, mock_doc_cls):
        mock_doc_cls.return_value = self._make_mock_doc(
            tables=[[["Name", "Age"], ["Alice", "30"]]]
        )
        from backend.docx_parser import extract_text
        result = extract_text("dummy.docx")
        assert "Name" in result
        assert "Alice" in result

    @patch("backend.docx_parser.Document")
    def test_empty_document_returns_empty_string(self, mock_doc_cls):
        mock_doc_cls.return_value = self._make_mock_doc()
        from backend.docx_parser import extract_text
        result = extract_text("dummy.docx")
        assert result == ""


# ── summariser ────────────────────────────────────────────────────────────────

class TestSummariseText:
    """Tests for backend.summariser.summarise_text"""

    def _mock_openai_response(self, content: str):
        """Build a minimal mock that looks like an OpenAI ChatCompletion response."""
        choice = MagicMock()
        choice.message.content = content
        response = MagicMock()
        response.choices = [choice]
        return response

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_returns_summary(self):
        with patch("backend.summariser._client") as mock_client:
            mock_client.chat.completions.create.return_value = self._mock_openai_response(
                "• Point one\n• Point two"
            )
            from backend import summariser
            result = summariser.summarise_text("Some document text.")
            assert "Point one" in result
            assert "Point two" in result

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_truncates_long_input(self):
        long_text = "x" * 100_000
        with patch("backend.summariser._client") as mock_client:
            mock_client.chat.completions.create.return_value = self._mock_openai_response(
                "• Summary bullet"
            )
            from backend import summariser
            summariser.summarise_text(long_text)
            call_args = mock_client.chat.completions.create.call_args
            user_msg = call_args.kwargs["messages"][1]["content"]
            # Should not exceed MAX_INPUT_CHARS + some overhead
            assert len(user_msg) < 70_000

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_raises_on_empty_response(self):
        with patch("backend.summariser._client") as mock_client:
            mock_client.chat.completions.create.return_value = self._mock_openai_response("")
            from backend import summariser
            with pytest.raises(ValueError, match="empty"):
                summariser.summarise_text("Some text.")


# ── emailer ───────────────────────────────────────────────────────────────────

class TestSendEmail:
    """Tests for backend.emailer.send_email"""

    @patch.dict(os.environ, {"GMAIL_USER": "test@gmail.com", "GMAIL_PASSWORD": "secret"})
    @patch("backend.emailer.smtplib.SMTP")
    def test_sends_email_successfully(self, mock_smtp_cls):
        mock_server = MagicMock()
        mock_smtp_cls.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

        from backend.emailer import send_email
        # Should not raise
        send_email("recipient@example.com", "• Bullet 1\n• Bullet 2", "report.docx")
        mock_server.sendmail.assert_called_once()

    def test_raises_without_env_vars(self):
        # Remove Gmail env vars if present
        env = {k: v for k, v in os.environ.items()
               if k not in ("GMAIL_USER", "GMAIL_PASSWORD")}
        with patch.dict(os.environ, env, clear=True):
            # Re-import to pick up stripped env
            import importlib
            import backend.emailer as em
            importlib.reload(em)
            with pytest.raises(EnvironmentError):
                em.send_email("x@example.com", "text", "file.docx")
