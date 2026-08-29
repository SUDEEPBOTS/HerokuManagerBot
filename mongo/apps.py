# ═════════════════════════════════════════════════════════════════════
# Copyright (c) 2026 @SUDEEPBOTS <HellfireDevs>
# Location: Delhi / Noida
#
# All rights reserved.
# This code is the intellectual property of SUDEEPBOTS.
#
# Licensed under the MIT License:
# - Permission is hereby granted to inspect, learn, and submit improvements.
# - Commercial redistribution or claiming as own without permission is prohibited.
#
# Contact: sudeepgithub@gmail.com | Telegram: @sivamXpruff
# ═════════════════════════════════════════════════════════════════════

import logging
from mongo.db import db
from utils.cache import get_cache, set_cache

logger = logging.getLogger("HerokuBot.AppsDB")

async def set_active_app(user_id: int, app_name: str) -> bool:
    if db is None:
        return False
    try:
        await db.active_apps.update_one(
            {"user_id": user_id},
            {"$set": {"app_name": app_name}},
            upsert=True
        )
        set_cache(f"app_active:{user_id}", app_name, ttl=60)
        return True
    except Exception as e:
        logger.error(f"Error setting active app: {e}")
        return False

async def get_active_app(user_id: int) -> str:
    cached = get_cache(f"app_active:{user_id}")
    if cached is not None:
        return cached

    if db is None:
        return ""
    try:
        doc = await db.active_apps.find_one({"user_id": user_id})
        res = doc.get("app_name", "") if doc else ""
        set_cache(f"app_active:{user_id}", res, ttl=60)
        return res
    except Exception as e:
        logger.error(f"Error getting active app: {e}")
        return ""
