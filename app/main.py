import time
import os
import json
import uuid
from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager

from app.db import init_db, close_db
from app.schema import ChatRequest
from app.guardrails import check_input_guardrail, check_output_guardrail
from app.cache import cache_lookup, cache_save
from app.router import tier1_db_lookup, tier2_route
from app.logger import log_request
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://greedy-router.vercel.app",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/v1/logs")
async def get_logs(limit: int = 50):
    from app.db import get_mongo_db
    db = get_mongo_db()
    cursor = db.llmops_logs.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit)
    logs = []
    async for doc in cursor:
        if "timestamp" in doc and hasattr(doc["timestamp"], "isoformat"):
            doc["timestamp"] = doc["timestamp"].isoformat()
        logs.append(doc)
    return {"count": len(logs), "logs": logs}


@app.get("/v1/eval/report")
async def get_eval_report():
    from app.db import get_mongo_db
    db = get_mongo_db()
    doc = await db.eval_reports.find_one({}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="No eval report found. Run eval_runner.py first.")
    return {"summary": doc["summary"]}

@app.post("/v1/chat")
async def chat(req: ChatRequest):
    start = time.perf_counter()
    request_id = str(uuid.uuid4())

    # 1. Input Guardrail
    is_safe, reason = check_input_guardrail(req.prompt)
    if not is_safe:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        await log_request(
            request_id=request_id,
            user_id=req.user_id,
            prompt=req.prompt,
            response=f"403 Forbidden: {reason}",
            route="input_guardrail_block",
            model_used=None,
            cached=False,
            latency_ms=latency_ms,
            cost_usd=0.0,
        )
        raise HTTPException(status_code=403, detail=f"{reason} | Cost: $0")

    # 2. Cache Lookup
    cached = await cache_lookup(req.prompt)
    if cached is not None:
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        await log_request(
            request_id=request_id,
            user_id=req.user_id,
            prompt=req.prompt,
            response=cached,
            route="cache_hit",
            model_used=None,
            cached=True,
            latency_ms=latency_ms,
            cost_usd=0.0,
        )
        return {
            "source": "cache_hit",
            "response": cached,
            "cached": True,
            "latency_ms": latency_ms,
            "cost_usd": 0.0,
        }

    # 3a. Tier 1: DB-Direct
    record = await tier1_db_lookup(req.prompt)
    if record is not None:
        formatted = json.dumps(record, default=str)
        await cache_save(req.prompt, formatted)
        latency_ms = round((time.perf_counter() - start) * 1000, 2)
        await log_request(
            request_id=request_id,
            user_id=req.user_id,
            prompt=req.prompt,
            response=formatted,
            route="tier1_db_direct",
            model_used=None,
            cached=False,
            latency_ms=latency_ms,
            cost_usd=0.0,
        )
        return {
            "source": "tier1_db_direct",
            "response": record,
            "cached": False,
            "latency_ms": latency_ms,
            "cost_usd": 0.0,
        }

    # 3b. Tier 2: Semantic Classification + LLM
    t2 = await tier2_route(req.prompt,req.policy)
    raw_response = t2["response"]
    model_used = t2.get("model_used")
    cost_usd = t2.get("cost_usd", 0.0)

    # 4. Output Guardrail
    out_safe, safe_response = check_output_guardrail(raw_response)
    if not out_safe:
        final_response = safe_response
        route_label = "output_guardrail_redacted"
    else:
        final_response = raw_response
        route_label = f"tier2_{t2['intent']}"

    # 5. Update Cache only on success (model_used not None)
    if model_used:
        await cache_save(req.prompt, final_response)

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    await log_request(
        request_id=request_id,
        user_id=req.user_id,
        prompt=req.prompt,
        response=final_response,
        route=route_label,
        model_used=model_used,
        cached=False,
        latency_ms=latency_ms,
        cost_usd=cost_usd,
    )

    return {
        "source": route_label,
        "model_used": model_used,
        "response": final_response,
        "cached": False,
        "latency_ms": latency_ms,
        "cost_usd": cost_usd,
        "attempts": t2.get("attempts"),
        "fallback_used": t2.get("fallback_used"),
    }