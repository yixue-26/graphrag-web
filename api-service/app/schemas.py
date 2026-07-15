"""Pydantic request/response schemas (kept aligned with the frontend TS types)."""

from enum import Enum

from pydantic import BaseModel, Field


class SearchMethod(str, Enum):
    """The four graphrag retrieval methods."""

    basic = "basic"
    local = "local"
    # name avoids shadowing the builtin; value is what the client sends
    global_ = "global"
    drift = "drift"


class DatasetSummary(BaseModel):
    key: str
    name: str
    description: str
    community_level: int


class DatasetDetail(DatasetSummary):
    path: str


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    dataset: str
    methods: list[SearchMethod] = Field(min_length=1)
    community_level: int | None = None  # None -> dataset default from listing.json
    # Prior conversation turns for multi-turn (local/basic only).
    history: list[dict] = Field(default_factory=list)


class SearchResultOut(BaseModel):
    method: str
    response: str
    context: dict[str, list[dict]] = {}
    error: str | None = None


class QuestionsRequest(BaseModel):
    dataset: str
    n: int = 5


class QuestionsOut(BaseModel):
    questions: list[str]
