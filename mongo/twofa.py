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
from mongo.db import db
from utils.cache import get_cache, set_cache, invalidate_cache

async def get_saved_2fa_keys(user_id: int) -> list[dict]:
    cache_key = f"twofa_vault:{user_id}"
    cached = get_cache(cache_key)
    if cached is not None:
        return cached

    if db is None:
        return []

    try:
        cursor = db.twofa_vault.find({"user_id": user_id}).sort("created_at", -1)
        results = await cursor.to_list(length=50)
        set_cache(cache_key, results, ttl=60)
        return results
    except Exception:
        return []

async def save_2fa_key(user_id: int, label: str, secret: str, issuer: str = "") -> bool:
    if db is None:
        return False
    try:
        await db.twofa_vault.update_one(
            {"user_id": user_id, "label": label},
            {
                "$set": {
                    "secret": secret,
                    "issuer": issuer,
                    "updated_at": int(time.time())
                },
                "$setOnInsert": {
                    "user_id": user_id,
                    "label": label,
                    "created_at": int(time.time())
                }
            },
            upsert=True
        )
        invalidate_cache(f"twofa_vault:{user_id}")
        return True
    except Exception:
        return False

async def delete_saved_2fa_key(user_id: int, label: str) -> bool:
    if db is None:
        return False
    try:
        res = await db.twofa_vault.delete_one({"user_id": user_id, "label": label})
        invalidate_cache(f"twofa_vault:{user_id}")
        return res.deleted_count > 0
    except Exception:
        return False
