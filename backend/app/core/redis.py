import redis

from app.core.config import settings


def get_redis_client() -> redis.Redis:
    """Redisクライアント生成。現時点ではキャッシュ機能は未使用（準備のみ）。"""
    return redis.Redis.from_url(settings.redis_url, decode_responses=True)
