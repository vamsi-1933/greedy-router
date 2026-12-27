from motor.motor_asyncio import AsyncIOMotorClient
import redis.asyncio as redis
from app.config import settings

mongo_client = None
mongo_db = None
redis_client = None

async def init_db():
    global mongo_client, mongo_db, redis_client
    mongo_client = AsyncIOMotorClient(settings.MONGO_URI)
    mongo_db = mongo_client[settings.MONGO_DB_NAME]
    redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

async def close_db():
    global mongo_client, redis_client
    if mongo_client:
        mongo_client.close()
    if redis_client:
        await redis_client.aclose()

def get_mongo_db():
    return mongo_db

def get_redis():
    return redis_client