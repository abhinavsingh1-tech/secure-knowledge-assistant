# Secure Knowledge Assistant

A team-aware AI knowledge assistant that answers questions using internal company documents. It combines section-aware document ingestion, semantic vector retrieval, metadata-based access control, reranking, LangGraph orchestration, and an MCP server.

## Features

- **Document ingestion:** Parses Markdown documents and splits them into sections while preserving document metadata.
- **Metadata preservation:** Retains document title, ID, team, date, version, and section hierarchy.
- **Semantic retrieval:** Generates embeddings using Ollama and retrieves relevant sections from ChromaDB using cosine similarity.
- **Relevance filtering:** Filters retrieved sections using configurable relevance and cosine-distance thresholds.
- **Reranking:** Uses a CrossEncoder model to rerank retrieved sections based on query relevance.
- **Team-based access control:** Restricts retrieval according to the authenticated user's team.
- **LangGraph agent:** Retrieves, evaluates, and generates answers, with one query-rewrite attempt when needed.
- **Source citations:** Returns document names and section references with answers.
- **MCP server:** Exposes exactly three knowledge retrieval tools.
- **FastAPI:** Provides an authenticated REST API.
- **Audit logging:** Records API and MCP tool activity.
- **Docker Compose:** Runs the application in a container.

## Architecture

```mermaid
flowchart TD
    A[Markdown Documents] --> B[Document Loader]
    B --> C[Section Splitting and Metadata]
    C --> D[Embedding Generation - Ollama]
    D --> E[ChromaDB Vector Store]

    U[User] --> API[FastAPI]
    API --> AUTH[API Key Authentication]
    AUTH --> LG[LangGraph Agent]

    LG --> R[Knowledge Retrieval]
    R --> ACL[Team Access Filter]
    ACL --> E
    E --> F[Cosine Distance Filtering]
    F --> RR[CrossEncoder Reranking]
    RR --> G{Relevant Results?}

    G -->|Yes| GEN[Answer Generation]
    G -->|No| RW[Query Rewrite - Once]
    RW --> R

    GEN --> CV[Citation Validation]
    CV --> API
    API --> U

    MCP[MCP Client] --> MS[MCP Server]
    MS --> MA[MCP API Key Authentication]
    MA --> ACL
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| API | FastAPI |
| Agent orchestration | LangGraph |
| Language model | Qwen 2.5 3B |
| Embedding model | Nomic Embed Text |
| Reranking model | CrossEncoder (MS MARCO MiniLM) |
| Vector database | ChromaDB |
| Model runtime | Ollama |
| MCP server | FastMCP |
| Containerization | Docker and Docker Compose |
| Testing | Pytest |

## Project Structure

```text
secure-knowledge-assistant/
├── app/
│   ├── agent/
│   ├── api/
│   ├── audit/
│   ├── database/
│   ├── ingestion/
│   ├── mcp_server/
│   ├── retrieval/
│   └── security/
├── data/
│   └── documents/
├── evaluation/
│   └── results/
├── tests/
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .env.example
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.12
- Docker Desktop with Docker Compose
- Ollama
- Git

Pull the required Ollama models:

```powershell
ollama pull qwen2.5:3b
ollama pull nomic-embed-text
```

The CrossEncoder reranking model is downloaded automatically when required.

## Configuration

Create a `.env` file in the project root using `.env.example` as a template.

Configure the API keys:

```env
HR_API_KEY=your-hr-api-key
FINANCE_API_KEY=your-finance-api-key
GENERAL_API_KEY=your-general-api-key
```

Use unique, secure values for your actual deployment. Do not commit `.env` or actual API keys to the repository.

## Run with Docker Compose

Ensure Docker Desktop and Ollama are running, then build and start the application:

```powershell
docker compose up --build -d
```

The API will be available at:

```text
http://localhost:8000
```

Health check:

```text
http://localhost:8000/health
```

Stop the application:

```powershell
docker compose down
```

**Ollama connectivity:** Docker Compose connects to Ollama running on the host through `host.docker.internal:11434`. Ensure Ollama is running and the required models are available.

## REST API

### Health Check

```http
GET /health
```

Example response:

```json
{
  "status": "healthy"
}
```

### Ask a Question

```http
POST /ask
```

Required header:

```http
X-API-Key: your-api-key
```

Request:

```json
{
  "question": "How many days of annual leave do employees receive?"
}
```

Example response:

```json
{
  "team": "hr",
  "question": "How many days of annual leave do employees receive?",
  "answer": "Full-time employees receive 24 days of paid annual leave per calendar year. [Source: Leave Policy, Section: Leave Policy > Annual Leave]"
}
```

The answer includes its supporting document and section citation.

## Team-Based Access Control

The authenticated API key determines the user's team. Team identity is not taken from the question or user-provided request body.

| API key | Permitted document teams |
|---|---|
| HR | `hr`, `all` |
| Finance | `finance`, `all` |
| General | `all` |

Unauthorized or inaccessible information returns:

```text
I don't know
```

## MCP Server

The MCP server exposes exactly three tools:

| Tool | Purpose |
|---|---|
| `search_knowledge` | Search accessible knowledge sections |
| `get_document_section` | Retrieve a specific document section |
| `list_sources` | List accessible document sources |

Team access is enforced server-side using the authenticated MCP API key.

The MCP server uses standard input/output (stdio) transport.

## Evaluation and Testing

Run the test suite:

```powershell
python -m pytest -v
```

Run the evaluation:

```powershell
python -m evaluation.run_evaluation
```

The evaluation suite contains **45 questions** covering answer accuracy, source retrieval, and team-based access restrictions.

Latest recorded evaluation:

| Metric | Result |
|---|---:|
| Total questions | 45 |
| Passed | 43 |
| Failed | 2 |
| Accuracy | **95.56%** |

Detailed results are saved to:

```text
evaluation/results/evaluation_results.json
```

## Security

- API keys are supplied through environment variables.
- `.env` is excluded from Git.
- Team-based filtering is applied during retrieval.
- MCP tools enforce team access server-side.
- Audit logs record tool activity and request outcomes.
- Inaccessible information returns `I don't know`.

## License

Add your chosen project license before distributing the repository.
