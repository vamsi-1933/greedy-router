from datetime import datetime, timezone
from app.db import get_mongo_db



async def log_request(
    request_id: str,
    user_id: str,
    prompt: str,
    response: str,
    route: str,
    model_used: str | None,
    cached: bool,
    latency_ms: float,
    cost_usd: float,
):
    db = get_mongo_db()
    await db.llmops_logs.insert_one({
        "request_id": request_id,
        "user_id": user_id,
        "prompt": prompt,
        "response": response,
        "route": route,
        "model_used": model_used,
        "cached": cached,
        "latency_ms": latency_ms,
        "cost_usd": cost_usd,
        "timestamp": datetime.now(timezone.utc),
    })