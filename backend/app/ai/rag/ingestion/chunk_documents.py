
import json
from pathlib import Path
from collections import Counter

from langchain_text_splitters import RecursiveCharacterTextSplitter
from .load_documents import load_all_documents


# Chemins du projet
PROJECT_ROOT = Path(__file__).resolve().parents[5]
PROCESSED_DIR = PROJECT_ROOT / "documents" / "processed"


def save_json(data, filename):

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    output_path = PROCESSED_DIR / filename

    with open(output_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=4
        )

    print(f"Fichier enregistré : {output_path}")


def create_chunks():

    # 1. Charger les documents nettoyés
    documents = load_all_documents()

    # 2. Vérifier les pages vides
    empty_pages = [
        doc for doc in documents
        if not doc.page_content.strip()
    ]

    print("\nNombre de pages vides :", len(empty_pages))

    # 3. Supprimer les pages totalement vides
    documents = [
        doc for doc in documents
        if doc.page_content.strip()
    ]

    # 4. Enregistrer les pages nettoyées
    cleaned_data = []

    for doc in documents:

        cleaned_data.append({
            "text": doc.page_content,
            "metadata": doc.metadata
        })

    save_json(
        cleaned_data,
        "cleaned_documents.json"
    )

    # 5. Découper les documents en chunks
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        separators=[
            "\n\n",
            "\n",
            ". ",
            " ",
            ""
        ]
    )

    chunks = text_splitter.split_documents(documents)

    print("\nNombre total de chunks :", len(chunks))

    # 6. Enregistrer les chunks
    chunks_data = []

    for index, chunk in enumerate(chunks):

        chunks_data.append({
            "chunk_id": index,
            "text": chunk.page_content,
            "metadata": chunk.metadata
        })

    save_json(
        chunks_data,
        "chunks.json"
    )

    # 7. Afficher les statistiques par source
    source_counts = Counter(
        chunk.metadata["source_name"]
        for chunk in chunks
    )

    print("\n--- STATISTIQUES DES CHUNKS ---")

    for source, count in source_counts.items():
        print(f"{source} : {count} chunks")

    # 8. Afficher quelques exemples
    print("\n--- EXEMPLES DE CHUNKS ---")

    for chunk in chunks[:3]:

        print("\nSource :", chunk.metadata["source_name"])
        print("Page :", chunk.metadata["pdf_page"])
        print("Texte :", chunk.page_content[:500])

    return chunks


if __name__ == "__main__":
    create_chunks()
