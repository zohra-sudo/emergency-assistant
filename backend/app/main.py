from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.modules import chat, voice

app = FastAPI(title="Emergency Assistant")

app.include_router(chat.router)
app.include_router(voice.router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Page de test (à garder en dernier)
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    print(f"[WARN] Dossier static introuvable : {STATIC_DIR}")