from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

from database import vector_store

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent

# Guide puts documents/ at the project root, but also mentions
# backend/documents. Support both, root first. The old code used
# Path("documents") relative to wherever you happened to run it.
CANDIDATES = [ROOT_DIR / "documents", BACKEND_DIR / "documents"]
DOCS_DIR = next((p for p in CANDIDATES if p.exists()), CANDIDATES[0])

splitter = RecursiveCharacterTextSplitter(
    chunk_size=800,
    chunk_overlap=120,
)


def load_chunks():
    all_chunks = []
    if not DOCS_DIR.exists():
        print(f"Documents folder not found: {DOCS_DIR}")
        return all_chunks

    for pdf_path in sorted(DOCS_DIR.glob("*.pdf")):
        pages = PyPDFLoader(str(pdf_path)).load()
        chunks = splitter.split_documents(pages)
        for chunk in chunks:
            chunk.metadata.update(
                {"source": pdf_path.name, "department": "IT", "access_level": "employee"}
            )
        all_chunks.extend(chunks)

    for txt_path in sorted(DOCS_DIR.glob("*.txt")) + sorted(DOCS_DIR.glob("*.md")):
        pages = TextLoader(str(txt_path), encoding="utf-8").load()
        chunks = splitter.split_documents(pages)
        for chunk in chunks:
            chunk.metadata.update(
                {"source": txt_path.name, "department": "IT", "access_level": "employee"}
            )
        all_chunks.extend(chunks)

    return all_chunks


if __name__ == "__main__":
    all_chunks = load_chunks()
    if not all_chunks:
        print(f"No PDF/TXT/MD files found in {DOCS_DIR}. Put a file there and rerun.")
    else:
        ids = vector_store.add_documents(all_chunks)
        print(f"Added {len(all_chunks)} chunks from {DOCS_DIR}.")
        print("Inserted IDs:", ids[:5])
