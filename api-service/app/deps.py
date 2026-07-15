"""FastAPI dependency providers backed by app.state singletons."""

from fastapi import Request

from app.services.dataset_service import DatasetService
from app.services.search_service import SearchService


def get_dataset_service(request: Request) -> DatasetService:
    return request.app.state.datasets


def get_search_service(request: Request) -> SearchService:
    return request.app.state.search
