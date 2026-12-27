# test_logger.py
import asyncio
from app.db import init_db, close_db
from app.logger import log_request

async def test():
    await init_db()
    await log_request(
        request_id="req-1",
        user_id="u1",
        prompt="hello",
        response="world",
        route="test_route",
        model_used=None,
        cached=False,
        latency_ms=10.0,
        cost_usd=0.0,
    )
    print("logged ok")
    await close_db()

asyncio.run(test())