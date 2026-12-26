
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader

from .clean_documents import clean_text


PROJECT_ROOT = Path(__file__).resolve().parents[5]

RAW_DIR = PROJECT_ROOT / "documents" / "protocols"


PDF_FILES = {
    "GES": {
        "path": RAW_DIR / "GES_site_MS.pdf",
        "pages": (7, 40)
    },

    "IFRC": {
        "path": RAW_DIR / (
            "IFRC_International_First_Aid_Resuscitation_and_Education_Guidelines_2025.pdf"
        ),
        "pages": (113, 522)
    }
}


def load_pdf(source_name, config):

    pdf_path = config["path"]
    first_page, last_page = config["pages"]

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {pdf_path}"
        )

    loader = PyPDFLoader(str(pdf_path))
    all_documents = loader.load()

    selected_documents = []

    for doc in all_documents:

        # PyPDFLoader utilise des pages indexées à partir de 0.
        # Nos plages de sélection commencent à 1.
        page_number = doc.metadata.get("page", 0) + 1

        if first_page <= page_number <= last_page:

            doc.page_content = clean_text(
                doc.page_content,
                source_name
            )

            # Ajouter des métadonnées utiles pour le RAG
            doc.metadata["source_name"] = source_name
            doc.metadata["pdf_page"] = page_number

            selected_documents.append(doc)

    return selected_documents


def load_all_documents():

    all_documents = []

    for source_name, config in PDF_FILES.items():

        documents = load_pdf(source_name, config)

        print(f"\nSource : {source_name}")
        print(f"Pages conservées : {len(documents)}")

        all_documents.extend(documents)

    print("\nTotal des pages conservées :", len(all_documents))

    return all_documents


if __name__ == "__main__":

    documents = load_all_documents()

    for doc in documents[:3]:
        print("\nSource :", doc.metadata["source_name"])
        print("Page PDF :", doc.metadata["pdf_page"])
        print(doc.page_content[:500])
