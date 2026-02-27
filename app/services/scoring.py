"""
ScoringService – generates an application score and verdict by asking the LLM
to evaluate the founder's conversation and CV content.
Produces a JSON-structured result with score, verdict, and justification.
"""

import json
import logging
from typing import Optional

from openai import OpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

SCORING_PROMPT = """You are an expert startup accelerator investor evaluating a founder's application.

Based on the conversation history and CV provided, produce a structured JSON assessment.

Evaluate the founder on these four dimensions:
1. Team Quality (0–40 pts): Co-founder complementarity, domain expertise, execution track record
2. Problem & Market (0–25 pts): Problem clarity, market size, evidence of customer pain
3. Solution & Differentiation (0–20 pts): Technical innovation, uniqueness, MVP evidence
4. Traction (0–15 pts): Revenue, LOIs, users, pilots, waitlists

Return ONLY valid JSON in this exact format (no markdown, no extra text):
{
  "score": <integer 0-100>,
  "verdict": "<one of: Strong Fit, Possible Fit, Not a Fit>",
  "justification": "<2–3 sentence written explanation referencing specific evidence from the conversation>",
  "dimension_scores": {
    "team_quality": <0-40>,
    "problem_market": <0-25>,
    "solution_differentiation": <0-20>,
    "traction": <0-15>
  }
}

Important: This is an indicative assessment only. Final decisions require human review.
"""


class ScoringService:
    """Computes an application score using the LLM as evaluator."""

    def __init__(self) -> None:
        self._client = OpenAI(api_key=settings.openai_api_key)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def score(
        self,
        conversation_history: str,
        cv_text: Optional[str] = None,
    ) -> dict:
        """
        Ask the LLM to score the founder based on conversation + optional CV.

        Returns:
            dict with keys: score, verdict, justification, dimension_scores
        """
        user_content = self._build_scoring_input(conversation_history, cv_text)

        response = self._client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SCORING_PROMPT},
                {"role": "user", "content": user_content},
            ],
            temperature=0.2,  # low temperature for consistent scoring
            max_tokens=512,
            response_format={"type": "json_object"},
        )

        raw = response.choices[0].message.content or "{}"
        result = self._parse_result(raw)
        logger.info(
            "Scoring complete – score=%d, verdict=%s",
            result.get("score", 0),
            result.get("verdict", "Unknown"),
        )
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_scoring_input(
        self, conversation_history: str, cv_text: Optional[str]
    ) -> str:
        """Compose the full scoring input from conversation and CV."""
        parts = [f"[Conversation History]\n{conversation_history}"]
        if cv_text:
            parts.append(f"[Founder CV]\n{cv_text[:3000]}")  # cap CV length
        return "\n\n".join(parts)

    def _parse_result(self, raw_json: str) -> dict:
        """Safely parse the LLM JSON response; return fallback on failure."""
        try:
            data = json.loads(raw_json)
            # Validate expected keys
            score = int(data.get("score", 0))
            score = max(0, min(100, score))  # clamp to [0, 100]
            verdict = data.get("verdict", "Possible Fit")
            justification = data.get("justification", "Assessment not available.")
            dimension_scores = data.get("dimension_scores", {})
            return {
                "score": score,
                "verdict": verdict,
                "justification": justification,
                "dimension_scores": dimension_scores,
            }
        except (json.JSONDecodeError, ValueError) as exc:
            logger.error("Failed to parse scoring JSON: %s | raw=%s", exc, raw_json)
            return {
                "score": 50,
                "verdict": "Possible Fit",
                "justification": "Assessment could not be completed. Please continue the conversation.",
                "dimension_scores": {},
            }
