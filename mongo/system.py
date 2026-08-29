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
import config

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

async def get_logger_config() -> dict:
    cached = get_cache("sys:logger_cfg")
    if cached is not None:
        return cached
    if db is None:
        return {
            "channel_id": config.LOG_CHANNEL or 0,
            "log_start": True,
            "log_accounts": True,
            "log_deploys": True,
            "log_actions": True
        }
    try:
        doc = await db.system_config.find_one({"key": "logger_config"})
        res = doc.get("value", {}) if doc else {}
        defaults = {
            "channel_id": config.LOG_CHANNEL or 0,
            "log_start": True,
            "log_accounts": True,
            "log_deploys": True,
            "log_actions": True
        }
        defaults.update(res)
        set_cache("sys:logger_cfg", defaults, ttl=60)
        return defaults
    except Exception:
        return {
            "channel_id": config.LOG_CHANNEL or 0,
            "log_start": True,
            "log_accounts": True,
            "log_deploys": True,
            "log_actions": True
        }

async def set_logger_config(
    channel_id: int = None,
    log_start: bool = None,
    log_accounts: bool = None,
    log_deploys: bool = None,
    log_actions: bool = None
) -> bool:
    if db is None:
        return False
    try:
        cur = await get_logger_config()
        if channel_id is not None:
            cur["channel_id"] = channel_id
        if log_start is not None:
            cur["log_start"] = log_start
        if log_accounts is not None:
            cur["log_accounts"] = log_accounts
        if log_deploys is not None:
            cur["log_deploys"] = log_deploys
        if log_actions is not None:
            cur["log_actions"] = log_actions

        await db.system_config.update_one(
            {"key": "logger_config"},
            {"$set": {"value": cur}},
            upsert=True
        )
        invalidate_cache("sys:logger_cfg")
        return True
    except Exception:
        return False
