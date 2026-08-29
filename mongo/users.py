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

import time
import logging
from mongo.db import db
from utils.cache import get_cache, set_cache, invalidate_cache

logger = logging.getLogger("HerokuBot.UsersDB")

async def register_user(user_id: int, username: str = "", first_name: str = "") -> bool:
    if db is None:
        return False
    try:
        user = await db.bot_users.find_one({"user_id": user_id})
        is_new = user is None
        await db.bot_users.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "username": username,
                    "first_name": first_name,
                    "last_seen": int(time.time())
                },
                "$setOnInsert": {
                    "joined_at": int(time.time())
                }
            },
            upsert=True
        )
        return is_new
    except Exception as e:
        logger.error(f"Error registering user {user_id}: {e}")
        return False

async def get_all_users() -> list[int]:
    if db is None:
        return []
    try:
        cursor = db.bot_users.find({}, {"user_id": 1})
        users = await cursor.to_list(length=100000)
        return [u["user_id"] for u in users if "user_id" in u]
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        return []

async def get_users_count() -> int:
    cached = get_cache("stats:users_count")
    if cached is not None:
        return cached
    if db is None:
        return 0
    try:
        res = await db.bot_users.count_documents({})
        set_cache("stats:users_count", res, ttl=30)
        return res
    except Exception:
        return 0

async def is_banned(user_id: int) -> bool:
    cached = get_cache(f"ban:{user_id}")
    if cached is not None:
        return cached
    if db is None:
        return False
    try:
        doc = await db.banned_users.find_one({"user_id": user_id})
        res = doc is not None
        set_cache(f"ban:{user_id}", res, ttl=60)
        return res
    except Exception:
        return False

async def ban_user(user_id: int, reason: str = "Violation of terms") -> bool:
    if db is None:
        return False
    try:
        await db.banned_users.update_one(
            {"user_id": user_id},
            {"$set": {"reason": reason, "banned_at": int(time.time())}},
            upsert=True
        )
        invalidate_cache(f"ban:{user_id}")
        return True
    except Exception:
        return False

async def unban_user(user_id: int) -> bool:
    if db is None:
        return False
    try:
        res = await db.banned_users.delete_one({"user_id": user_id})
        invalidate_cache(f"ban:{user_id}")
        return res.deleted_count > 0
    except Exception:
        return False

async def get_banned_users() -> list[dict]:
    if db is None:
        return []
    try:
        cursor = db.banned_users.find({})
        return await cursor.to_list(length=1000)
    except Exception:
        return []
