
import os

from dotenv import load_dotenv

from app.security.auth import API_KEYS
from app.security.auth import get_current_team

load_dotenv()


def get_mcp_team() -> str:
    """Authenticate the MCP process using its configured API key."""

    api_key = os.getenv("MCP_API_KEY")

    if not api_key:
        raise PermissionError("Invalid or missing API key")

    for stored_key, team in API_KEYS.items():
        if stored_key and api_key == stored_key:
            return team

    raise PermissionError("Invalid or missing API key")
