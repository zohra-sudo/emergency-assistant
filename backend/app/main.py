import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.db import conversation_models, models  # noqa: F401  (enregistre les tables)
from app.db.session import Base, engine
from app.modules import auth, chat, conversations, voice

from app.modules.emergency_router import router as emergency_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Crée les tables au démarrage ; réessaie si PostgreSQL n'est pas encore prêt
    for _ in range(15):
        try:
            Base.metadata.create_all(bind=engine)
            break
        except Exception:
            time.sleep(2)
    else:
        raise RuntimeError("Base de données inaccessible")
    yield


app = FastAPI(title="Emergency Assistant", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(conversations.router)
app.include_router(voice.router)

app.include_router(emergency_router)


@app.get("/health")
def health():
    return {"status": "ok"}


# Page de test (à garder en dernier)
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.is_dir():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    print(f"[WARN] Dossier static introuvable : {STATIC_DIR}")
