import hashlib
from app.config import settings
from app.db import get_redis

def make_cache_key(prompt: str) -> str:
    # Normalize prompt so "Hello" and "hello " share cache
    normalized = prompt.strip().lower()
    digest = hashlib.sha256(normalized.encode()).hexdigest()
    return f"cache:prompt:{digest}"

async def cache_lookup(prompt: str):
    r = get_redis()
    key = make_cache_key(prompt)
    value = await r.get(key)
    return value  # None means Miss, string means Hit

async def cache_save(prompt: str, response: str):
    r = get_redis()
    key = make_cache_key(prompt)
    await r.set(key, response, ex=settings.CACHE_TTL_SECONDS)