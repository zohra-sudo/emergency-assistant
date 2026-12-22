from openai import OpenAI
from app.core.config import get_settings

s = get_settings()
client = OpenAI(api_key=s.llm_api_key, base_url=s.llm_base_url)

for m in sorted(client.models.list().data, key=lambda m: m.id):
    print(m.id)