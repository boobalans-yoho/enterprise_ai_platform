from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import engine, Base
from app.analytics.events import SearchEvent
from app.analytics import api as analytics_api
from app.rag.agent_runs import AgentRun
from app.rag.documents import Document
from app.rag.pipeline import RAGPipeline
from app.rag.api import (
    health,
    predictions,
    documents as documents_api,
    search,
    chat,
    agent,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if hasattr(engine, '_run_ddl_visitor'):
        Base.metadata.create_all(bind=engine)

    with engine.connect() as connection:
        connection.exec_driver_sql("SELECT 1")

    app.state.rag_pipeline = RAGPipeline()

    try:
        app.state.rag_pipeline.load()
        print("RAG index restored successfully")
    except FileNotFoundError:
        print("No saved RAG index. Ready for first upload.")

    yield

    engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="Enterprise AI Customer Intelligence and Operations Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(predictions.router)
app.include_router(documents_api.router)
app.include_router(search.router)
app.include_router(chat.router)
app.include_router(agent.router)
app.include_router(analytics_api.router)


@app.get("/")
async def root():
    return {
        "application": settings.APP_NAME,
        "status": "running",
        "docs": "/docs",
        "health": "/health",
    }
