
from app.ingestion.embedder import generate_embeddings
from sentence_transformers import CrossEncoder
import chromadb

DB_PATH = "./chroma_db"
COLLECTION_NAME = "company_knowledge"

# ChromaDB cosine distance: lower means more similar.
MAX_DISTANCE = 0.35

# Retrieve more candidates than we ultimately return.
RETRIEVAL_CANDIDATES = 15

# Cross-encoder model used to rerank retrieved sections.
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

_reranker = None


def get_reranker():
    """Load the cross-encoder once and reuse it."""
    global _reranker

    if _reranker is None:
        _reranker = CrossEncoder(
            RERANKER_MODEL,
            device="cpu",
        )

    return _reranker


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
    """
    Retrieve accessible knowledge sections and rerank them
    using a cross-encoder relevance model.
    """

    if top_k < 1:
        raise ValueError("top_k must be greater than zero")

    client = chromadb.PersistentClient(path=DB_PATH)
    collection = client.get_collection(COLLECTION_NAME)

    # Apply team access restrictions before retrieving candidates.
    access_filter = build_access_filter(user_team)

    collection_count = collection.count()

    if collection_count == 0:
        return []

    query_embedding = generate_embeddings([question])[0]

    candidate_count = min(
        max(top_k * 3, RETRIEVAL_CANDIDATES),
        collection_count,
    )

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_count,
        where=access_filter,
    )

    candidates = []

    for i in range(len(results["ids"][0])):
        distance = results["distances"][0][i]

        # Discard irrelevant vector-search results.
        if distance > MAX_DISTANCE:
            continue

        candidates.append({
            "id": results["ids"][0][i],
            "content": results["documents"][0][i],
            "metadata": results["metadatas"][0][i],
            "distance": distance,
        })

    if not candidates:
        return []

    # Cross-encoder evaluates the question and each retrieved section.
    reranker = get_reranker()

    pairs = [
        (question, candidate["content"])
        for candidate in candidates
    ]

    scores = reranker.predict(
        pairs,
        batch_size=16,
        show_progress_bar=False,
    )

    # Attach reranking scores.
    for candidate, score in zip(candidates, scores):
        candidate["rerank_score"] = float(score)

    # Higher cross-encoder scores indicate greater relevance.
    candidates.sort(
        key=lambda item: item["rerank_score"],
        reverse=True,
    )

    return candidates[:top_k]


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
                round(result["distance"], 4),
                "| Rerank score:",
                round(result["rerank_score"], 4),
            )
