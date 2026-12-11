
from fastapi import FastAPI, Depends
from pydantic import BaseModel, Field
from app.audit.logger import audit_log
from app.security.auth import get_current_team
from app.agent.graph import ask_agent

app = FastAPI(
    title="Secure Knowledge Assistant",
    version="1.0.0",
)


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class AskResponse(BaseModel):
    team: str
    question: str
    answer: str


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/ask", response_model=AskResponse)
def ask_question(
    request: AskRequest,
    team: str = Depends(get_current_team)
):
    try:
        answer = ask_agent(
            question=request.question,
            team=team
        )

        outcome = (
            "not_found"
            if answer.strip() == "I don't know"
            else "success"
        )

        audit_log(
            team=team,
            tool="ask",
            query=request.question,
            outcome=outcome,
        )

        return {
            "team": team,
            "question": request.question,
            "answer": answer,
        }

    except Exception:
        audit_log(
            team=team,
            tool="ask",
            query=request.question,
            outcome="error",
        )
        raise