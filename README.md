# DocSum — Document Summariser

Upload a Word (`.docx`) document, enter your email address, and receive a clean
AI-generated bullet-point summary in your inbox within seconds.

```
.docx upload → text extraction → OpenAI GPT summary → Gmail delivery → ✅
```

---

## Project Structure

```
docsum/
├── backend/
│   ├── __init__.py
│   ├── main.py          ← FastAPI app, routes, file validation
│   ├── docx_parser.py   ← python-docx text extraction
│   ├── summariser.py    ← OpenAI Chat Completions
│   └── emailer.py       ← SMTP email via Gmail
├── frontend/
│   ├── index.html       ← Single-page UI (drag-and-drop, progress steps)
│   └── static/          ← (empty; reserved for future assets)
├── tests/
│   └── test_backend.py  ← pytest unit tests
├── run.py               ← Local dev entry point
├── requirements.txt
├── render.yaml          ← Render.com deployment
├── railway.toml         ← Railway deployment
├── .env.example
├── .gitignore
└── README.md
```

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.11+ | |
| pip | any | comes with Python |
| OpenAI account | — | API key required |
| Gmail account | — | App Password required (see below) |

---

## Step-by-Step Setup

### 1 — Clone / copy the project

```bash
git clone <your-repo-url> docsum
cd docsum
```

### 2 — Create a virtual environment

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1
```

### 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### 4 — Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in the three values:

```env
OPENAI_API_KEY=sk-...
GMAIL_USER=your-address@gmail.com
GMAIL_PASSWORD=xxxx xxxx xxxx xxxx
```

#### Getting an OpenAI API key
1. Sign in at <https://platform.openai.com>
2. Go to **API Keys** → **Create new secret key**
3. Copy and paste it into `.env`

#### Getting a Gmail App Password
Gmail requires an **App Password** (not your regular password) when
2-Factor Authentication is enabled.

1. Enable 2FA on your Google account: <https://myaccount.google.com/security>
2. Visit <https://myaccount.google.com/apppasswords>
3. Choose app: **Mail**, device: **Other → type "DocSum"**
4. Copy the 16-character code into `GMAIL_PASSWORD` (spaces don't matter)

---

## Running Locally

```bash
# Make sure your .env is populated and .venv is active
python run.py
```

The app starts at **http://localhost:8000**

Open a browser → upload a `.docx` → enter your email → click **Summarise & Send**.

Alternatively, run with uvicorn directly:

```bash
uvicorn backend.main:app --reload
```

### Load the environment variables automatically

If you use **python-dotenv** style loading, add this to the top of `run.py`
(already included if you followed the repo):

```python
from dotenv import load_dotenv
load_dotenv()   # reads .env before anything else
```

Or export them manually:

```bash
export OPENAI_API_KEY="sk-..."
export GMAIL_USER="you@gmail.com"
export GMAIL_PASSWORD="xxxx xxxx xxxx xxxx"
```

---

## Running the Tests

```bash
pytest tests/ -v
```

---

## Example API Request & Response

### `POST /summarise`

**Request** (multipart/form-data):

```
file  = <binary .docx content>
email = user@example.com
```

**cURL example:**

```bash
curl -X POST http://localhost:8000/summarise \
  -F "file=@/path/to/report.docx" \
  -F "email=user@example.com"
```

**Success response (200):**

```json
{
  "success": true,
  "message": "Summary emailed to user@example.com.",
  "summary_preview": "• The report outlines Q3 revenue growth of 18% YoY.\n• Key drivers include..."
}
```

**Error response examples:**

```json
// 400 — wrong file type
{ "detail": "Only .docx files are accepted." }

// 413 — file too large
{ "detail": "File exceeds the 10 MB limit." }

// 422 — empty document
{ "detail": "Document appears to be empty." }

// 502 — OpenAI failure
{ "detail": "Summarisation failed: ..." }

// 502 — email failure
{ "detail": "Email could not be sent: ..." }
```

### `GET /health`

```json
{ "status": "ok" }
```

### Interactive API docs

FastAPI auto-generates Swagger UI at:

```
http://localhost:8000/docs
```

---

## Deploying to Render

1. Push your code to a **public or private GitHub repo**.
2. Go to <https://render.com> → **New → Web Service**.
3. Connect your GitHub repo.
4. Render detects `render.yaml` automatically. Review and click **Apply**.
5. In the **Environment** section of the Render dashboard, add:
   - `OPENAI_API_KEY`
   - `GMAIL_USER`
   - `GMAIL_PASSWORD`
6. Click **Deploy**.

Your app will be live at `https://docsum.onrender.com` (or similar).

> **Free tier note:** Render's free tier spins down after 15 minutes of inactivity.
> First request after sleep takes ~30 seconds. Upgrade to Starter ($7/mo) for always-on.

---

## Deploying to Railway

1. Install the Railway CLI (optional):
   ```bash
   npm install -g @railway/cli
   railway login
   ```
2. From the project root:
   ```bash
   railway init
   railway up
   ```
3. In the Railway dashboard → **Variables**, add:
   - `OPENAI_API_KEY`
   - `GMAIL_USER`
   - `GMAIL_PASSWORD`
4. Railway reads `railway.toml` and starts the app automatically.

Or use the web UI: <https://railway.app> → **New Project → Deploy from GitHub Repo**.

---

## Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENAI_API_KEY` | ✅ | OpenAI secret key |
| `GMAIL_USER` | ✅ | Sender Gmail address |
| `GMAIL_PASSWORD` | ✅ | Gmail App Password |

---

## Architecture Overview

```
Browser
  │
  │  POST /summarise  (multipart: file + email)
  ▼
FastAPI (backend/main.py)
  │
  ├─► docx_parser.py  → python-docx → plain text
  │
  ├─► summariser.py   → OpenAI gpt-4o-mini → bullet summary
  │
  ├─► emailer.py      → Gmail SMTP → email to user
  │
  └─► JSON response   → Browser shows success + preview
```

---

## Limits & Constraints

| Limit | Value |
|-------|-------|
| Max file size | 10 MB |
| Max input to LLM | 60,000 characters (~15k tokens) |
| SMTP timeout | 15 seconds |
| LLM model | `gpt-4o-mini` (cost-efficient, fast) |

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `OPENAI_API_KEY` not found | Ensure `.env` is in project root and `python-dotenv` loads it |
| 535 Gmail auth error | Use an App Password, not your account password |
| `python-multipart` not installed | `pip install python-multipart` |
| Empty document error | Ensure the `.docx` file has readable text (not scanned images) |
| CORS error in browser | App includes `*` CORS — check if a proxy is stripping headers |

---

## License

MIT — free to use and modify.
