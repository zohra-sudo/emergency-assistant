
from fastapi import FastAPI, HTTPException
from graph.workflow import create_emergency_workflow

app = FastAPI(
    title="Emergency Agent 2 API",
    description="API de traitement des rapports d'urgence",
    version="1.0.0"
)

# Création du workflow LangGraph
workflow = create_emergency_workflow()


@app.get("/")
def home():
    return {
        "message": "Agent 2 is running",
        "status": "OK"
    }


@app.post("/process-emergency")
def process_emergency(data: dict):

    try:
        # Déclencher automatiquement le workflow
        result = workflow.invoke({
            "raw_data": data
        })

        # Vérifier les erreurs
        if result.get("error"):
            raise HTTPException(
                status_code=422,
                detail=result["error"]
            )

        # Retourner le résultat à Agent 1
        return {
            "status": "SUCCESS",
            "report": result.get("generated_report"),
            "emergency_response": result.get("emergency_response")
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


@app.post("/mock-emergency-service")
def mock_emergency_service(data: dict):
    """
    Service d'urgence simulé.
    Reçoit le JSON transmis par Agent 2.
    """

    print("\n========== SERVICE D'URGENCE SIMULÉ ==========")
    print("JSON reçu :")
    print(data)
    print("==============================================")

    return {
        "status": "RECEIVED",
        "message": "Le service d'urgence simulé a reçu les données.",
        "report_id": data.get("report_id")
    }
