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
