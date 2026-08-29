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

import os
from dotenv import load_dotenv

load_dotenv()

def get_env_int(key: str, default: int = 0) -> int:
    try:
        val = os.getenv(key)
        return int(val) if val else default
    except Exception:
        return default

def get_env_list(key: str) -> list[int]:
    val = os.getenv(key, "")
    if not val:
        return []
    res = []
    for x in val.split(","):
        x = x.strip()
        if x.isdigit():
            res.append(int(x))
    return res

API_ID = get_env_int("API_ID", 27632836)
API_HASH = os.getenv("API_HASH", "6f216892136d985f104a378dc3e417ec")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = get_env_int("OWNER_ID", 8622977373)
SUDO_USERS = get_env_list("SUDO_USERS")
if OWNER_ID and OWNER_ID not in SUDO_USERS:
    SUDO_USERS.append(OWNER_ID)

MONGO_URI = os.getenv("MONGO_URI", "")
DB_NAME = os.getenv("DB_NAME", "HerokuManagerBot")
YUKISDB_API_KEY = os.getenv("YUKISDB_API_KEY", "ydb_live_6z0uOVLsf6coDAP3KUvDQve1x2RTQe-qQUKgBN5bc_w")

HEROKU_API_KEY = os.getenv("HEROKU_API_KEY", "")

START_PIC = os.getenv("START_PIC", "https://yukiapi.site/file/0z3Q9oA9")
LOG_CHANNEL = get_env_int("LOG_CHANNEL", 0)

P_HEROKU = "🚀"
P_DYNO = "⚡"
P_APP = "📱"
P_LOG = "📋"
P_VARS = "⚙️"
P_CHECK = "✅"
P_WARN = "⚠️"
P_CROSS = "❌"
P_LOCK = "🔒"
P_KEY = "🔑"
P_REFRESH = "🔄"
P_TRASH = "🗑️"
P_BACK = "🔙"
