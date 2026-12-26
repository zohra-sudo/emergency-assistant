import os
from dotenv import load_dotenv
from qdrant_client import QdrantClient

load_dotenv()

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")

QDRANT_COLLECTION = os.getenv(
    "QDRANT_COLLECTION",
    "first_aid_knowledge"
)

client = QdrantClient(url=QDRANT_URL)