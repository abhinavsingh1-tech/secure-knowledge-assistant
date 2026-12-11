import sys
import chromadb
from app.audit.logger import audit_log
from mcp.server.fastmcp import FastMCP

from app.retrieval.retriever import (
    DB_PATH,
    COLLECTION_NAME,
    search_knowledge as retrieve_knowledge,
    build_access_filter,
)

from app.security.mcp_auth import get_mcp_team


mcp = FastMCP("Secure Knowledge Assistant")


def get_collection():
    client = chromadb.PersistentClient(path=DB_PATH)
    return client.get_collection(COLLECTION_NAME)

def audit_mcp_auth_failure(tool: str):
    audit_log(
        team="unknown",
        tool=tool,
        query="[request rejected: missing or invalid MCP API key]",
        outcome="unauthorized",
    )

@mcp.tool()
def search_knowledge(question: str, top_k: int = 5) -> dict:
    """Search company knowledge documents available to the authenticated team."""
    try:
        team = get_mcp_team()

        results = retrieve_knowledge(
            question=question,
            user_team=team,
            top_k=min(max(top_k, 1), 10),
        )

        outcome = "success" if results else "not_found"

        audit_log(
            team=team,
            tool="search_knowledge",
            query=question,
            outcome=outcome,
        )

        if not results:
            return {"answer": "I don't know"}

        return {
            "results": [
                {
                    "content": result["content"],
                    "metadata": result["metadata"],
                    "distance": result["distance"],
                }
                for result in results
            ]
        }

    except PermissionError:
        audit_mcp_auth_failure("search_knowledge")
        return {"answer": "I don't know"}

    except Exception as error:
        print(f"MCP search error: {type(error).__name__}: {error}", file=sys.stderr)
        return {"answer": "I don't know"}


@mcp.tool()
def get_document_section(doc_id: str, section_path: str) -> dict:
    """Retrieve an exact document section if the authenticated team can access it."""
    team = None

    try:
        team = get_mcp_team()

        collection = get_collection()
        access_filter = build_access_filter(team)

        query_filter = {
            "$and": [
                access_filter,
                {"doc_id": doc_id},
                {"section_path": section_path},
            ]
        }

        result = collection.get(
            where=query_filter,
            include=["documents", "metadatas"],
        )

        if not result["ids"]:
            audit_log(
                team=team,
                tool="get_document_section",
                query=f"{doc_id} | {section_path}",
                outcome="not_found",
            )
            return {"answer": "I don't know"}

        audit_log(
            team=team,
            tool="get_document_section",
            query=f"{doc_id} | {section_path}",
            outcome="success",
        )

        return {
            "content": result["documents"][0],
            "metadata": result["metadatas"][0],
        }

    except PermissionError:
        audit_mcp_auth_failure("get_document_section")
        return {"answer": "I don't know"}

    except Exception as error:
        print(
            f"MCP section error: {type(error).__name__}: {error}",
            file=sys.stderr,
        )

        if team:
            audit_log(
                team=team,
                tool="get_document_section",
                query=f"{doc_id} | {section_path}",
                outcome="error",
            )

        return {"answer": "I don't know"}



@mcp.tool()
def list_sources() -> dict:
    """List document sources available to the authenticated team."""
    team = None

    try:
        team = get_mcp_team()

        collection = get_collection()

        result = collection.get(
            where=build_access_filter(team),
            include=["metadatas"],
        )

        sources = {}

        for metadata in result["metadatas"]:
            doc_id = metadata["doc_id"]

            sources[doc_id] = {
                "doc_id": doc_id,
                "title": metadata["title"],
                "team": metadata["team"],
                "date": str(metadata["date"]),
                "version": metadata["version"],
            }

        audit_log(
            team=team,
            tool="list_sources",
            query="List accessible document sources",
            outcome="success",
        )

        return {"sources": list(sources.values())}

    except PermissionError:
        audit_mcp_auth_failure("list_sources")
        return {"answer": "I don't know"}

    except Exception as error:
        print(
            f"MCP sources error: {type(error).__name__}: {error}",
            file=sys.stderr,
        )

        if team:
            audit_log(
                team=team,
                tool="list_sources",
                query="List accessible document sources",
                outcome="error",
            )

        return {"answer": "I don't know"}


if __name__ == "__main__":
    mcp.run(transport="stdio")
