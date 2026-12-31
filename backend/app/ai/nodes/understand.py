
import json
import logging

from app.ai.llm.client import chat_json

logger = logging.getLogger("uvicorn.error")

SYSTEM_PROMPT = """
Tu es le module de compréhension d'un assistant de premiers secours.

Ta tâche est de classifier le DERNIER message de l'utilisateur.
L'historique sert uniquement à comprendre les références aux messages précédents.
Il ne doit jamais remplacer le sens du dernier message.

INTENTIONS POSSIBLES :

1. first_aid_question :
L'utilisateur pose une question générale ou demande des informations
sur les premiers secours, sans décrire clairement une urgence réelle
en cours.

Exemples :
- "Comment faire si une personne perd connaissance ?"
- "Quelles sont les premières étapes en cas d'étouffement ?"
- "ما هي الإسعافات الأولية في حالة الاختناق؟"
- "بغيت نعرف شنو هي الإسعافات الأولية فحالة الإغماء؟"

2. emergency_declaration :
L'utilisateur décrit une situation réelle, actuelle et potentiellement
dangereuse qui nécessite une intervention immédiate.

Exemples :
- "Mon frère vient de perdre connaissance et ne répond plus."
- "Une personne est en train de s'étouffer devant moi."
- "كاين واحد طاح وما بقاش كيجاوبني."
- "صاحبي ما بقاش كيتنفس."

3. find_medical_service :
L'utilisateur cherche un médecin, une pharmacie ou un service médical.

4. greeting :
L'utilisateur dit simplement bonjour ou salue l'assistant.

5. other :
Toute autre demande.

RÈGLES IMPORTANTES :
- Une question sur une situation médicale ne signifie PAS automatiquement
  qu'une urgence réelle est en cours.
- Les mots "perd connaissance", "étouffement", "brûlure" ou "saignement"
  ne suffisent pas à eux seuls pour choisir emergency_declaration.
- Cherche des indices indiquant que la situation se déroule réellement
  maintenant : "vient de", "est en train de", "devant moi", "maintenant",
  ou une description explicite d'une victime présente.
- Si l'utilisateur décrit une urgence réelle, choisis emergency_declaration.
- Si l'utilisateur demande des informations générales, choisis first_aid_question.
- Ne donne jamais de gestes médicaux détaillés dans ce module.
- En cas d'urgence réelle, rappelle brièvement d'appeler les secours
  (141, 15 ou 112) et pose une seule question courte.
- Pour une question générale, donne une courte phrase d'accueil.
- Détecte correctement le français, l'arabe standard et la darija marocaine.
- La darija peut être écrite en arabe ou en alphabet latin (Arabizi).
- Utilise "darija" pour la darija, "ar" pour l'arabe standard et "fr"
  pour le français.

SCÉNARIO :
Choisis parmi :
arret_cardiaque, etouffement, hemorragie, brulure,
inconscience, avc, autre, inconnu.

Réponds UNIQUEMENT avec un JSON valide :
{
  "intent": "first_aid_question",
  "scenario": "inconscience",
  "language": "fr",
  "reply": "Je vais vous aider à trouver les informations nécessaires."
}
"""

FALLBACK = {
    "intent": "other",
    "scenario": "inconnu",
    "language": "fr",
    "reply": "Je n'ai pas bien compris. Pouvez-vous reformuler votre demande ?",
}

VALID_INTENTS = {
    "emergency_declaration",
    "first_aid_question",
    "find_medical_service",
    "greeting",
    "other",
}

VALID_SCENARIOS = {
    "arret_cardiaque",
    "etouffement",
    "hemorragie",
    "brulure",
    "inconscience",
    "avc",
    "autre",
    "inconnu",
}

VALID_LANGUAGES = {"fr", "ar", "darija", "other"}


def understand_and_reply(history: list[dict], user_text: str) -> dict:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    # L'historique aide à comprendre les références,
    # mais le dernier message reste prioritaire.
    messages += history[-6:]

    messages.append({
        "role": "user",
        "content": user_text
    })

    raw = chat_json(messages)
    logger.info("Réponse brute du modèle (understand) : %s", raw)

    try:
        data = json.loads(raw)

        intent = str(data.get("intent", "other")).strip().lower()
        scenario = str(data.get("scenario", "inconnu")).strip().lower()
        language = str(data.get("language", "fr")).strip().lower()

        if intent not in VALID_INTENTS:
            intent = "other"

        if scenario not in VALID_SCENARIOS:
            scenario = "inconnu"

        if language not in VALID_LANGUAGES:
            language = "other"

        return {
            "intent": intent,
            "scenario": scenario,
            "language": language,
            "reply": data.get("reply") or FALLBACK["reply"],
        }

    except (json.JSONDecodeError, TypeError, AttributeError):
        logger.exception("Impossible de lire le JSON retourné par le modèle.")
        return FALLBACK.copy()
