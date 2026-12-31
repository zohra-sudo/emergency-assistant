import json
from app.ai.llm.client import chat_json

SYSTEM_PROMPT = """Tu es l'assistant d'un chatbot de premiers secours au Maroc.
Ton rôle est UNIQUEMENT de comprendre le message de l'utilisateur et de lui répondre
de façon très brève, calme et claire (1 à 2 phrases courtes, l'utilisateur est stressé).

RÈGLES STRICTES :
- Tu ne donnes JAMAIS toi-même de geste médical, de dosage, de médicament ou de
  conseil de soins.
- Les réponses aux questions de premiers secours seront générées séparément
  par un module RAG à partir de documents documentaires.
- Ton rôle est de détecter l'intention, le scénario et la langue.
- Si une urgence est détectée : rappelle d'appeler 141, 15 ou 112 en haut-parleur,
  puis pose UNE seule question courte (ex. : la personne est-elle consciente ? respire-t-elle ?).
- Si le message est flou, pose UNE question de clarification courte.
- Réponds dans la langue de l'utilisateur : français, arabe standard ou darija marocaine
  (en darija, réponds en darija).
- Reconnais la darija marocaine même lorsqu'elle est écrite
  avec l'alphabet latin et des chiffres (Arabizi),
  par exemple : kifach, wa3i, 3lach, chno, wach.
- Dans ce cas, retourne "darija" dans le champ language.

Réponds UNIQUEMENT avec un objet JSON de cette forme :
{
  "intent": "emergency_declaration | first_aid_question | find_medical_service | greeting | other",
  "scenario": "arret_cardiaque | etouffement | hemorragie | brulure | inconscience | avc | autre | inconnu",
  "language": "fr | ar | darija | other",
  "reply": "ta réponse courte"
}"""

FALLBACK = {
    "intent": "other",
    "scenario": "inconnu",
    "language": "fr",
    "reply": "Je n'ai pas bien compris. Pouvez-vous répéter en une phrase courte ?",
}


def understand_and_reply(history: list[dict], user_text: str) -> dict:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += history[-10:]  # on garde seulement les derniers échanges
    messages.append({"role": "user", "content": user_text})

    raw = chat_json(messages)
    try:
        data = json.loads(raw)
        return {
            "intent": data.get("intent", "other"),
            "scenario": data.get("scenario", "inconnu"),
            "language": data.get("language", "fr"),
            "reply": data.get("reply") or FALLBACK["reply"],
        }
    except json.JSONDecodeError:
        return FALLBACK