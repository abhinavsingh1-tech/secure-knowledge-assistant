
from pathlib import Path
import chromadb

from app.ingestion.loader import load_documents
from app.ingestion.embedder import generate_embeddings


DB_PATH = "./chroma_db"
COLLECTION_NAME = "company_knowledge"


def is_active_document(document: dict) -> bool:
    """Exclude all superseded document versions."""

    status = str(document.get("status", "active")).strip().lower()

    return not status.startswith("superseded")


def index_documents():
    documents = load_documents()

    # Exclude superseded documents.
    documents = [
        document for document in documents
        if is_active_document(document)
    ]

    print(f"Documents to index: {len(documents)}")

    client = chromadb.PersistentClient(path=DB_PATH)

    # Rebuild the collection on each ingestion run.
    try:
        client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass

    collection = client.create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    batch_size = 20

    for start in range(0, len(documents), batch_size):
        batch = documents[start:start + batch_size]

        texts = [
            document["content"]
            for document in batch
        ]

        embeddings = generate_embeddings(texts)

        ids = [
            f"{document['doc_id']}_{start + i}"
            for i, document in enumerate(batch)
        ]

        metadatas = []

        for document in batch:
            metadatas.append({
                "doc_id": str(document["doc_id"]),
                "title": str(document["title"]),
                "team": str(document["team"]),
                "date": str(document["date"]),
                "version": str(document["version"]),
                "section": str(document["section"]),
                "status": str(document.get("status", "active")),
                "parent_section": str(document["parent_section"]),
                "section_path": str(document["section_path"]),
                "filename": str(document["filename"]),
            })

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        print(f"Indexed {min(start + batch_size, len(documents))}/{len(documents)}")

    print(f"\nIndexing complete. Total chunks: {collection.count()}")


if __name__ == "__main__":
    index_documents()
