import json

from app.ai.llm.client import chat_json


TRANSLATION_PROMPT = """
Tu es un traducteur spécialisé dans les questions de premiers secours.

Ta tâche est uniquement de traduire la question de l'utilisateur
en français pour permettre une recherche documentaire.

RÈGLES :
- Si la question est en arabe standard, traduis-la en français.
- Si elle est en darija marocaine, traduis-la en français.
- Tu dois aussi comprendre la darija écrite en alphabet latin
  et avec des chiffres (exemples : kifach, wa3i, 3lach).
- Conserve exactement le sens de la question.
- Ne réponds jamais à la question.
- N'ajoute aucune information médicale.
- Ne transforme pas une question en une autre question.
- Si un terme est ambigu, conserve son sens le plus probable
  sans inventer de détails.

Réponds uniquement en JSON :
{
    "translated_question": "Question traduite en français"
}
"""


def translate_query_to_french(question: str, language: str) -> str:

    if not question or not question.strip():
        raise ValueError("La question ne doit pas être vide.")

    # Pas de traduction si la question est déjà en français
    if language == "fr":
        return question

    # Traduction uniquement pour l'arabe et la darija
    if language not in ("ar", "darija"):
        return question

    messages = [
        {
            "role": "system",
            "content": TRANSLATION_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]

    raw_response = chat_json(messages)
    data = json.loads(raw_response)

    translated_question = data.get("translated_question")

    if not isinstance(translated_question, str):
        raise ValueError("La traduction retournée est invalide.")

    if not translated_question.strip():
        raise ValueError("La traduction est vide.")

    return translated_question.strip()
