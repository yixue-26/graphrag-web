"""Build graphrag low-level search engines.

The high-level ``graphrag.api.local_search`` / ``basic_search`` do NOT expose a
``conversation_history`` parameter, so they are inherently single-turn. To support
multi-turn conversation we build the engines directly (mirroring the construction
in ``graphrag.api.query.local_search_streaming`` / ``basic_search_streaming``) and
pass a ``ConversationHistory`` into ``engine.search()`` / ``engine.stream_search()``.

global / drift stay on the high-level API (single-turn): global is map-reduce over
communities and drift's history support is not wired here.
"""

from graphrag.callbacks.query_callbacks import QueryCallbacks
from graphrag.config.embeddings import entity_description_embedding, text_unit_text_embedding
from graphrag.config.models.graph_rag_config import GraphRagConfig
from graphrag.query.factory import get_basic_search_engine, get_local_search_engine
from graphrag.query.indexer_adapters import (
    read_indexer_covariates,
    read_indexer_entities,
    read_indexer_relationships,
    read_indexer_reports,
    read_indexer_text_units,
)
from graphrag.utils.api import get_embedding_store, load_search_prompt

from app.services.dataset_service import KnowledgeModel


def build_local_engine(
    km: KnowledgeModel,
    cfg: GraphRagConfig,
    level: int,
    response_type: str = "Multiple Paragraphs",
    callbacks: list[QueryCallbacks] | None = None,
):
    """Construct a LocalSearch engine over the dataset's knowledge model."""
    description_embedding_store = get_embedding_store(
        config=cfg.vector_store, embedding_name=entity_description_embedding
    )
    entities = read_indexer_entities(km.entities, km.communities, level)
    covariates = read_indexer_covariates(km.covariates) if not km.covariates.empty else []
    prompt = load_search_prompt(cfg.local_search.prompt)
    return get_local_search_engine(
        config=cfg,
        reports=read_indexer_reports(km.community_reports, km.communities, level),
        text_units=read_indexer_text_units(km.text_units),
        entities=entities,
        relationships=read_indexer_relationships(km.relationships),
        covariates={"claims": covariates},
        description_embedding_store=description_embedding_store,
        response_type=response_type,
        system_prompt=prompt,
        callbacks=callbacks,
    )


def build_basic_engine(
    km: KnowledgeModel,
    cfg: GraphRagConfig,
    response_type: str = "Multiple Paragraphs",
    callbacks: list[QueryCallbacks] | None = None,
):
    """Construct a BasicSearch engine over the dataset's knowledge model."""
    embedding_store = get_embedding_store(
        config=cfg.vector_store, embedding_name=text_unit_text_embedding
    )
    prompt = load_search_prompt(cfg.basic_search.prompt)
    return get_basic_search_engine(
        config=cfg,
        text_units=read_indexer_text_units(km.text_units),
        text_unit_embeddings=embedding_store,
        response_type=response_type,
        system_prompt=prompt,
        callbacks=callbacks,
    )
