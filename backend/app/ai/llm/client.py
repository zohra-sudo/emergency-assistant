from openai import OpenAI
from app.core.config import get_settings

_settings = get_settings()
_client = OpenAI(api_key=_settings.llm_api_key, base_url=_settings.llm_base_url)


def chat_json(messages: list[dict]) -> str:
    """Appelle le LLM et renvoie le texte brut (attendu : un JSON)."""
    response = _client.chat.completions.create(
        model=_settings.llm_model,
        messages=messages,
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    return response.choices[0].message.content or "{}"