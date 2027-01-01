from fastapi import FastAPI

app = FastAPI(
    title="Emergency Assistant - Agent 2",
    description="Agent de traitement automatique des urgences",
    version="1.0.0"
)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "agent": "agent_2"
    }