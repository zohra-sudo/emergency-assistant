
import os
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

client = OpenAI(
    api_key=os.getenv("LLM_API_KEY"),
    base_url=os.getenv("LLM_BASE_URL"),
    timeout=20.0,
    max_retries=0
)

try:
    print("Test de connexion à Groq...")

    response = client.chat.completions.create(
        model=os.getenv("LLM_MODEL"),
        messages=[
            {"role": "user", "content": "Réponds simplement : Bonjour"}
        ]
    )

    print("Connexion réussie !")
    print("Réponse :", response.choices[0].message.content)

except Exception as e:
    print("Type d'erreur :", type(e).__name__)
    print("Détail :", repr(e))

    if getattr(e, "__cause__", None):
        print("Cause :", repr(e.__cause__))
