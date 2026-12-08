# Enterprise AI Customer Intelligence & Operations Platform

An enterprise-grade AI platform that combines **Retrieval-Augmented Generation (RAG), intelligent AI agents, document intelligence, machine learning, NLP, and business analytics** to support customer intelligence and business operations.

The platform enables users to upload enterprise documents, search relevant information, interact with an AI assistant, execute knowledge-based agent workflows, and monitor platform activity through an analytics dashboard.

---

## Project Overview

The Enterprise AI Customer Intelligence & Operations Platform is designed to transform business documents and customer information into actionable insights through AI-powered workflows.

It integrates a FastAPI backend, PostgreSQL database, hybrid document retrieval, LLM-based answer generation, intelligent agent workflows, and a web-based dashboard.

## Key Features

### 1. Document Intelligence
- Upload PDF, DOCX, TXT, and CSV documents.
- Extract and process document content.
- Split documents into manageable text chunks.
- Generate semantic embeddings.
- Prevent duplicate document uploads using SHA-256 hashing.
- Store document metadata in PostgreSQL.

### 2. Hybrid Knowledge Search
- Semantic search using FAISS vector storage.
- Keyword-based retrieval using BM25.
- Hybrid retrieval using Reciprocal Rank Fusion (RRF).
- Cross-encoder-based result reranking.
- Retrieve relevant information from enterprise documents.

### 3. AI Assistant
- Ask natural-language questions about uploaded documents.
- Generate context-grounded AI responses.
- Retrieve relevant document passages.
- Provide source references and page citations.
- Maintain conversation history.

### 4. AI Agent
- Execute knowledge-based tasks.
- Plan tasks using an agent planner.
- Search enterprise knowledge sources.
- Generate structured responses.
- Maintain agent execution history.
- Apply input, output, PII, and budget guardrails.

### 5. Business Analytics
- Monitor document statistics.
- View document distribution by file type.
- Track knowledge search activity.
- Monitor AI assistant conversations.
- View AI agent execution status.
- Access analytics through the dashboard.

### 6. Machine Learning
Includes modules for:
- Customer churn prediction.
- Revenue prediction.
- Customer segmentation.
- Model inference.
- Model evaluation and preprocessing.

### 7. Natural Language Processing
Includes:
- Entity extraction.
- Sentiment analysis.
- Ticket classification.
- Neural network-based NLP.
- Transformer-based NLP processing.

---

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| AI / LLM | OpenRouter-compatible LLM integration |
| RAG | FAISS, BM25, Hybrid Search |
| Embeddings | Sentence Transformers |
| Reranking | Cross-Encoder |
| Machine Learning | Scikit-learn, NumPy, Pandas |
| NLP | Transformers, PyTorch |
| Frontend | HTML, CSS, JavaScript |
| API Documentation | Swagger / OpenAPI |
| Testing | Pytest, pytest-cov |

---

## System Architecture

```text
                 USER
                  |
                  v
          WEB DASHBOARD
          HTML / CSS / JS
                  |
                  v
          FASTAPI BACKEND
                  |
       +----------+----------+
       |          |          |
       v          v          v
  DOCUMENT     AI CHAT     AI AGENT
  INTELLIGENCE ASSISTANT   WORKFLOW
       |          |          |
       +----------+----------+
                  |
                  v
           RAG PIPELINE
                  |
       +----------+----------+
       |          |          |
       v          v          v
     FAISS      BM25     CROSS-ENCODER
       |          |          |
       +----------+----------+
                  |
                  v
           LLM GENERATION
                  |
                  v
          GROUNDED ANSWERS
                  |
                  v
          POSTGRESQL DATABASE
```

---

## Project Structure

```text
enterprise_ai_platform/
│
├── app/
│   ├── agent/
│   │   ├── core.py
│   │   ├── planner.py
│   │   ├── approval.py
│   │   ├── audit.py
│   │   ├── memory.py
│   │   └── tools/
│   │
│   ├── analytics/
│   │   ├── api.py
│   │   ├── events.py
│   │   ├── aggregations.py
│   │   └── visualization.py
│   │
│   ├── document_analyzer/
│   ├── guards/
│   ├── ingestion/
│   ├── ml/
│   ├── nlp/
│   │
│   ├── rag/
│   │   ├── api/
│   │   ├── bm25.py
│   │   ├── chunker.py
│   │   ├── embeddings.py
│   │   ├── hybrid_search.py
│   │   ├── pipeline.py
│   │   ├── reranker.py
│   │   ├── vector_store.py
│   │   └── generator.py
│   │
│   ├── services/
│   ├── config.py
│   ├── database.py
│   └── main.py
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── script.js
│
├── tests/
├── models/
├── backups/
├── requirements.txt
└── README.md
```

---

## Installation and Setup

### Prerequisites

- Python 3.11+
- PostgreSQL
- Git
- VS Code (recommended)

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd enterprise_ai_platform
```

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
```

### 3. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If required:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

### 4. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 5. Configure Environment

Configure the PostgreSQL connection and LLM provider credentials using the project's configuration settings.

Keep API keys and database credentials in environment variables. Do not commit secrets or `.env` files to GitHub.

### 6. Start the Backend

```powershell
python -m uvicorn app.main:app --reload
```

Backend URL:

http://127.0.0.1:8000

### 7. Open API Documentation

http://127.0.0.1:8000/docs

### 8. Start the Frontend

Open another PowerShell terminal:

```powershell
cd C:\Users\Yoho_Lap_44\Desktop\enterprise_ai_platform

python -m http.server 5500 --directory frontend
```

Frontend URL:

http://127.0.0.1:5500

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Backend and database health |
| POST | `/documents/upload` | Upload and index documents |
| GET | `/search/` | Search enterprise knowledge |
| POST | `/chat/` | AI assistant interaction |
| POST | `/agent/run` | Execute an AI agent task |
| GET | `/agent/status` | Agent readiness status |
| GET | `/agent/runs/{run_id}` | Retrieve agent execution |
| GET | `/analytics/overview` | Platform analytics |
| GET | `/predict/status` | Prediction service status |

Refer to Swagger documentation for request schemas and complete API details.

---

## Testing and Code Coverage

The project uses Pytest and pytest-cov for automated testing.

Run the complete test suite:

```powershell
python -m pytest tests -q
```

Run tests with coverage:

```powershell
python -m pytest tests -q --cov=app --cov-report=term-missing
```

### Verified Test Results

| Metric | Result |
|---|---:|
| Total tests passed | 860 |
| Statements covered | 2,146 |
| Missed statements | 0 |
| Code coverage | 100% |
| Test warnings | 1 non-failing NumPy warning |

**Verified result:** 860 tests passed with 100% statement coverage across the active application source files.

---

## Security and Reliability

- Input validation using Pydantic.
- Input and output guardrails.
- Personally Identifiable Information (PII) protection.
- Budget guard mechanisms.
- Duplicate document upload prevention.
- Database transaction handling.
- Persistent document and conversation storage.
- Controlled knowledge-based agent execution.

---

## Future Enhancements

- Role-based access control.
- Multi-user authentication.
- Advanced agent tool orchestration.
- Real-time analytics and monitoring.
- Cloud deployment.
- Automated document evaluation.
- Expanded enterprise integrations.

---

## Project Status

**Development and testing completed.**

- Backend implementation completed.
- Frontend dashboard implemented.
- RAG pipeline integrated.
- AI assistant and knowledge-based agent implemented.
- PostgreSQL integration completed.
- Automated test suite: 860 passed.
- Active application source code coverage: 100%.

---

## Author

**Enterprise AI Customer Intelligence & Operations Platform**

A Python-based enterprise AI application developed to demonstrate intelligent document processing, retrieval-augmented generation, AI agent workflows, machine learning, NLP, and business analytics.

---

*Built with Python, FastAPI, PostgreSQL, RAG, Machine Learning, NLP, and AI.*