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
from typing import Any, Optional

_MEMORY_CACHE: dict[str, tuple[Any, float]] = {}

def get_cache(key: str) -> Optional[Any]:
    now = time.time()
    if key in _MEMORY_CACHE:
        val, expiry = _MEMORY_CACHE[key]
        if now < expiry:
            return val
        del _MEMORY_CACHE[key]
    return None

def set_cache(key: str, value: Any, ttl: int = 60) -> None:
    _MEMORY_CACHE[key] = (value, time.time() + ttl)

def invalidate_cache(prefix_or_key: str) -> None:
    keys_to_del = [k for k in _MEMORY_CACHE if k.startswith(prefix_or_key)]
    for k in keys_to_del:
        _MEMORY_CACHE.pop(k, None)
