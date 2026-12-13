import sys
from pathlib import Path

# backend/app/main.py sits one level below backend/, but rag.py,
# database.py and config.py use flat imports (`from rag import ...`).
# Put backend/ on sys.path so this works no matter where uvicorn
# is launched from (project root or backend/).
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from rag import ask_company_ai

app = FastAPI(title="Company AI API", version="0.1.0")

# Local-dev only: allow the Vite frontend origin.
# In production, restrict this to your real frontend origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(request: ChatRequest):
    try:
        return ask_company_ai(request.question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Chat request failed") from exc
