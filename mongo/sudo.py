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
import config
from utils.cache import get_cache, set_cache, invalidate_cache

logger = logging.getLogger("HerokuBot.SudoDB")

async def get_sudo_list() -> list[int]:
    cached = get_cache("sudo_list")
    if cached is not None:
        return cached

    sudos = list(config.SUDO_USERS)
    if db is not None:
        try:
            cursor = db.sudo_users.find({})
            db_sudos = await cursor.to_list(length=100)
            for s in db_sudos:
                uid = s.get("user_id")
                if uid and uid not in sudos:
                    sudos.append(uid)
        except Exception as e:
            logger.error(f"Error fetching sudo users: {e}")
    set_cache("sudo_list", sudos, ttl=120)
    return sudos

async def is_sudo(user_id: int) -> bool:
    if user_id == config.OWNER_ID or user_id in config.SUDO_USERS:
        return True
    sudos = await get_sudo_list()
    return user_id in sudos

async def add_sudo(user_id: int) -> bool:
    if db is None:
        return False
    try:
        await db.sudo_users.update_one(
            {"user_id": user_id},
            {"$set": {"user_id": user_id}},
            upsert=True
        )
        invalidate_cache("sudo_list")
        return True
    except Exception as e:
        logger.error(f"Error adding sudo: {e}")
        return False

async def remove_sudo(user_id: int) -> bool:
    if db is None or user_id == config.OWNER_ID:
        return False
    try:
        res = await db.sudo_users.delete_one({"user_id": user_id})
        invalidate_cache("sudo_list")
        return res.deleted_count > 0
    except Exception as e:
        logger.error(f"Error removing sudo: {e}")
        return False
