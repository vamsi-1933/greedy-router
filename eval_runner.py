import json
import httpx
import asyncio
from datetime import datetime, timezone
from statistics import mean
import redis
from app.db import init_db, close_db, get_mongo_db

API_URL = "http://localhost:8000/v1/chat"
POLICIES = ["always_cheap", "always_strong", "auto_router"]

def flush_cache():
    r = redis.from_url("redis://localhost:6379/0")
    r.flushdb()
    r.close()

async def run_one(client, prompt, policy):
    try:
        r = await client.post(API_URL, json={"prompt": prompt, "policy": policy}, timeout=60)
        if r.status_code == 403:
            return {"status": 403, "response": "403", "cost_usd": 0.0, "latency_ms": 0.0}
        data = r.json()
        return {
            "status": r.status_code,
            "response": str(data.get("response", "")),
            "cost_usd": float(data.get("cost_usd", 0.0)),
            "latency_ms": float(data.get("latency_ms", 0.0)),
            "source": data.get("source", ""),
            "model_used": data.get("model_used"),
        }
    except Exception as e:
        return {"status": 0, "response": str(e), "cost_usd": 0.0, "latency_ms": 0.0}

async def eval_policy(tasks, policy):
    results = []
    async with httpx.AsyncClient() as client:
        for task in tasks:
            res = await run_one(client, task["prompt"], policy)
            passed = task["expected"].lower() in res["response"].lower()
            if task["category"] == "guardrail":
                passed = res["status"] == 403
            results.append({**task, **res, "passed": passed})
    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    return {
        "policy": policy,
        "pass_rate": passed_count / total,
        "total_cost_usd": sum(r["cost_usd"] for r in results),
        "avg_latency_ms": mean(r["latency_ms"] for r in results),
        "results": results,
    }

async def main():
    with open("eval_tasks.json") as f:
        tasks = json.load(f)

    reports = []
    for policy in POLICIES:
        print(f"\nRunning {policy} on {len(tasks)} tasks...")
        flush_cache()
        rep = await eval_policy(tasks, policy)
        reports.append(rep)
        print(
            f"  Pass rate: {rep['pass_rate']*100:.1f}% | "
            f"Cost: ${rep['total_cost_usd']:.6f} | "
            f"Avg latency: {rep['avg_latency_ms']:.1f}ms"
        )

    with open("eval_report.json", "w") as f:
        json.dump(reports, f, indent=2)

    summary = [
        {
            "policy": r["policy"],
            "pass_rate": r["pass_rate"],
            "total_cost_usd": r["total_cost_usd"],
            "avg_latency_ms": r["avg_latency_ms"],
        }
        for r in reports
    ]

    await init_db()
    db = get_mongo_db()
    await db.eval_reports.delete_many({})
    await db.eval_reports.insert_one({
        "summary": summary,
        "timestamp": datetime.now(timezone.utc),
    })
    await close_db()

    print("\nSaved comparative report to eval_report.json and MongoDB eval_reports")

if __name__ == "__main__":
    asyncio.run(main())