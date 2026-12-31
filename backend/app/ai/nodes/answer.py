
import json

from app.ai.llm.client import chat_json


SYSTEM_PROMPT = """
Tu es un assistant intelligent de premiers secours au Maroc.

Ton rôle est de répondre aux questions de premiers secours
en utilisant exclusivement le CONTEXTE DOCUMENTAIRE fourni.

RÈGLES STRICTES :
- Réponds dans la langue demandée : français, arabe standard ou darija marocaine.
- Utilise des phrases courtes, simples et rassurantes.
- Ne fabrique jamais de gestes médicaux, de médicaments ou de recommandations.
- Ne donne aucune information médicale qui n'est pas présente dans le contexte.
- Si le contexte est insuffisant, indique-le clairement.
- Ne confonds pas les différents scénarios médicaux.
- En cas d'urgence, rappelle d'appeler les secours : 141, 15 ou 112.
- Donne ensuite les consignes pertinentes présentes dans le contexte documentaire.
- Utilise des phrases courtes, simples et directement compréhensibles.
- Ne retarde jamais l'appel aux secours.

Réponds UNIQUEMENT avec un objet JSON de cette forme :
{
    "reply": "Ta réponse destinée à l'utilisateur"
}
"""


def answer_with_context(
    question: str,
    context: str,
    language: str
) -> str:

    if not context or not context.strip():
        return (
            "Je ne dispose pas d'informations documentaires "
            "suffisantes pour répondre à cette question."
        )

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": f"""
LANGUE : {language}

CONTEXTE DOCUMENTAIRE :
{context}

QUESTION DE L'UTILISATEUR :
{question}

Formule une réponse claire en respectant strictement les règles.
"""
        }
    ]

    try:
        raw_response = chat_json(messages)
        data = json.loads(raw_response)

        reply = data.get("reply")

        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Réponse du LLM invalide.")

        return reply.strip()

    except Exception as e:
        print(f"Erreur lors de la génération de la réponse : {e}")
        return (
            "Je rencontre une difficulté pour formuler une réponse. "
            "En cas d'urgence, contactez les secours."
        )
