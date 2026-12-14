from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import OperationFailure, PyMongoError
from .config import settings
from .db import ensure_indexes
from .routers import admin, assessment, auth_router, careers, chat, roadmap
from .seed import seed_all
from .services.ingest import get_embedder


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(settings.uploads_dir, exist_ok=True)
    os.makedirs(settings.chroma_path, exist_ok=True)
    try:
        await ensure_indexes()
        await seed_all()
        if settings.embed_provider.lower().strip() == "local":
            await run_in_threadpool(get_embedder)
    except Exception as exc:
        # Allow app startup even if DB is temporarily unreachable during unit tests
        print(f"[startup] Warning during DB init/seed: {exc}")
    yield


app = FastAPI(
    title="TechPath.AI API",
    description="Agentic RAG-Based IT Career Guidance System",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(PyMongoError)
async def pymongo_exception_handler(request: Request, exc: PyMongoError):
    print(f"[db] MongoDB error: {type(exc).__name__}: {exc}")
    if isinstance(exc, OperationFailure):
        detail = (
            "MongoDB authentication failed. Check the username/password in MONGO_URI "
            "(Atlas Database Access) and redeploy."
        )
    else:
        detail = (
            "Database (MongoDB) is not reachable. Check Atlas Network Access (0.0.0.0/0) "
            "or start local MongoDB / Docker and try again."
        )
    return JSONResponse(status_code=503, content={"detail": detail})

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router.router)
app.include_router(assessment.router)
app.include_router(careers.router)
app.include_router(chat.router)
app.include_router(roadmap.router)
app.include_router(admin.router)


@app.get("/")
async def root():
    return {
        "app": "TechPath.AI API",
        "status": "ok",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "llm_provider": settings.llm_provider,
        "llm_model": settings.llm_model,
    }
