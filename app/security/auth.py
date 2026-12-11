
import os
import hmac
from app.audit.logger import audit_log
from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()

API_KEYS = {
    os.getenv("HR_API_KEY"): "hr",
    os.getenv("FINANCE_API_KEY"): "finance",
    os.getenv("GENERAL_API_KEY"): "general",
}


def get_current_team(x_api_key: str = Header(default=None, alias="X-API-Key")) -> str:
    if not x_api_key:
        audit_log(
            team="unknown",
            tool="ask",
            query="[request rejected: missing API key]",
            outcome="unauthorized",
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
        )

    for stored_key, team in API_KEYS.items():
        if stored_key and hmac.compare_digest(x_api_key, stored_key):
            return team

    audit_log(
        team="unknown",
        tool="ask",
        query="[request rejected: invalid API key]",
        outcome="unauthorized",
    )
    raise HTTPException(
        status_code=401,
        detail="Invalid or missing API key",
    )