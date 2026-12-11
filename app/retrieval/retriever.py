
from app.ingestion.embedder import generate_embeddings
import chromadb

DB_PATH = "./chroma_db"
COLLECTION_NAME = "company_knowledge"

# ChromaDB cosine distance: lower means more similar.
# Results above this threshold are treated as irrelevant.
MAX_DISTANCE = 0.35


def get_allowed_teams(user_team: str) -> list[str]:
    """Return teams the authenticated user is allowed to access."""
    access_map = {
        "hr": ["hr", "all"],
        "finance": ["finance", "all"],
        "general": ["all"],
    }

    if user_team not in access_map:
        raise ValueError("Invalid team")

    return access_map[user_team]


def build_access_filter(user_team: str) -> dict:
    """Build a ChromaDB filter that enforces team access."""
    allowed_teams = get_allowed_teams(user_team)

    if len(allowed_teams) == 1:
        return {"team": allowed_teams[0]}

    return {
        "$or": [{"team": team} for team in allowed_teams]
    }


def search_knowledge(
    question: str,
    user_team: str,
    top_k: int = 5,
) -> list[dict]:
    """Search only relevant documents the authenticated team can access."""

    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.get_collection(COLLECTION_NAME)

    access_filter = build_access_filter(user_team)
    query_embedding = generate_embeddings([question])[0]

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where=access_filter,
    )

    matches = []

    for i in range(len(results["ids"][0])):
        distance = results["distances"][0][i]

        if distance > MAX_DISTANCE:
            continue

        matches.append({
            "id": results["ids"][0][i],
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": distance,
        })

    return matches


if __name__ == "__main__":
    question = "What is the salary range for Band C?"

    for team in ["hr", "finance", "general"]:
        results = search_knowledge(question, team)

        print(f"\n--- {team.upper()} RESULTS ---")

        if not results:
            print("I don't know")
            continue

        for result in results:
            print(
                result["metadata"]["title"],
                "|",
                result["metadata"]["section"],
                "| Distance:",
                result["distance"],
            )
