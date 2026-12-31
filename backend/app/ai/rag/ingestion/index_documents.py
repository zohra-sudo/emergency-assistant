import os
import uuid

from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models

from .chunk_documents import create_chunks

# -----------------------------
# Configuration
# -----------------------------
""" Pour le développement local
OLLAMA_URL = "http://localhost:11434"

QDRANT_URL = "http://localhost:6333
"""

""" Pour le déploiement dans Docker Compose avec le réseau interne
OLLAMA_URL = "http://host.docker.internal:11434"

QDRANT_URL = "http://qdrant:6333"
"""

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://host.docker.internal:11434"
)

QDRANT_URL = os.getenv(
    "QDRANT_URL",
    "http://localhost:6333"
)

COLLECTION_NAME = "first_aid_knowledge"

EMBEDDING_MODEL = "qwen3-embedding:0.6b"
VECTOR_SIZE = 1024


# -----------------------------
# Initialiser les embeddings
# -----------------------------
def get_embeddings():

    embeddings = OllamaEmbeddings(
        model=EMBEDDING_MODEL,
        base_url=OLLAMA_URL
    )
    return embeddings

# -----------------------------
# Connecter Qdrant
# -----------------------------
def get_qdrant_client():
    client = QdrantClient(url=QDRANT_URL)
    return client


# -----------------------------
# Recréer la collection
# -----------------------------
def create_collection_if_not_exists(client):

    # Vérifier si la collection existe déjà
    if client.collection_exists(COLLECTION_NAME):
        print(f"La collection '{COLLECTION_NAME}' existe déjà. Aucune modification effectuée.")
        return

    # Créer la collection uniquement si elle n'existe pas
    client.create_collection(
        collection_name=COLLECTION_NAME,
        vectors_config=models.VectorParams(
            size=VECTOR_SIZE,
            distance=models.Distance.COSINE
        )
    )

    print(f"Collection '{COLLECTION_NAME}' créée avec succès.")

# -----------------------------
# Générer des IDs stables
# -----------------------------
def generate_chunk_ids(chunks):
    ids = []
    for index, chunk in enumerate(chunks):
       source = chunk.metadata.get(
            "source_name",
            chunk.metadata.get("source", "unknown")
        )

       page = chunk.metadata.get(
            "pdf_page",
            chunk.metadata.get("page", 0)
       )

       unique_value = (
           f"{source}_{page}_{index}_{chunk.page_content}"
       )

       chunk_id = str(
           uuid.uuid5(uuid.NAMESPACE_URL, unique_value)
       )

       ids.append(chunk_id)
    return ids


# -----------------------------
# Indexer les chunks
# -----------------------------
def index_documents():

    client = None

    try:
        client = get_qdrant_client()
        # Vérifier si la collection existe déjà
        if client.collection_exists(COLLECTION_NAME):
            info = client.get_collection(COLLECTION_NAME)

            if info.points_count > 0:
                print(
                    f"Collection déjà indexée : "
                    f"{info.points_count} chunks."
                )
                print("Indexation ignorée.")
                return
            
        # 1. Récupérer les chunks
        chunks = create_chunks()

        if not chunks:
            print("Aucun chunk à indexer.")
            return

        print(f"Nombre de chunks à indexer : {len(chunks)}")

        # 2. Initialiser les embeddings
        embeddings = get_embeddings()

        # Vérifier la dimension des embeddings
        test_vector = embeddings.embed_query(
            "Test du modèle d'embeddings"
        )

        actual_size = len(test_vector)

        print("Dimension des embeddings :", actual_size)

        if actual_size != VECTOR_SIZE:
            raise ValueError(
                f"Dimension incorrecte : {actual_size} "
                f"au lieu de {VECTOR_SIZE}"
            )


        # 4. Créer la collection s'elle n'existe pas
        create_collection_if_not_exists(client)

        # 5. Générer des IDs stables
        ids = generate_chunk_ids(chunks)

        # 6. Initialiser le Vector Store
        vector_store = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings,
            distance=models.Distance.COSINE
        )

        # 7. Enregistrer les documents et leurs embeddings
        vector_store.add_documents(
            documents=chunks,
            ids=ids
        )

        print("\nIndexation terminée avec succès !")
        print("Collection :", COLLECTION_NAME)
        print("Chunks indexés :", len(chunks))

        # Vérifier le nombre de points dans Qdrant
        collection_info = client.get_collection(COLLECTION_NAME)

        print("Nombre total de points dans Qdrant :",
              collection_info.points_count)

    finally:

        if client is not None:
            client.close()



if __name__ == "__main__":
    index_documents()