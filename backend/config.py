import os
from pathlib import Path

from dotenv import load_dotenv

# Always load backend/.env (next to this file), regardless of the
# directory you run Python from. The old load_dotenv() only found the
# .env when your terminal was inside backend/, which made the same
# command work in one folder and silently fail in another.
load_dotenv(Path(__file__).resolve().parent / ".env", override=True)

MONGODB_URI = os.getenv("MONGODB_URI")
if not MONGODB_URI:
    raise RuntimeError(
        "MONGODB_URI is missing. Copy backend/.env.example to backend/.env "
        "and set the MongoDB username/password you used in docker-compose.yml."
    )

# NOTE: your real database in MongoDB Compass is `companyai` (no
# underscore), not `company_ai`. They are two different databases.
DATABASE_NAME = os.getenv("DATABASE_NAME", "companyai")

COLLECTION_NAME = os.getenv("COLLECTION_NAME", "document_chunks")

OLLAMA_BASE_URL = os.getenv(
    "OLLAMA_BASE_URL",
    "http://localhost:11434",
)

LLM_MODEL = os.getenv(
    "LLM_MODEL",
    "qwen2:7b",
)

EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL",
    "nomic-embed-text",
)
