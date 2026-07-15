"""Datasets router: list and inspect available datasets."""

from fastapi import APIRouter, Depends

from app.deps import get_dataset_service
from app.schemas import DatasetDetail, DatasetSummary
from app.services.dataset_service import DatasetService

router = APIRouter(prefix="/api", tags=["datasets"])


@router.get("/datasets", response_model=list[DatasetSummary])
async def list_datasets(ds: DatasetService = Depends(get_dataset_service)) -> list[DatasetSummary]:
    return [
        DatasetSummary(key=d.key, name=d.name, description=d.description, community_level=d.community_level)
        for d in ds.list_datasets()
    ]


@router.get("/datasets/{key}", response_model=DatasetDetail)
async def get_dataset(key: str, ds: DatasetService = Depends(get_dataset_service)) -> DatasetDetail:
    d = ds.get_meta(key)
    return DatasetDetail(
        key=d.key, name=d.name, description=d.description, community_level=d.community_level, path=d.path
    )
