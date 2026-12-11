
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

# Store audit logs separately from application output.
LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

AUDIT_FILE = LOG_DIR / "audit.log"

logger = logging.getLogger("knowledge_audit")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = logging.FileHandler(AUDIT_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


def audit_log(
    team: str,
    tool: str,
    query: str,
    outcome: str,
):
    """Write a security-safe audit event."""

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "team": team,
        "tool": tool,
        "query": query,
        "outcome": outcome,
    }

    logger.info(json.dumps(event, ensure_ascii=False))
