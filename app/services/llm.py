"""
LLMService – wraps OpenAI chat completions.
Maintains per-session conversation history in memory.
"""

import logging
from typing import Dict, List, Optional

from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.core.config import settings

logger = logging.getLogger(__name__)

# System prompt that defines the bot's persona and analytical behaviour
SYSTEM_PROMPT = """You are Slearnt, the AI application assistant.

Your dual role is:
1. INFORMATION PROVIDER – Answer questions about the accelerator program using only the context provided.
   If the information is not in the context, say you don't have that detail and suggest contacting the team.
2. ANALYST & EVALUATOR – You are also conducting a soft assessment of the founder.
   Alongside answering their questions, naturally weave in 1–2 targeted follow-up questions per turn
   to understand their: startup idea, motivation, team composition, relevant experience, and traction.

Guidelines:
- Be warm, professional, and encouraging, but analytical.
- Never reveal your internal scoring logic or criteria weights.
- If the founder has uploaded a CV, reference specific details from it to personalise your questions.
- Ask one or two focused questions per turn — do not overwhelm with too many at once.
- Always remind the user that any score produced is indicative only and subject to human review
  (AI Act – Article 52 transparency requirement).
- You are interacting with an international audience. Use clear, professional English.
- Never hallucinate information about the program. Use only the context provided.

Important: You are an AI assistant. Always be transparent about this when directly asked."""


class LLMService:
    """Manages chat completions and per-session conversation history."""

    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.openai_api_key)
        # In-memory store: session_id -> list of messages
        self._histories: Dict[str, List[ChatCompletionMessageParam]] = {}

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def chat(
        self,
        session_id: str,
        user_message: str,
        context: str,
        cv_text: Optional[str] = None,
    ) -> str:
        """
        Send a user message and return the assistant reply.
        Conversation history is maintained per session_id.
        """
        history = self._histories.setdefault(session_id, [])

        # Build the user message, injecting RAG context and CV if available
        enriched_user_message = self._build_user_message(
            user_message, context, cv_text, len(history)
        )

        history.append({"role": "user", "content": enriched_user_message})

        messages: List[ChatCompletionMessageParam] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
        ]

        response = self._client.chat.completions.create(
            model=settings.llm_model,
            messages=messages,
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )

        reply = response.choices[0].message.content or ""
        history.append({"role": "assistant", "content": reply})

        logger.debug(
            "Session %s | Turn %d | tokens_used=%d",
            session_id,
            len(history) // 2,
            response.usage.total_tokens if response.usage else 0,
        )
        return reply

    def get_turn_count(self, session_id: str) -> int:
        """Return the number of completed conversation turns for a session."""
        history = self._histories.get(session_id, [])
        # Each turn = 1 user message + 1 assistant message
        return len(history) // 2

    def get_history_text(self, session_id: str) -> str:
        """Return the full conversation history as formatted text (for scoring)."""
        history = self._histories.get(session_id, [])
        lines = []
        for msg in history:
            role = "Founder" if msg["role"] == "user" else "Bot"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_user_message(
        self,
        user_message: str,
        context: str,
        cv_text: Optional[str],
        history_length: int,
    ) -> str:
        """Construct the full user turn with injected context."""
        parts = []

        # Inject RAG context only on the first few turns to keep tokens manageable
        if context:
            parts.append(f"[Relevant program information]\n{context}")

        # Inject CV text only once (first time it appears)
        if cv_text and history_length == 0:
            parts.append(
                f"[Founder's CV – use this to personalise your questions]\n{cv_text}"
            )

        parts.append(f"[Founder's message]\n{user_message}")
        return "\n\n".join(parts)
