"""FastAPI application entrypoint for the GraphRAG API service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import datasets, questions, search
from app.services.dataset_service import DatasetService
from app.services.search_service import SearchService

logging.basicConfig(level=logging.INFO)
logging.getLogger("azure").setLevel(logging.WARNING)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create process-singleton services once on startup."""
    settings = get_settings()
    datasets_service = DatasetService(settings.data_root)
    app.state.datasets = datasets_service
    app.state.search = SearchService(datasets_service)
    logging.getLogger(__name__).info("GraphRAG API ready (data_root=%s)", settings.data_root)
    yield


app = FastAPI(title="GraphRAG API", version="1.0.0", lifespan=lifespan)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(datasets.router)
app.include_router(search.router)
app.include_router(questions.router)


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}
