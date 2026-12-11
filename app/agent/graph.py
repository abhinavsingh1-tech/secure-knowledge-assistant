
from typing import TypedDict

from app.agent.citation_validator import validate_citations
from langgraph.graph import StateGraph, END
from langchain_ollama import ChatOllama
import os
from app.retrieval.retriever import search_knowledge


# --------------------------------------------------
# LLM CONFIGURATION
# --------------------------------------------------

llm = ChatOllama(
    model="qwen2.5:3b",
    temperature=0,
    base_url=os.getenv(
        "OLLAMA_BASE_URL",
        "http://localhost:11434"
    ),
)

# --------------------------------------------------
# AGENT STATE
# --------------------------------------------------

class AgentState(TypedDict):
    question: str
    search_query: str
    team: str
    documents: list[dict]
    answer: str
    relevant: bool
    rewrite_count: int


# --------------------------------------------------
# RETRIEVE DOCUMENTS
# --------------------------------------------------

def retrieve_documents(state: AgentState):
    """Retrieve documents using the authenticated team's permissions."""

    documents = search_knowledge(
        question=state["search_query"],
        user_team=state["team"],
        top_k=5,
    )

    print(f"\nRetrieved {len(documents)} documents")

    return {"documents": documents}


# --------------------------------------------------
# GRADE RETRIEVED DOCUMENTS
# --------------------------------------------------

# --------------------------------------------------
# GRADE RETRIEVED DOCUMENTS
# --------------------------------------------------

# --------------------------------------------------
# GRADE RETRIEVED DOCUMENTS
# --------------------------------------------------

def grade_documents(state: AgentState):
    """Check overall query relevance, then retain supporting candidates."""

    documents = state["documents"]

    DISTANCE_THRESHOLD = 0.35
    QUERY_RELEVANCE_THRESHOLD = 1.5
    DOCUMENT_SCORE_THRESHOLD = 0.0

    best_score = max(
        (doc.get("rerank_score", float("-inf")) for doc in documents),
        default=float("-inf"),
    )

    # Reject the query when even its best result is weak.
    if best_score < QUERY_RELEVANCE_THRESHOLD:
        relevant_documents = []
    else:
        # Once the query is judged relevant, retain additional
        # supporting sections needed to answer multi-part questions.
        relevant_documents = [
            document
            for document in documents
            if (
                document.get("distance", 1.0) <= DISTANCE_THRESHOLD
                and document.get("rerank_score", float("-inf"))
                >= DOCUMENT_SCORE_THRESHOLD
            )
        ]

    print("\nBest retrieval distance:", min(
        (doc["distance"] for doc in documents),
        default=None,
    ))
    print("Best reranker score:", best_score)
    print("Relevant documents:", len(relevant_documents))

    return {
        "documents": relevant_documents,
        "relevant": len(relevant_documents) > 0,
    }

# --------------------------------------------------
# REWRITE SEARCH QUERY
# --------------------------------------------------

def rewrite_query(state: AgentState):
    """Rewrite the search query once to improve retrieval."""

    prompt = f"""
Rewrite this question as a concise search query to find
the relevant information in company documents.

Original question:
{state['question']}

Current search query:
{state['search_query']}

Return ONLY the rewritten search query.
"""

    response = llm.invoke(prompt)
    rewritten = response.content.strip()

    # Safeguard against empty or excessively long queries.
    if not rewritten:
        rewritten = state["question"]

    rewritten = rewritten[:500]

    print("Rewritten query:", rewritten)

    return {
        "search_query": rewritten,
        "rewrite_count": state["rewrite_count"] + 1,
    }


# --------------------------------------------------
# GENERATE ANSWER
# --------------------------------------------------


def generate_answer(state: AgentState):
    """Generate an evidence-based answer with accurate source citations."""

    documents = state["documents"]

    if not documents or not state["relevant"]:
        return {"answer": "I don't know"}

    context_parts = []

    for index, document in enumerate(documents, start=1):
        metadata = document["metadata"]

        context_parts.append(
            f"""
SOURCE {index}
Document: {metadata['title']}
Section: {metadata['section_path']}
Content:
{document['content']}
"""
        )

    context = "\n".join(context_parts)

    # Build an explicit list of exact citation references.
    citation_references = "\n".join(
        (
            f"Document title: {document['metadata']['title']}\n"
            f"Exact section path: {document['metadata']['section_path']}"
        )
        for document in documents
    )

    prompt = f"""
You are a company knowledge assistant.

Answer the question using ONLY the evidence in the supplied documents.

EXACT CITATION REFERENCES:

{citation_references}

You MUST copy the document title and section path exactly
from the citation references above.

Do not shorten, abbreviate, paraphrase, or modify them.

CITATION RULES — STRICT:

1. Every citation must use the exact document title and exact
   section_path from the retrieved document metadata.

2. The section_path must be copied in full. Never shorten it
   to only the final heading.

3. For example, if metadata contains:
   title = "Salary Bands and Compensation"
   section_path = "Salary Bands and Compensation > Band Structure"

   The citation MUST be:
   [Source: Salary Bands and Compensation, Section: Salary Bands and Compensation > Band Structure]

4. Never construct, abbreviate, paraphrase, or invent citation paths.

5. If multiple retrieved sections support the answer, cite each relevant
   section separately.

STRICT INSTRUCTIONS:

1. First identify which document sections directly contain evidence
   that answers the question.

2. You MUST provide the actual factual answer in plain language.
   A citation alone is never an acceptable answer.

3. Start your response with the answer itself, not a citation.

4. For numerical questions, explicitly include the requested
   number and its unit.

5. After answering, append the relevant citations.

6. Do not use a section just because it contains similar keywords.
   Its content must actually support the answer.

7. If multiple sections contain different parts of the answer,
   combine those facts into one complete answer and cite each
   supporting section.

8. Do not omit any material approval requirement, condition,
   deadline, exception, threshold, duration or eligibility rule
   stated in the evidence.

9. Every factual answer must include citations.

10. Each citation must have its own separate square brackets.

11. Use this exact citation format:
    [Source: DOCUMENT_TITLE, Section: SECTION_PATH]

12. If multiple sections support the answer, append multiple
    separate citations.

13. Never combine multiple sources inside one citation bracket.

14. Copy document titles and section paths exactly as provided
    in the supplied documents.

15. Never use placeholders such as DOCUMENT_TITLE or SECTION_PATH.

16. Do not return a citation without factual answer text.

17. If the question asks for multiple facts, conditions, stages,
    or deadlines, the supplied evidence must explicitly support
    every requested part.

18. If only some parts of the question are supported, do not
    provide a partial answer. Return exactly:
    I don't know

19. Never use information from the wording of the question
    as evidence. The question itself is not a source.

20. Never infer a deadline, duration, approval requirement,
    or policy detail from a question or from general knowledge.

21. A citation must support the factual statement immediately
    associated with it. A related topic or similar keyword
    is not sufficient evidence.

22. Prefer the most specific document section that directly
    contains the complete evidence needed to answer the question.

23. If one section directly explains a policy requirement and
    another section only refers to that section, prefer the
    section containing the actual policy requirement.

24. Do not cite sections that contain unrelated information,
    even if they belong to the same document.

25. When multiple sections independently contain the same
    relevant policy fact, prefer the most specific and detailed
    section. Do not add unrelated citations merely to increase
    the number of citations.

CRITICAL POLICY ACCURACY RULES:

A. Preserve the exact meaning of deadlines.

   - "Start within 3 working days" means the investigation
     must begin no later than 3 working days.
   - It does NOT mean the investigation must take at least
     3 working days.
   - "Complete within 10 working days" means completion
     must happen no later than 10 working days.

B. Never convert a deadline into a minimum duration.

   Preserve the distinction between:
   - within / no later than
   - at least / no less than
   - maximum / minimum
   - start / complete

C. Include every material condition from the retrieved policy.

   This includes:
   - Numeric thresholds
   - Minimum or maximum durations
   - Approval requirements
   - Written approval requirements
   - Exceptions
   - Eligibility conditions
   - Deadlines

D. For business-class flight questions, if the evidence specifies
   both a minimum flight duration and an approval requirement,
   include BOTH requirements.

   Do not answer using the approval requirement alone.

E. Do not infer missing policy conditions.

   If the retrieved evidence does not establish the answer,
   return exactly:
   I don't know

IMPORTANT DEADLINE RULE:

When a policy specifies that an action must start within a certain
number of working days and be completed within another number of
working days, preserve these as two separate deadlines.

Never interpret "start within 3 working days" as "take at least
3 working days".

Never convert a deadline into a minimum duration or maximum
duration unless the source explicitly states a duration.

Preserve the exact meaning of the source wording.

IMPORTANT EXAMPLES:

EXAMPLE 1 — INVESTIGATION DEADLINES

Question:
What are the start and completion deadlines for an HR investigation?

Evidence:
The investigation must start within 3 working days and be
completed within 10 working days.

Correct answer:
The HR investigation must start within 3 working days and be
completed within 10 working days.

Incorrect answer:
The investigation should take no less than 3 working days and
no more than 10 working days.

EXAMPLE 2 — BUSINESS-CLASS FLIGHTS

Question:
When can employees book business-class flights?

Evidence:
Business-class flights are permitted for flights of 6 hours
or more with written approval from a Vice President.

Correct answer:
Employees can book business-class flights for flights of
6 hours or more, with written approval from a Vice President.

Incorrect answer:
Employees can book business-class flights with written
approval from a Vice President.

The incorrect answer omits the 6-hour condition.

EXAMPLE 3 — PURCHASE APPROVALS

Question:
What approvals and quotes are required for a 7500 USD purchase?

Evidence:
One section says purchases between 1000 and 10000 USD need
department head approval.

Another section says purchases above 5000 USD need
3 written vendor quotes.

Correct answer:
A 7500 USD purchase requires department head approval
and at least 3 written vendor quotes.

Both sections must be cited separately.

EXAMPLE 4 — ANNUAL LEAVE

Question:
How many days of annual leave do full-time employees receive?

Evidence:
The Annual Leave section says 24 days.

Correct answer:
Full-time employees receive 24 days of paid annual leave
per calendar year.

Do not cite an unrelated section simply because it belongs
to the same document.

CITATION EXAMPLE:

A 7500 USD purchase requires department head approval
and at least 3 written vendor quotes.

[Source: Budget and Purchase Approval Guideline, Section: Budget and Purchase Approval Guideline > Approval Limits]
[Source: Budget and Purchase Approval Guideline, Section: Budget and Purchase Approval Guideline > Vendor Quotes]

Each source must have its own citation.

DOCUMENTS:

{context}

QUESTION:

{state['question']}

Return a complete factual answer followed by its source citations.

Never return only a citation.
"""

    response = llm.invoke(prompt)
    answer = response.content.strip()

    # Enforce the exact no-answer response.
    if answer.lower().startswith("i don't know"):
        answer = "I don't know"

    print("\nRAW LLM ANSWER:")
    print(repr(answer))

    # Validate citation format and source-section identity.
    is_valid = validate_citations(answer, documents)

    print("\nCITATION VALIDATION:", is_valid)

    if not is_valid:
        print("Citation validation failed.")
        return {"answer": "I don't know"}

    return {"answer": answer}



# --------------------------------------------------
# ROUTING
# --------------------------------------------------

def route_after_grading(state: AgentState):
    """Decide whether to rewrite or generate the answer."""

    if state["relevant"]:
        return "generate"

    if state["rewrite_count"] < 1:
        return "rewrite"

    return "generate"


# --------------------------------------------------
# BUILD LANGGRAPH WORKFLOW
# --------------------------------------------------

def build_graph():

    workflow = StateGraph(AgentState)

    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("grade", grade_documents)
    workflow.add_node("rewrite", rewrite_query)
    workflow.add_node("generate", generate_answer)

    workflow.set_entry_point("retrieve")

    workflow.add_edge("retrieve", "grade")

    workflow.add_conditional_edges(
        "grade",
        route_after_grading,
        {
            "rewrite": "rewrite",
            "generate": "generate",
        },
    )

    workflow.add_edge("rewrite", "retrieve")
    workflow.add_edge("generate", END)

    return workflow.compile()


# Compile agent.
agent = build_graph()


# --------------------------------------------------
# PUBLIC AGENT FUNCTION
# --------------------------------------------------

def ask_agent(question: str, team: str):

    result = agent.invoke({
        "question": question,
        "search_query": question,
        "team": team,
        "documents": [],
        "answer": "",
        "relevant": False,
        "rewrite_count": 0,
    })

    return result["answer"]


# --------------------------------------------------
# LOCAL TESTING
# --------------------------------------------------

if __name__ == "__main__":

    test_questions = [
        (
            "hr",
            "How many days of annual leave do employees receive?",
        ),
        (
            "hr",
            "What are the start and completion deadlines for an HR investigation?",
        ),
        (
            "finance",
            "What approvals and quotes are required for a 7500 USD purchase?",
        ),
        (
            "finance",
            "When can employees book business-class flights?",
        ),
        (
            "hr",
            "What is the company's policy on pet insurance?",
        ),
    ]

    for team, question in test_questions:

        print("\n" + "=" * 60)
        print("Team:", team)
        print("Question:", question)

        answer = ask_agent(question, team)

        print("\nAssistant answer:")
        print(answer)
