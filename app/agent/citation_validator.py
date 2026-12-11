
import re


def validate_citations(answer: str, documents: list[dict]) -> bool:
    """
    Validate that:
    1. The answer contains factual text.
    2. At least one citation is present.
    3. Every citation matches a retrieved document and exact section.
    4. Each citation has its own bracket.
    """

    answer = answer.strip()

    if answer == "I don't know":
        return True

    if not answer or not documents:
        return False

    citation_pattern = re.compile(
        r"\[Source:\s*([^,\]]+),\s*Section:\s*([^\]]+)\]"
    )

    citations = citation_pattern.findall(answer)

    if not citations:
        return False

    # Reject malformed or combined citations.
    if answer.count("[Source:") != len(citations):
        return False

    # Reject placeholders.
    for title, section_path in citations:
        if (
            "DOCUMENT_TITLE" in title
            or "SECTION_PATH" in section_path
            or not title.strip()
            or not section_path.strip()
        ):
            return False

    # Ensure factual text exists outside citations.
    factual_text = citation_pattern.sub("", answer).strip()

    if not re.search(r"[A-Za-z0-9]", factual_text):
        return False

    # Build valid document-section combinations.
    valid_sources = {
        (
            document["metadata"]["title"].strip(),
            document["metadata"]["section_path"].strip(),
        )
        for document in documents
    }

    # Verify every citation.
    for title, section_path in citations:

        citation = (
            title.strip(),
            section_path.strip(),
        )

        if citation not in valid_sources:
            return False

    return True
