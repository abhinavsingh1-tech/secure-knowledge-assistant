
from app.retrieval.retriever import search_knowledge

tests = [
    {
        "team": "hr",
        "question": "How long should an HR investigation take under the disciplinary process?"
    },
    {
        "team": "finance",
        "question": "What approvals and quotes are required for a 7500 USD purchase?"
    },
    {
        "team": "hr",
        "question": "How many days of annual leave do full-time employees receive?"
    }
]

for test in tests:
    print("\n" + "=" * 70)
    print("TEAM:", test["team"])
    print("QUESTION:", test["question"])

    results = search_knowledge(
        question=test["question"],
        user_team=test["team"],
        top_k=10
    )

    for index, result in enumerate(results, start=1):
        metadata = result["metadata"]

        print(f"\nResult {index}")
        print("Title:", metadata["title"])
        print("Section:", metadata["section_path"])
        print("Distance:", round(result["distance"], 4))
        print("Content:", result["content"][:500])
