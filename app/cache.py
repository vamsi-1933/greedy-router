import hashlib
from app.config import settings
from app.db import get_redis

def make_cache_key(prompt: str) -> str:
    normalized = prompt.strip().lower()
    digest = hashlib.sha256(normalized.encode()).hexdigest()
    return f"cache:prompt:{digest}"

async def cache_lookup(prompt: str):
    try:
        r = get_redis()
        if not r:
            return None
        return await r.get(make_cache_key(prompt))
    except Exception as e:
        print(f"[Cache] lookup failed: {e}")
        return None

async def cache_save(prompt: str, response: str):
    try:
        r = get_redis()
        if not r:
            return
        await r.set(make_cache_key(prompt), response, ex=settings.CACHE_TTL_SECONDS)
    except Exception as e:
        print(f"[Cache] save failed: {e}")