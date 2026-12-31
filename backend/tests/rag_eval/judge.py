"""Optional LLM-as-Judge scorer using Sank's configured OpenAI-compatible LLM client."""

from __future__ import annotations

from app.services.memory.nvidia_llm import complete_json

_JUDGE_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "faithfulness": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "correctness": {"type": "number", "minimum": 0.0, "maximum": 1.0},
        "reason": {"type": "string"},
    },
    "required": ["faithfulness", "correctness", "reason"],
    "additionalProperties": False,
}

_JUDGE_SYSTEM = (
    "You are a strict RAG evaluation judge. Score the assistant answer from 0.0 to 1.0 on:\n"
    "- faithfulness: every factual claim is directly supported by the retrieved context.\n"
    "- correctness: accurately answers the question compared to the reference answer.\n"
    "If the reference says the sources do not contain the info, reward abstention with 1.0. "
    "Respond with JSON only."
)


async def judge_answer(
    *,
    question: str,
    reference_answer: str,
    generated_answer: str,
    context_snippets: list[str],
) -> tuple[float | None, float | None, str]:
    """Return `(faithfulness, correctness, reason)` or `(None, None, error)` on failure."""
    ctx = "\n---\n".join(s[:500] for s in context_snippets[:6]) or "[empty]"
    user_prompt = (
        f"Question: {question}\n\n"
        f"Reference Answer: {reference_answer}\n\n"
        f"Retrieved Context:\n{ctx}\n\n"
        f"Generated Answer: {generated_answer}"
    )
    try:
        res = await complete_json(
            schema_name="RAGJudgeScore",
            json_schema=_JUDGE_SCHEMA,
            system_prompt=_JUDGE_SYSTEM,
            user_prompt=user_prompt,
            max_tokens=200,
        )
        faith = max(0.0, min(1.0, float(res.get("faithfulness", 0.0))))
        corr = max(0.0, min(1.0, float(res.get("correctness", 0.0))))
        return round(faith, 4), round(corr, 4), str(res.get("reason") or "")[:240]
    except Exception as exc:  # noqa: BLE001
        return None, None, f"judge_error: {type(exc).__name__}"
