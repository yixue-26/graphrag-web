"""Search router: non-streaming JSON and streaming SSE."""

import json

from fastapi import APIRouter, Depends
from sse_starlette.sse import EventSourceResponse

from app.deps import get_search_service
from app.schemas import SearchRequest, SearchResultOut
from app.services.search_service import SearchService

router = APIRouter(prefix="/api", tags=["search"])


@router.post("/search", response_model=list[SearchResultOut])
async def search(req: SearchRequest, svc: SearchService = Depends(get_search_service)) -> list[dict]:
    level = svc.resolve_level(req.dataset, req.community_level)
    results = await svc.run_many(
        req.dataset, req.query, [m.value for m in req.methods], level, req.history
    )
    return results


@router.post("/search/stream")
async def search_stream(req: SearchRequest, svc: SearchService = Depends(get_search_service)):
    level = svc.resolve_level(req.dataset, req.community_level)
    methods = [m.value for m in req.methods]

    async def event_generator():
        for method in methods:
            try:
                async for event in svc.stream_method(
                    req.dataset, method, req.query, level, req.history
                ):
                    yield {"data": json.dumps(event, ensure_ascii=False)}
            except Exception as exc:  # noqa: BLE001 - surface to the client
                yield {
                    "data": json.dumps(
                        {"method": method, "event": "error", "message": str(exc)}, ensure_ascii=False
                    )
                }
                return
        yield {"data": json.dumps({"event": "done"}, ensure_ascii=False)}

    return EventSourceResponse(event_generator())
