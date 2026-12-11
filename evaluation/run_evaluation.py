
import json
import re
from pathlib import Path

import requests
from dotenv import load_dotenv
import os

load_dotenv()

API_URL = "http://127.0.0.1:8000/ask"

API_KEYS = {
    "hr": os.getenv("HR_API_KEY"),
    "finance": os.getenv("FINANCE_API_KEY"),
    "general": os.getenv("GENERAL_API_KEY"),
}


def normalize(text):
    """Normalize punctuation and whitespace without changing word boundaries."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def extract_citations(answer):
    """Extract document title and section path from each citation."""
    pattern = re.compile(
        r"\[Source:\s*([^,\]]+),\s*Section:\s*([^\]]+)\]",
        re.IGNORECASE,
    )

    return [
        (normalize(title), normalize(section))
        for title, section in pattern.findall(answer)
    ]


def check_answer(question, answer):
    """
    Check whether all required factual details appear in the answer.

    expected_all allows multiple independent facts to be checked.
    """
    normalized_answer = normalize(answer)

    expected_all = question.get("expected_all")

    if expected_all:
        return all(
            normalize(item) in normalized_answer
            for item in expected_all
        )

    expected = question.get("expected", "")

    if not expected:
        return False

    return normalize(expected) in normalized_answer


def check_citations(question, answer):
    """
    Check that all expected source-section pairs are present.

    Supports:
    - expected_citations: list of acceptable citation pairs.
    - Legacy expected_source and expected_section fields.
    """
    actual_citations = extract_citations(answer)

    if not actual_citations:
        return False

    expected_citations = question.get("expected_citations")

    if expected_citations:
        for expected in expected_citations:
            expected_source = normalize(expected["source"])
            expected_section = normalize(expected["section"])

            citation_found = any(
                source == expected_source and section == expected_section
                for source, section in actual_citations
            )

            if not citation_found:
                return False

        return True

    expected_source = question.get("expected_source")
    expected_section = question.get("expected_section")

    if not expected_source or not expected_section:
        return False

    expected_source = normalize(expected_source)
    expected_section = normalize(expected_section)

    return any(
        source == expected_source and section == expected_section
        for source, section in actual_citations
    )


def evaluate_question(question):
    team = question["team"]
    api_key = API_KEYS.get(team)

    if not api_key:
        return {
            "id": question["id"],
            "status": "ERROR",
            "reason": f"Missing API key for team: {team}",
        }

    try:
        response = requests.post(
            API_URL,
            headers={"X-API-Key": api_key},
            json={"question": question["question"]},
            timeout=120,
        )

        response.raise_for_status()

        answer = response.json()["answer"]

        if question["should_answer"]:
            answer_correct = check_answer(question, answer)
            citation_correct = check_citations(question, answer)

            passed = answer_correct and citation_correct

        else:
            answer_correct = answer.strip() == "I don't know"
            citation_correct = True
            passed = answer_correct

        return {
            "id": question["id"],
            "team": team,
            "question": question["question"],
            "answer": answer,
            "answer_correct": answer_correct,
            "citation_correct": citation_correct,
            "passed": passed,
        }

    except Exception as error:
        return {
            "id": question["id"],
            "team": team,
            "status": "ERROR",
            "reason": str(error),
        }


def main():
    questions_path = Path("evaluation/questions.json")
    results_path = Path("evaluation/results/evaluation_results.json")

    with questions_path.open("r", encoding="utf-8") as file:
        questions = json.load(file)

    results = []

    print(f"\nRunning evaluation for {len(questions)} questions...\n")

    for question in questions:
        result = evaluate_question(question)
        results.append(result)

        status = "PASS" if result.get("passed") else "FAIL"

        print(f"{result['id']}: {status}")

        if result.get("reason"):
            print("  Reason:", result["reason"])

        if result.get("answer"):
            print("  Answer:", result["answer"])

        if result.get("status") != "ERROR" and question["should_answer"]:
            print("  Answer correct:", result["answer_correct"])
            print("  Citation correct:", result["citation_correct"])

    passed = sum(
        1 for result in results
        if result.get("passed")
    )

    total = len(results)

    report = {
        "total_questions": total,
        "passed": passed,
        "failed": total - passed,
        "accuracy_percent": round(
            (passed / total) * 100, 2
        ) if total else 0,
        "results": results,
    }

    results_path.parent.mkdir(parents=True, exist_ok=True)

    with results_path.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, ensure_ascii=False)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total questions : {total}")
    print(f"Passed          : {passed}")
    print(f"Failed          : {total - passed}")
    print(f"Accuracy        : {report['accuracy_percent']}%")
    print(f"\nDetailed results saved to: {results_path}")


if __name__ == "__main__":
    main()
