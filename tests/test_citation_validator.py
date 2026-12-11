
from app.agent.citation_validator import validate_citations


DOCUMENTS = [
    {
        "metadata": {
            "title": "Disciplinary Process",
            "section_path": "Disciplinary Process > Investigation",
        }
    },
    {
        "metadata": {
            "title": "Budget and Purchase Approval Guideline",
            "section_path": "Budget and Purchase Approval Guideline > Approval Limits",
        }
    },
    {
        "metadata": {
            "title": "Budget and Purchase Approval Guideline",
            "section_path": "Budget and Purchase Approval Guideline > Vendor Quotes",
        }
    },
]


def test_valid_single_citation():
    answer = (
        "Investigation must finish within 10 working days. "
        "[Source: Disciplinary Process, Section: Disciplinary Process > Investigation]"
    )
    assert validate_citations(answer, DOCUMENTS) is True


def test_valid_multiple_citations():
    answer = (
        "Department head approval and 3 written quotes are required. "
        "[Source: Budget and Purchase Approval Guideline, Section: Budget and Purchase Approval Guideline > Approval Limits] "
        "[Source: Budget and Purchase Approval Guideline, Section: Budget and Purchase Approval Guideline > Vendor Quotes]"
    )
    assert validate_citations(answer, DOCUMENTS) is True


def test_reject_placeholder_citation():
    answer = (
        "Investigation takes 10 working days. "
        "[Source: DOCUMENT_TITLE, Section: Disciplinary Process > Investigation]"
    )
    assert validate_citations(answer, DOCUMENTS) is False


def test_reject_citation_only():
    answer = (
        "[Source: Disciplinary Process, Section: Disciplinary Process > Investigation]"
    )
    assert validate_citations(answer, DOCUMENTS) is False


def test_reject_fabricated_section():
    answer = (
        "Investigation takes 10 working days. "
        "[Source: Disciplinary Process, Section: Disciplinary Process > Salary]"
    )
    assert validate_citations(answer, DOCUMENTS) is False


def test_reject_answer_without_citation():
    answer = "Investigation takes 10 working days."
    assert validate_citations(answer, DOCUMENTS) is False


def test_accept_unknown_answer():
    assert validate_citations("I don't know", DOCUMENTS) is True
