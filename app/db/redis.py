from redis.asyncio import Redis
from app.core.config import settings

# 进程级单例，惰性连接
redis_client = Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    retry_on_timeout=True,
    health_check_interval=30,
)

async def check_redis() -> None:
    await redis_client.ping()

async def dispose_redis() -> None:
    await redis_client.aclose()
    

async def add_jti_to_blacklist(jti: str) -> None:
    await redis_client.set(f"jwt:blacklist:{jti}", "1", ex=3360)
    
async def is_jti_blacklisted(jti: str) -> bool:
    return await redis_client.get(f"jwt:blacklist:{jti}") is not None