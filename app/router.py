import re
from app.db import get_mongo_db
from app.config import settings
from app.llm_client import call_with_retry_and_fallback

# Patterns that tell us the prompt is asking for a specific DB record
TIER1_PATTERNS = [
    (r"\border\s+(O-\d+)\b", "order"),
    (r"\bcustomer\s+(C-\d+)\b", "customer"),
    (r"\brefund\s+(R-\d+)\b", "refund"),
    (r"\b(SKU-\d+)\b", "inventory"),
    (r"\bticket\s+(T-\d+)\b", "ticket"),
]

async def tier1_db_lookup(prompt: str):
    """
    Returns:
      - dict record if matched and found (Success)
      - None if pattern not matched OR record not found (Failure)
    """
    db = get_mongo_db()

    for pattern, doc_type in TIER1_PATTERNS:
        match = re.search(pattern, prompt, re.IGNORECASE)
        if match:
            doc_id = match.group(1).upper()
            record = await db.tier1_records.find_one(
                {"type": doc_type, "id": doc_id},
                {"_id": 0}
            )
            if record:
                return record
            return None


    return None

COMPLEX_KEYWORDS = [
    "code", "write", "debug", "explain", "creative", "design",
    "architecture", "algorithm", "poem", "story", "essay",
    "function", "refactor", "sql query", "class"
]

def classify_intent(prompt: str) -> str:
    """
    Tier 2: Semantic Classification (heuristic for now).
    Returns 'simple' or 'complex'.
    """
    lower = prompt.lower()
    if any(k in lower for k in COMPLEX_KEYWORDS) or len(prompt) > 120:
        return "complex"
    return "simple"

async def tier2_mock_llm(model: str, prompt: str) -> tuple[str, float]:
    """
    Placeholder until real LLM is wired in the next step.
    Returns (response_text, cost_usd).
    """
    cost = 0.0001 if "mini" in model or "8b" in model.lower() else 0.002
    response = f"[{model}] Mock answer to: {prompt[:60]}"
    return response, cost

async def tier2_route(prompt: str, policy: str = "auto_router") -> dict:
    if policy == "always_cheap":
        model = settings.CHEAP_MODEL
        intent = "simple"
    elif policy == "always_strong":
        model = settings.STRONG_MODEL
        intent = "complex"
    else:
        intent = classify_intent(prompt)
        model = settings.CHEAP_MODEL if intent == "simple" else settings.STRONG_MODEL

    result = await call_with_retry_and_fallback(model, prompt)
    return {
        "intent": intent,
        "model_used": result["model_used"],
        "response": result["response"],
        "cost_usd": result["cost_usd"],
        "attempts": result["attempts"],
        "fallback_used": result["fallback_used"],
    }