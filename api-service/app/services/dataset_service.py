"""Dataset discovery, indexing and caching.

Replaces the Streamlit app's ``@st.cache_data`` caching with a process-local
cache guarded by per-key asyncio locks. The dataset listing + parquet reading
is re-implemented here (trivial) rather than importing the Streamlit app's
``knowledge_loader`` package, which pulls in optional Azure dependencies at
import time.
"""

import asyncio
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from graphrag.config.models.graph_rag_config import GraphRagConfig

from app.utils.config_loader import build_config

# Parquet tables required by the search methods, relative to the dataset root.
TABLES = {
    "entities": "output/entities",
    "relationships": "output/relationships",
    "community_reports": "output/community_reports",
    "communities": "output/communities",
    "text_units": "output/text_units",
    "covariates": "output/covariates",
}


@dataclass
class DatasetConfig:
    """One entry from listing.json."""

    key: str
    path: str
    name: str
    description: str
    community_level: int


@dataclass
class KnowledgeModel:
    """The six indexed parquet tables for a dataset."""

    entities: pd.DataFrame
    relationships: pd.DataFrame
    community_reports: pd.DataFrame
    communities: pd.DataFrame
    text_units: pd.DataFrame
    covariates: pd.DataFrame


class DatasetService:
    """Lists datasets and caches their config + knowledge model."""

    def __init__(self, data_root: str) -> None:
        self._root = Path(data_root)
        self._listing: list[DatasetConfig] | None = None
        self._km: dict[str, KnowledgeModel] = {}
        self._cfg: dict[str, GraphRagConfig] = {}
        self._locks: dict[str, asyncio.Lock] = {}

    def _lock(self, scope: str) -> asyncio.Lock:
        return self._locks.setdefault(scope, asyncio.Lock())

    # -- listing -----------------------------------------------------------

    def list_datasets(self) -> list[DatasetConfig]:
        """Load listing.json once and cache it."""
        if self._listing is None:
            listing_file = self._root / "listing.json"
            raw: list[dict[str, Any]] = json.loads(listing_file.read_text(encoding="utf-8"))
            self._listing = [DatasetConfig(**d) for d in raw]
        return self._listing

    def get_meta(self, key: str) -> DatasetConfig:
        """Return the DatasetConfig for a dataset key."""
        for d in self.list_datasets():
            if d.key == key:
                return d
        raise KeyError(f"Dataset not found: {key}")

    def default_community_level(self, key: str) -> int:
        """Return the community level declared in listing.json."""
        return self.get_meta(key).community_level

    def _dataset_root(self, key: str) -> Path:
        return (self._root / self.get_meta(key).path).resolve()

    # -- config / model (cached) ------------------------------------------

    async def get_config(self, key: str) -> GraphRagConfig:
        """Return the (cached) GraphRagConfig for a dataset."""
        if key in self._cfg:
            return self._cfg[key]
        async with self._lock(f"cfg:{key}"):
            if key not in self._cfg:
                self._cfg[key] = await asyncio.to_thread(build_config, self._dataset_root(key))
        return self._cfg[key]

    async def get_knowledge_model(self, key: str) -> KnowledgeModel:
        """Return the (cached) KnowledgeModel for a dataset."""
        if key in self._km:
            return self._km[key]
        async with self._lock(f"km:{key}"):
            if key not in self._km:
                self._km[key] = await asyncio.to_thread(self._load_km, key)
        return self._km[key]

    def _load_km(self, key: str) -> KnowledgeModel:
        root = self._dataset_root(key)

        def read(name: str) -> pd.DataFrame:
            path = root / f"{TABLES[name]}.parquet"
            if not path.exists():
                return pd.DataFrame()
            return pd.read_parquet(path)

        return KnowledgeModel(
            entities=read("entities"),
            relationships=read("relationships"),
            community_reports=read("community_reports"),
            communities=read("communities"),
            text_units=read("text_units"),
            covariates=read("covariates"),
        )
