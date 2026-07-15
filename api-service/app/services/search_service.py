"""Search service: wraps graphrag's query API with multi-turn conversation support.

local / basic use low-level engines (engines.py) so a ``ConversationHistory`` can
be threaded into ``engine.search()`` / ``engine.stream_search()`` — enabling true
multi-turn RAG. global / drift stay on the high-level ``graphrag.api`` (single-turn):
global is map-reduce over communities and drift's history support is not wired here.
"""

import asyncio
import logging
import re
from collections.abc import AsyncIterator
from typing import Any

import graphrag.api as api
import litellm
from graphrag.callbacks.noop_query_callbacks import NoopQueryCallbacks
from graphrag.query.context_builder.conversation_history import ConversationHistory

from app.services.context_serializer import serialize_context
from app.services.dataset_service import DatasetService, KnowledgeModel
from app.services.engines import build_basic_engine, build_local_engine

logger = logging.getLogger(__name__)

_REWRITE_SYSTEM = (
    "Rewrite the latest user question as a fully self-contained question, using the "
    "conversation history to resolve pronouns and references. Output ONLY the rewritten "
    "question — no quotation marks, no preamble, no explanation. If it is already "
    "self-contained, output it unchanged."
)


def _build_history(history: list[dict] | None) -> ConversationHistory | None:
    """Build a ConversationHistory from client-supplied prior turns (or None)."""
    if not history:
        return None
    return ConversationHistory.from_list(
        [{"role": t.get("role", "user"), "content": t.get("content", "")} for t in history]
    )


def _context_callback() -> tuple[NoopQueryCallbacks, dict]:
    """Return a NoopQueryCallbacks whose on_context fills a shared dict."""
    holder: dict[str, Any] = {}

    def _on_context(context: Any) -> None:
        holder.clear()
        if isinstance(context, dict):
            holder.update(context)

    cb = NoopQueryCallbacks()
    cb.on_context = _on_context
    return cb, holder


def _parse_numbered_list(text: str) -> list[str]:
    """Extract items from a numbered/bulleted LLM response."""
    items: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(?:\*?\s*)(?:\d+[.)]|[•\-*])\s+(.*)$", line)
        content = m.group(1).strip() if m else line
        content = re.sub(r"\[[^\]]*\]", "", content).strip()
        if content:
            items.append(content)
    return items


class SearchService:
    """Runs graphrag queries for a given dataset, optionally multi-turn."""

    def __init__(self, datasets: DatasetService) -> None:
        self._ds = datasets

    def resolve_level(self, key: str, override: int | None) -> int:
        return override if override is not None else self._ds.default_community_level(key)

    async def _rewrite_query(
        self, cfg: Any, query: str, history: list[dict] | None
    ) -> str:
        """Rewrite a follow-up into a standalone query using conversation history.

        GraphRAG retrieves entities by embedding the *current* query, so a pronoun-
        heavy follow-up ("what is his role?") retrieves poorly. We first rewrite it
        into a self-contained query ("What is Alex Mercer's role?") via the chat LLM,
        then run retrieval on that. Falls back to the original query on any error.
        """
        if not history:
            return query
        try:
            mc = cfg.get_completion_model_config(cfg.local_search.completion_model_id)
            messages = [{"role": "system", "content": _REWRITE_SYSTEM}]
            messages.extend(
                {"role": t.get("role", "user"), "content": t.get("content", "")} for t in history
            )
            messages.append({"role": "user", "content": query})
            resp = await litellm.acompletion(
                model=f"{mc.model_provider}/{mc.model}",
                api_base=mc.api_base,
                api_key=mc.api_key or "ollama",
                messages=messages,
                temperature=0,
            )
            rewritten = resp.choices[0].message.content.strip().strip('"').strip()
            logger.info("Rewrote query: %r -> %r", query, rewritten)
            return rewritten or query
        except Exception as exc:  # noqa: BLE001 - rewrite is best-effort
            logger.warning("Query rewrite failed, using original: %s", exc)
            return query

    # -- local / basic (engine-based, multi-turn) -------------------------

    async def local(self, key: str, query: str, level: int, history: list[dict] | None) -> dict:
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        eff_query = await self._rewrite_query(cfg, query, history)
        cb, holder = _context_callback()
        engine = build_local_engine(km, cfg, level, callbacks=[cb])
        result = await engine.search(
            query=eff_query, conversation_history=_build_history(history)
        )
        ctx = holder or (result.context_data if isinstance(result.context_data, dict) else {})
        return {"method": "local", "response": str(result.response), "context": serialize_context(ctx)}

    async def basic(self, key: str, query: str, history: list[dict] | None) -> dict:
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        eff_query = await self._rewrite_query(cfg, query, history)
        cb, holder = _context_callback()
        engine = build_basic_engine(km, cfg, callbacks=[cb])
        result = await engine.search(
            query=eff_query, conversation_history=_build_history(history)
        )
        ctx = holder or (result.context_data if isinstance(result.context_data, dict) else {})
        return {"method": "basic", "response": str(result.response), "context": serialize_context(ctx)}

    # -- global / drift (high-level API, single-turn) ---------------------

    async def global_(self, key: str, query: str, level: int) -> dict:
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        response, ctx = await api.global_search(
            config=cfg,
            entities=km.entities,
            communities=km.communities,
            community_reports=km.community_reports,
            dynamic_community_selection=False,
            response_type="Multiple Paragraphs",
            community_level=level,
            query=query,
        )
        return {"method": "global", "response": str(response), "context": serialize_context(ctx)}

    async def drift(self, key: str, query: str, level: int) -> dict:
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        response, ctx = await api.drift_search(
            config=cfg,
            entities=km.entities,
            communities=km.communities,
            community_reports=km.community_reports,
            text_units=km.text_units,
            relationships=km.relationships,
            community_level=level,
            response_type="Multiple Paragraphs",
            query=query,
        )
        return {"method": "drift", "response": str(response), "context": serialize_context(ctx)}

    async def question_gen(self, key: str, n: int = 5) -> list[str]:
        """Generate suggested questions via global search (dynamic communities)."""
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        level = self._ds.default_community_level(key)
        query = (
            f"Generate numbered list only with the top {n} most important questions "
            "of this dataset (numbered list only without titles or anything extra)"
        )
        response, _ = await api.global_search(
            config=cfg,
            entities=km.entities,
            communities=km.communities,
            community_reports=km.community_reports,
            dynamic_community_selection=True,
            response_type="Single paragraph",
            community_level=level,
            query=query,
        )
        return _parse_numbered_list(str(response))

    # -- concurrent dispatch ----------------------------------------------

    async def run_many(
        self, key: str, query: str, methods: list[str], level: int, history: list[dict] | None
    ) -> list[dict]:
        """Run the requested methods concurrently; failures are isolated."""

        async def _run(m: str) -> dict:
            if m == "basic":
                return await self.basic(key, query, history)
            if m == "local":
                return await self.local(key, query, level, history)
            if m == "global":
                return await self.global_(key, query, level)
            if m == "drift":
                return await self.drift(key, query, level)
            raise ValueError(f"Unknown search method: {m}")

        outcomes = await asyncio.gather(*[_run(m) for m in methods], return_exceptions=True)
        results: list[dict] = []
        for method, outcome in zip(methods, outcomes):
            if isinstance(outcome, BaseException):
                logger.exception("Search method %s failed", method, exc_info=outcome)
                results.append({"method": method, "response": "", "context": {}, "error": str(outcome)})
            else:
                results.append(outcome)
        return results

    # -- streaming (SSE) ---------------------------------------------------

    async def stream_method(
        self, key: str, method: str, query: str, level: int, history: list[dict] | None
    ) -> AsyncIterator[dict]:
        """Yield SSE events for one method: delta tokens, then context, per method."""
        km = await self._ds.get_knowledge_model(key)
        cfg = await self._ds.get_config(key)
        conv = _build_history(history)

        if method in ("local", "basic"):
            eff_query = await self._rewrite_query(cfg, query, history)
            cb, holder = _context_callback()
            engine = (
                build_local_engine(km, cfg, level, callbacks=[cb])
                if method == "local"
                else build_basic_engine(km, cfg, callbacks=[cb])
            )
            async for chunk in engine.stream_search(query=eff_query, conversation_history=conv):
                yield {"method": method, "event": "delta", "delta": chunk}
            yield {"method": method, "event": "context", "context": serialize_context(holder)}
            return

        # global / drift: high-level streaming, single-turn
        cb, holder = _context_callback()
        if method == "global":
            stream = api.global_search_streaming(
                config=cfg,
                entities=km.entities,
                communities=km.communities,
                community_reports=km.community_reports,
                community_level=level,
                dynamic_community_selection=False,
                response_type="Multiple Paragraphs",
                query=query,
                callbacks=[cb],
            )
        elif method == "drift":
            stream = api.drift_search_streaming(
                config=cfg,
                entities=km.entities,
                communities=km.communities,
                community_reports=km.community_reports,
                text_units=km.text_units,
                relationships=km.relationships,
                community_level=level,
                response_type="Multiple Paragraphs",
                query=query,
                callbacks=[cb],
            )
        else:
            raise ValueError(f"Unknown search method: {method}")

        async for chunk in stream:
            yield {"method": method, "event": "delta", "delta": chunk}
        yield {"method": method, "event": "context", "context": serialize_context(holder)}
