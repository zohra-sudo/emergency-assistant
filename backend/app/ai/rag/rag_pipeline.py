
from app.ai.rag.retrieval.retriever import (
    get_vector_store,
    retrieve_documents,
    TOP_K
)

from app.ai.rag.ingestion.index_documents import (
    get_embeddings,
    get_qdrant_client
)


def build_context(results):
    """
    Transforme les chunks retrouvés en contexte textuel
    destiné au LLM.
    """

    if not results:
        return "Aucun contexte pertinent n'a été retrouvé."

    context_parts = []

    for index, (document, score) in enumerate(results, start=1):

        source = document.metadata.get(
            "source_name", "Source inconnue"
        )

        page = document.metadata.get(
            "pdf_page", "Page inconnue"
        )

        content = document.page_content

        context_parts.append(
            f"""
[Document {index}]
Source : {source}
Page : {page}
Contenu :
{content}
"""
        )

    return "\n".join(context_parts)


def run_rag(question):
    """
    Pipeline RAG :
    Question -> Retrieval -> Construction du contexte.
    """

    client = None

    try:
        embeddings = get_embeddings()
        client = get_qdrant_client()

        vector_store = get_vector_store(
            client,
            embeddings
        )

        results = retrieve_documents(
            question,
            vector_store,
            k=TOP_K
        )

        context = build_context(results)

        sources = [
            {
                "source": doc.metadata.get(
                    "source_name", "Source inconnue"
                ),
                "page": doc.metadata.get(
                    "pdf_page", "Page inconnue"
                ),
                "score": score
            }
            for doc, score in results
        ]

        return {
            "question": question,
            "context": context,
            "sources": sources
        }

    finally:
        if client is not None:
            client.close()
