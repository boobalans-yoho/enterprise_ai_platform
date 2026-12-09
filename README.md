# Enterprise AI Customer Intelligence & Operations Platform

An enterprise-oriented AI platform integrating **Retrieval-Augmented Generation (RAG), intelligent AI agents, document intelligence, machine learning, NLP, and business analytics**.

The platform enables users to upload enterprise documents, search business knowledge, interact with an AI assistant, execute AI agent workflows, and monitor platform activity through a web dashboard.

## Project Overview

This project combines a FastAPI backend, PostgreSQL database, hybrid document retrieval, LLM-powered response generation, machine learning modules, and a web-based dashboard.

## Key Features

### 1. Document Intelligence
- PDF, DOCX, TXT, and CSV document processing.
- Text extraction and document chunking.
- Semantic embedding generation.
- SHA-256-based duplicate upload prevention.
- Document metadata persistence using PostgreSQL.

### 2. Hybrid Knowledge Search
- FAISS-based semantic retrieval.
- BM25 keyword retrieval.
- Reciprocal Rank Fusion (RRF).
- Cross-encoder reranking.
- Context-aware enterprise document retrieval.

### 3. AI Assistant
- Natural-language question answering.
- Context-grounded responses.
- Source references and page citations.
- Conversation history management.

### 4. AI Agent
- Knowledge-based task execution.
- Agent planning and tool orchestration.
- Structured task responses.
- Execution history.
- Human-approved email draft creation with explicit Approve/Reject workflow. Emails are not automatically sent.
- Input, output, PII, and budget guardrails.

### 5. Business Analytics
- Document statistics and distribution.
- Knowledge search activity.
- AI assistant conversation monitoring.
- AI agent execution status.
- Dashboard-based analytics.

### 6. Machine Learning
- Customer churn prediction.
- Revenue prediction.
- Customer segmentation.
- Model inference and evaluation.
- Data preprocessing.

### 7. Natural Language Processing
- Named entity extraction.
- Sentiment analysis.
- Ticket classification.
- Neural network and transformer-based NLP modules.

## Technology Stack

| Layer | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Database | PostgreSQL, SQLAlchemy |
| AI / LLM | OpenRouter-compatible LLM integration |
| RAG | FAISS, BM25, Hybrid Search, RRF |
| Embeddings | Sentence Transformers |
| Reranking | Cross-Encoder |
| Machine Learning | Scikit-learn, NumPy, Pandas |
| NLP | Transformers, PyTorch |
| Frontend | HTML, CSS, JavaScript |
| API Documentation | Swagger / OpenAPI |
| Testing | Pytest, pytest-cov |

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
             +-------------+-------------+
             |             |             |
             v             v             v
        DOCUMENT        AI CHAT       AI AGENT
       INTELLIGENCE     ASSISTANT     WORKFLOW
             |             |             |
             +-------------+-------------+
                           |
                           v
                      RAG PIPELINE
                           |
              +------------+------------+
              |            |            |
              v            v            v
            FAISS         BM25     CROSS-ENCODER
              |            |            |
              +------------+------------+
                           |
                           v
                     LLM GENERATION
                           |
                           v
                    GROUNDED ANSWERS
                           |
                           v
                     POSTGRESQL
```

## Project Structure

```text
enterprise_ai_platform/
|
|-- app/
|   |-- agent/
|   |   |-- tools/
|   |   |-- agent.py
|   |   |-- core.py
|   |   |-- planner.py
|   |   |-- approval.py
|   |   |-- audit.py
|   |   |-- memory.py
|   |
|   |-- analytics/
|   |-- document_analyzer/
|   |-- guards/
|   |-- ingestion/
|   |-- ml/
|   |-- nlp/
|   |-- rag/
|   |   |-- api/
|   |   |-- bm25.py
|   |   |-- chunker.py
|   |   |-- embeddings.py
|   |   |-- hybrid_search.py
|   |   |-- pipeline.py
|   |   |-- reranker.py
|   |   |-- vector_store.py
|   |
|   |-- services/
|   |-- config.py
|   |-- database.py
|   |-- main.py
|
|-- frontend/
|   |-- index.html
|   |-- style.css
|   |-- script.js
|
|-- tests/
|-- data/
|-- models/
|-- notebooks/
|-- docs/
|   |-- presentation/
|
|-- demo/
|   |-- enterprise_ai_platform_demo.mp4
|
|-- requirements.txt
|-- README.md
|-- .env.example
|-- .gitignore
```

## Installation and Setup

### Prerequisites

- Python 3.11 or later.
- PostgreSQL.
- Git.
- VS Code (recommended).

### 1. Clone the Repository

```powershell
git clone https://github.com/boobalans-yoho/enterprise_ai_platform.git
cd enterprise_ai_platform
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

### 3. Activate the Environment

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

### 5. Configure Environment Variables

Create a local `.env` file using `.env.example` as a reference.

```powershell
Copy-Item .env.example .env
```

Update the local configuration with your PostgreSQL connection details and OpenRouter API key.

**Security:** Never commit `.env` or real API keys to GitHub.

### 6. Start the Backend

```powershell
python -m uvicorn app.main:app --reload
```

Backend: http://127.0.0.1:8000

### 7. Open API Documentation

Swagger UI: http://127.0.0.1:8000/docs

### 8. Start the Frontend

Open another PowerShell terminal:

```powershell
python -m http.server 5500 --directory frontend
```

Frontend: http://127.0.0.1:5500

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Backend and database health |
| POST | `/documents/upload` | Upload and index documents |
| GET | `/search/` | Enterprise knowledge search |
| POST | `/chat/` | AI assistant interaction |
| POST | `/agent/run` | Execute an AI agent task |
| GET | `/agent/status` | Agent readiness status |
| POST | `/agent/email-draft/request` | Create an email draft approval request |
| GET | `/agent/approvals/pending` | Retrieve pending approval requests |
| POST | `/agent/approvals/{action_id}/approve` | Approve an email draft request |
| POST | `/agent/approvals/{action_id}/reject` | Reject an email draft request |
| GET | `/agent/runs/{run_id}` | Retrieve agent execution |
| GET | `/analytics/overview` | Platform analytics |
| GET | `/predict/status` | Prediction service status |

Refer to Swagger UI for request schemas and complete API details.

## Testing and Code Coverage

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
| Tests passed | 860 |
| Application source coverage | 100% |
| Test warnings | 1 non-failing NumPy warning |

These are the project's previously recorded test results. Run the commands above to reproduce them in your environment.

## Security and Reliability

- Input validation.
- Input and output guardrails.
- PII protection.
- Budget guard mechanisms.
- Duplicate document upload prevention.
- Database transaction handling.
- Persistent document and conversation storage.
- Controlled AI agent execution.
- API credentials kept outside source control.

## Demo and Presentation

- **Project demonstration video:** [Watch / access the demo](demo/enterprise_ai_platform_demo.mp4)
- **Project presentation:** [Open the PowerPoint presentation](docs/presentation/Enterprise_AI_Customer_Intelligence_Platform_Presentation.pptx)

## Future Enhancements

- Role-based access control.
- Multi-user authentication.
- Advanced agent orchestration.
- Cloud deployment.
- Real-time analytics and monitoring.
- Expanded enterprise integrations.

## Project Status

**Development and testing completed.**

- Backend implementation completed.
- Frontend dashboard implemented.
- RAG pipeline integrated.
- AI assistant and agent workflows implemented.
- PostgreSQL integration completed.
- Automated test suite previously recorded: 860 passed.
- Previously recorded application source coverage: 100%.

The application is currently demonstrated through a locally running backend and frontend. Cloud deployment is a future enhancement.

## Author

**Enterprise AI Customer Intelligence & Operations Platform**

A Python-based enterprise AI project demonstrating document intelligence, retrieval-augmented generation, AI agent workflows, machine learning, NLP, and business analytics.

---

*Built with Python, FastAPI, PostgreSQL, RAG, Machine Learning, NLP, and AI.*


---

## 🎬 Project Demo & Presentation

Explore the Enterprise AI Customer Intelligence Platform through the demo and presentation below.

### ▶ Demo Video
[Watch the Complete Project Demo](https://github.com/boobalans-yoho/enterprise_ai_platform/blob/main/demo/enterprise_ai_platform_demo.mp4)

### 📊 PowerPoint Presentation
[View / Download Project Presentation](https://github.com/boobalans-yoho/enterprise_ai_platform/blob/main/docs/presentation/Enterprise_AI_Customer_Intelligence_Platform_Presentation.pptx)

---
