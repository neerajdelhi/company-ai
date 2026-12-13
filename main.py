"""Root entry point so you can run the API from the project root:

    backend/.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000

The real FastAPI app lives in backend/app/main.py (per the guide,
step 13). This shim only puts backend/ on sys.path and re-exports it.
You can equally run, from inside backend/:
    .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402,F401
