from pymongo import MongoClient
from langchain_ollama import OllamaEmbeddings
from langchain_mongodb import MongoDBAtlasVectorSearch

from config import (
    MONGODB_URI,
    DATABASE_NAME,
    COLLECTION_NAME,
    OLLAMA_BASE_URL,
    EMBEDDING_MODEL,
)

client = MongoClient(MONGODB_URI, serverSelectionTimeoutMS=5000)
client.admin.command("ping")
print("MongoDB connected successfully!")

database = client[DATABASE_NAME]
collection = database[COLLECTION_NAME]

embeddings = OllamaEmbeddings(
    model=EMBEDDING_MODEL,
    base_url=OLLAMA_BASE_URL,
)

vector_store = MongoDBAtlasVectorSearch(
    collection=collection,
    embedding=embeddings,
    index_name="vector_index",
    text_key="content",
    embedding_key="embedding",
    relevance_score_fn="cosine",
)

print("LangChain MongoDB Vector Store initialized!")
