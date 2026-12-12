# TechPath.AI: An Agentic RAG-Based IT Career Guidance System

TechPath.AI is a full-stack web application combining a **15-question Holland RIASEC assessment**, an **Agentic RAG conversational assistant** (powered by LangGraph, ChromaDB, `all-MiniLM-L6-v2`, and Gemini/Groq/Anthropic), **personalised career roadmaps**, and an **Admin portal** for managing career data, knowledge-base documents, users, and analytics.

## Project Structure

```
techpath/
├── backend/                  # FastAPI + LangGraph + ChromaDB + Motor (MongoDB)
│   ├── app/
│   │   ├── agent/            # LangGraph state graph and prompts
│   │   ├── routers/          # auth, assessments, careers, chat, roadmap, admin
│   │   ├── services/         # ingestion, retrieval, RIASEC scoring, roadmaps, chat store
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── auth.py
│   │   ├── seed.py           # Initial RIASEC questions, careers, admin & KB docs
│   │   └── main.py
│   ├── kb_seed/              # Starter curated Markdown career guides
│   ├── tests/                # pytest unit and integration suite
│   ├── Dockerfile            # Ready for Hugging Face Spaces (port 7860)
│   └── requirements.txt
├── frontend/                 # React 18 + Vite + React Router + Axios
│   ├── src/
│   │   ├── components/
│   │   ├── context/
│   │   └── pages/
│   └── vercel.json
├── .github/workflows/        # GitHub Actions CI + Hugging Face Spaces sync
└── docker-compose.yml
```

## Local Setup

### 1. Backend
```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # Fill in MONGO_URI, JWT_SECRET, LLM_PROVIDER, LLM_API_KEY, LLM_MODEL
python -m app.seed     # Seeds RIASEC assessment, career paths, admin user & starter KB docs
uvicorn app.main:app --reload
```
API docs will be at `http://localhost:8000/docs`.

### 2. Frontend
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

## Online Deployment via GitHub

1. **Database (MongoDB Atlas Free M0):**
   Create a free cluster on MongoDB Atlas, allow network access (`0.0.0.0/0`), and copy the `mongodb+srv://...` connection string.
2. **Backend (Hugging Face Spaces - Docker, 16 GB RAM Free):**
   - Create a new Docker Space on Hugging Face.
   - Add Space Secrets: `MONGO_URI`, `MONGO_DB`, `JWT_SECRET`, `LLM_PROVIDER` (`gemini` or `groq` or `anthropic`), `LLM_API_KEY`, `LLM_MODEL`, `ALLOWED_ORIGINS` (your Vercel URL), `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
   - Either connect via GitHub Actions (`HF_TOKEN` secret + `HF_SPACE` variable like `username/techpath-api`) or push the `backend/` folder directly to the Space.
   - On startup, if the database is empty, `app.main` automatically seeds the assessment, career paths, and starter KB docs into MongoDB & ChromaDB!
3. **Frontend (Vercel):**
   - Import the GitHub repo in Vercel, set **Root Directory** to `frontend`.
   - Set environment variable `VITE_API_URL` to your Hugging Face Space URL (e.g., `https://username-techpath-api.hf.space`).
   - Deploy.
