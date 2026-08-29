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

async def get_fsub_config() -> dict:
    cached = get_cache("sys:fsub")
    if cached is not None:
        return cached
    if db is None:
        return {"enabled": False, "chat_id": "", "invite_link": ""}
    try:
        doc = await db.system_config.find_one({"key": "fsub_config"})
        res = doc.get("value", {"enabled": False, "chat_id": "", "invite_link": ""}) if doc else {"enabled": False, "chat_id": "", "invite_link": ""}
        set_cache("sys:fsub", res, ttl=60)
        return res
    except Exception:
        return {"enabled": False, "chat_id": "", "invite_link": ""}

async def set_fsub_config(enabled: bool, chat_id: str = None, invite_link: str = None) -> bool:
    if db is None:
        return False
    try:
        cur = await get_fsub_config()
        new_val = {
            "enabled": enabled,
            "chat_id": chat_id if chat_id is not None else cur.get("chat_id", ""),
            "invite_link": invite_link if invite_link is not None else cur.get("invite_link", "")
        }
        await db.system_config.update_one(
            {"key": "fsub_config"},
            {"$set": {"value": new_val}},
            upsert=True
        )
        invalidate_cache("sys:fsub")
        return True
    except Exception:
        return False
