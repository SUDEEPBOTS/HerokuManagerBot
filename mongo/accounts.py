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

logger = logging.getLogger("HerokuBot.AccountsDB")

async def add_account(user_id: int, account_name: str, api_key: str, email: str = "") -> bool:
    if db is None:
        return False
    try:
        existing_count = await db.accounts.count_documents({"user_id": user_id})
        is_active = (existing_count == 0)

        await db.accounts.update_one(
            {"user_id": user_id, "account_name": account_name},
            {
                "$set": {
                    "api_key": api_key,
                    "email": email,
                    "is_active": is_active
                }
            },
            upsert=True
        )
        invalidate_cache(f"acc:{user_id}")
        return True
    except Exception as e:
        logger.error(f"Error adding account: {e}")
        return False

async def get_all_accounts(user_id: int) -> list[dict]:
    cached = get_cache(f"acc_all:{user_id}")
    if cached is not None:
        return cached

    if db is None:
        return []
    try:
        cursor = db.accounts.find({"user_id": user_id})
        res = await cursor.to_list(length=100)
        set_cache(f"acc_all:{user_id}", res, ttl=45)
        return res
    except Exception as e:
        logger.error(f"Error fetching accounts: {e}")
        return []

async def get_active_account(user_id: int) -> tuple[str, str, str]:
    cached = get_cache(f"acc_active:{user_id}")
    if cached is not None:
        return cached

    if db is None:
        return "", "", ""
    try:
        doc = await db.accounts.find_one({"user_id": user_id, "is_active": True})
        if not doc:
            doc = await db.accounts.find_one({"user_id": user_id})
        if doc:
            res = (doc.get("api_key", ""), doc.get("account_name", "Default"), doc.get("email", ""))
            set_cache(f"acc_active:{user_id}", res, ttl=45)
            return res
        return "", "", ""
    except Exception as e:
        logger.error(f"Error getting active account: {e}")
        return "", "", ""

async def set_active_account(user_id: int, account_name: str) -> bool:
    if db is None:
        return False
    try:
        await db.accounts.update_many({"user_id": user_id}, {"$set": {"is_active": False}})
        res = await db.accounts.update_one(
            {"user_id": user_id, "account_name": account_name},
            {"$set": {"is_active": True}}
        )
        invalidate_cache(f"acc:{user_id}")
        invalidate_cache(f"acc_active:{user_id}")
        invalidate_cache(f"acc_all:{user_id}")
        return res.modified_count > 0
    except Exception as e:
        logger.error(f"Error setting active account: {e}")
        return False

async def delete_account(user_id: int, account_name: str) -> bool:
    if db is None:
        return False
    try:
        res = await db.accounts.delete_one({"user_id": user_id, "account_name": account_name})
        if res.deleted_count > 0:
            remaining = await get_all_accounts(user_id)
            if remaining and not any(a.get("is_active") for a in remaining):
                await db.accounts.update_one(
                    {"_id": remaining[0]["_id"]},
                    {"$set": {"is_active": True}}
                )
            invalidate_cache(f"acc:{user_id}")
            invalidate_cache(f"acc_active:{user_id}")
            invalidate_cache(f"acc_all:{user_id}")
            return True
        return False
    except Exception as e:
        logger.error(f"Error deleting account: {e}")
        return False
