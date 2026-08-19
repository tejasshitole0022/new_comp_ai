# ⚡ CompAI — AI Competitor Analysis & RAG Chat Platform

A production-quality competitive intelligence platform powered by AI.
Enter any company URL → automatic competitor discovery → web scraping → RAG-powered chat.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Tailwind CSS, React Router, Axios |
| Backend | FastAPI, Uvicorn, Python 3.11 |
| Competitor Discovery | SerpAPI + fallback mapping |
| Scraping | Requests + BeautifulSoup + Playwright |
| Text Processing | LangChain RecursiveCharacterTextSplitter |
| Embeddings | Sentence Transformers (all-MiniLM-L6-v2) |
| Vector DB | ChromaDB (persistent) |
| LLM | Groq (swappable → OpenAI / Claude / Bedrock / Gemini) |
| RAG | LangChain |
| Database | MongoDB (Motor async driver) |
| Auth | JWT (python-jose + passlib bcrypt) |
| Deployment | Docker + Docker Compose |

## Architecture

```
React Frontend
    ↓ Axios
FastAPI Backend
    ├── Auth (JWT)
    ├── Analysis Pipeline
    │     ├── SerpAPI → Competitor Discovery
    │     ├── Requests + BeautifulSoup + Playwright → Scraping
    │     ├── LangChain TextSplitter → Chunking
    │     ├── Sentence Transformers → Embeddings
    │     └── ChromaDB → Vector Storage
    ├── Report Generation (Groq LLM)
    └── RAG Chat (ChromaDB retriever + Groq)
         ↓
      MongoDB (users, reports, chat history, competitor metadata)
```

## Quick Start

### 1. Clone and configure

```bash
git clone <repo>
cd new_compai_analyzer
cp backend/.env.example backend/.env
# Edit backend/.env — add your GROQ_API_KEY and SERPAPI_KEY
```

### 2. Backend (without Docker)

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
playwright install chromium
uvicorn main:app --reload --port 8000
```

### 3. Frontend (without Docker)

```bash
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

### 4. With Docker Compose (recommended)

```bash
docker-compose up --build
# Frontend: http://localhost:3000
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Get JWT token |
| POST | `/api/analysis/run` | Run full analysis (sync) |
| GET  | `/api/analysis/report/{id}` | Get report status + markdown |
| GET  | `/api/reports/` | List user reports |
| DELETE | `/api/reports/{id}` | Delete report |
| POST | `/api/chat/` | Send chat message |
| GET  | `/api/chat/{reportId}/history` | Get chat history |

Full interactive docs at `http://localhost:8000/docs`

## Swapping the LLM

Edit `backend/app/services/llm_service.py` — the `get_llm()` factory supports:

- `groq` (default) — Groq API
- `openai` — OpenAI GPT
- `anthropic` — Claude
- `bedrock` — Amazon Nova / Claude via AWS Bedrock
- `gemini` — Google Gemini

No changes to business logic required.

## Environment Variables

| Variable | Description |
|---|---|
| `GROQ_API_KEY` | Groq API key (required) |
| `SERPAPI_KEY` | SerpAPI key (optional, has fallback) |
| `MONGODB_URI` | MongoDB connection string |
| `SECRET_KEY` | FastAPI secret key |
| `JWT_SECRET_KEY` | JWT signing key |
| `GROQ_MODEL` | LLM model name (default: llama3-8b-8192) |
| `EMBEDDING_MODEL` | Embedding model (default: all-MiniLM-L6-v2) |
| `CHROMA_PERSIST_DIR` | ChromaDB storage path |

## Project Structure

```
new_compai_analyzer/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── routes/          # auth, analysis, chat, reports
│   │   │   └── dependencies/    # JWT auth dependency
│   │   ├── services/            # All business logic
│   │   │   ├── competitor_service.py
│   │   │   ├── scraper_service.py
│   │   │   ├── preprocessing_service.py
│   │   │   ├── embedding_service.py
│   │   │   ├── vector_service.py
│   │   │   ├── llm_service.py
│   │   │   ├── rag_service.py
│   │   │   ├── report_service.py
│   │   │   └── chat_service.py
│   │   ├── models/schemas.py    # Pydantic models
│   │   ├── database/mongodb.py  # Motor async connection
│   │   ├── prompts/templates.py # LangChain prompt templates
│   │   ├── utils/logger.py      # Centralised logging
│   │   └── config/settings.py  # pydantic-settings
│   ├── main.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/client.js        # Axios instance + API calls
│   │   ├── context/AuthContext  # JWT auth state
│   │   ├── pages/               # Login, Register, Dashboard, Analyze, Report, Chat
│   │   └── components/          # Navbar
│   └── Dockerfile
└── docker-compose.yml
```
