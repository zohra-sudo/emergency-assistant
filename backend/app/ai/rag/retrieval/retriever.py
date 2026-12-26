from langchain_ollama import OllamaEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient, models

from ..ingestion.index_documents import get_embeddings, get_qdrant_client

# -----------------------------
# Configuration
# -----------------------------
OLLAMA_URL = "http://localhost:11434"
QDRANT_URL = "http://localhost:6333"
COLLECTION_NAME = "first_aid_knowledge"
EMBEDDING_MODEL = "qwen3-embedding:0.6b"
VECTOR_SIZE = 1024
TOP_K = 8

# -----------------------------
# Initialiser le Vector Store
# -----------------------------
def get_vector_store(client, embeddings):

    if not client.collection_exists(COLLECTION_NAME):
        raise RuntimeError(
            f"La collection '{COLLECTION_NAME}' n'existe pas."
        )

    return QdrantVectorStore(
        client=client,
        collection_name=COLLECTION_NAME,
        embedding=embeddings,
        distance=models.Distance.COSINE
    )


# -----------------------------
# Rechercher les chunks pertinents
# -----------------------------
def retrieve_documents(question, vector_store, k=TOP_K):
    if not question or not question.strip():
        raise ValueError("La question ne doit pas être vide.")

    results = vector_store.similarity_search_with_score(
        query=question,
        k=k
    )
    return results


# -----------------------------
# Afficher les résultats
# -----------------------------
def display_results(results):

    if not results:
        print("Aucun résultat trouvé.")
        return

    print(f"\nNombre de chunks retrouvés : {len(results)}")

    for index, (document, score) in enumerate(results, start=1):

        source = document.metadata.get(
            "source_name", "Source inconnue"
        )

        page = document.metadata.get(
            "pdf_page", "Page inconnue"
        )

        print("\n" + "=" * 60)
        print(f"CHUNK {index}")
        print("=" * 60)

        print(f"Source : {source}")
        print(f"Page : {page}")
        print(f"Score de similarité : {score:.4f}")

        print("\nContenu :")
        print(document.page_content)



# -----------------------------
# Programme principal
# -----------------------------

def main():

    client = None

    try:

        # 1. Initialiser les embeddings
        embeddings = get_embeddings()

        # 2. Connecter Qdrant
        client = get_qdrant_client()

        # 3. Initialiser le Vector Store
        vector_store = get_vector_store(
            client,
            embeddings
        )

        print("Connexion à Qdrant réussie !")
        print("Collection :", COLLECTION_NAME)

        # 4. Saisir une question
        question = input("\nPose ta question : ")

        # 5. Effectuer la recherche
        results = retrieve_documents(
            question,
            vector_store,
            k=TOP_K
        )

        # 6. Afficher les résultats
        display_results(results)

    finally:

        if client is not None:
            client.close()


if __name__ == "__main__":
    main()
