"""Questions router: generate suggested questions for a dataset."""

from fastapi import APIRouter, Depends

from app.deps import get_search_service
from app.schemas import QuestionsOut, QuestionsRequest
from app.services.search_service import SearchService

router = APIRouter(prefix="/api", tags=["questions"])


@router.post("/questions", response_model=QuestionsOut)
async def generate_questions(
    req: QuestionsRequest, svc: SearchService = Depends(get_search_service)
) -> QuestionsOut:
    questions = await svc.question_gen(req.dataset, req.n)
    return QuestionsOut(questions=questions)
