import logging
from mongo.db import db
from utils.cache import get_cache, set_cache, invalidate_cache

logger = logging.getLogger("HerokuBot.SystemDB")

async def is_maintenance_mode() -> bool:
    cached = get_cache("sys:maint")
    if cached is not None:
        return cached
    if db is None:
        return False
    try:
        doc = await db.system_config.find_one({"key": "maintenance_mode"})
        res = bool(doc.get("enabled", False)) if doc else False
        set_cache("sys:maint", res, ttl=60)
        return res
    except Exception:
        return False

async def set_maintenance_mode(enabled: bool) -> bool:
    if db is None:
        return False
    try:
        await db.system_config.update_one(
            {"key": "maintenance_mode"},
            {"$set": {"enabled": enabled}},
            upsert=True
        )
        invalidate_cache("sys:maint")
        return True
    except Exception:
        return False
