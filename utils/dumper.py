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

import aiohttp

YUKI_UPLOAD_TEXT_URL = "https://yukiapi.site/upload-text"

async def dump_to_yukiapi(text: str, filename: str = "heroku_logs.log") -> tuple[bool, str]:
    """
    Asynchronously uploads raw logs to yukiapi.site and returns shareable web URL.
    """
    if not text or not text.strip():
        return False, "Logs are empty"

    try:
        data = aiohttp.FormData()
        data.add_field("text", text.strip())
        data.add_field("filename", filename)

        async with aiohttp.ClientSession() as session:
            async with session.post(YUKI_UPLOAD_TEXT_URL, data=data, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                if resp.status == 200:
                    res_json = await resp.json()
                    if res_json.get("success"):
                        return True, res_json.get("url") or res_json.get("raw_url")
                    return False, res_json.get("message", "Upload failed")
                else:
                    return False, f"HTTP Error {resp.status}"
    except Exception as e:
        return False, str(e)
