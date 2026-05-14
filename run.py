"""
run.py – local development entry point.

Usage:
    python run.py
Or via uvicorn directly:
    uvicorn backend.main:app --reload
"""

import uvicorn
from dotenv import load_dotenv

load_dotenv()   # loads .env before the app initialises

if __name__ == "__main__":
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
