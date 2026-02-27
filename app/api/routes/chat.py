"""
Chat route – POST /api/chat
Handles user messages, retrieves RAG context, calls the LLM,
and optionally triggers scoring when enough turns have accumulated.
"""

import logging
from functools import lru_cache

from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.models.schemas import ChatRequest, ChatResponse
from app.services.llm import LLMService
from app.services.rag import RAGService
from app.services.scoring import ScoringService

logger = logging.getLogger(__name__)
router = APIRouter()


# Module-level singletons (one instance per worker process)
@lru_cache(maxsize=1)
def _get_llm() -> LLMService:
    return LLMService()


@lru_cache(maxsize=1)
def _get_rag() -> RAGService:
    return RAGService()


@lru_cache(maxsize=1)
def _get_scorer() -> ScoringService:
    return ScoringService()


@router.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest) -> ChatResponse:
    """
    Process a single chat turn.

    - Retrieves relevant context chunks from the knowledge base (RAG).
    - Sends the enriched message to the LLM with conversation history.
    - After `scoring_trigger_turns` turns and if a CV is present, computes a score.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    llm = _get_llm()
    rag = _get_rag()
    scorer = _get_scorer()

    # Retrieve relevant knowledge-base chunks for this query
    try:
        context = rag.retrieve(request.message)
    except Exception as exc:
        logger.error("RAG retrieval failed: %s", exc)
        context = ""

    # Get LLM reply (history is maintained inside LLMService per session)
    try:
        reply = llm.chat(
            session_id=request.session_id,
            user_message=request.message,
            context=context,
            cv_text=request.cv_text,
        )
    except Exception as exc:
        logger.error("LLM call failed: %s", exc)
        raise HTTPException(status_code=502, detail="LLM service error. Please retry.")

    # Determine whether to trigger scoring
    turn_count = llm.get_turn_count(request.session_id)
    should_score = (
        turn_count >= settings.scoring_trigger_turns
        and request.cv_text  # CV must be uploaded
    )

    score_data: dict = {}
    if should_score:
        try:
            history_text = llm.get_history_text(request.session_id)
            score_data = scorer.score(
                conversation_history=history_text,
                cv_text=request.cv_text,
            )
        except Exception as exc:
            logger.error("Scoring failed: %s", exc)
            # Non-fatal: return reply without score

    return ChatResponse(
        reply=reply,
        score=score_data.get("score"),
        verdict=score_data.get("verdict"),
        justification=score_data.get("justification"),
    )
