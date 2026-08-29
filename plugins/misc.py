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
from pyrogram import Client, filters, types

START_TIME = time.time()

@Client.on_message(filters.command("ping") & filters.private)
async def ping_cmd(client: Client, message: types.Message):
    t1 = time.time()
    msg = await message.reply(f"<blockquote>⚡ <i>Pinging HerokuBot...</i></blockquote>")
    t2 = time.time()
    ping_ms = round((t2 - t1) * 1000, 2)
    uptime_sec = int(time.time() - START_TIME)

    hours, remainder = divmod(uptime_sec, 3600)
    minutes, seconds = divmod(remainder, 60)
    uptime_str = f"{hours}h {minutes}m {seconds}s"

    await msg.edit_text(
        f"<blockquote><b>🏓 𝐏ᴏɴɢ!</b></blockquote>\n\n"
        f"<blockquote>⚡ <b>𝐒ᴘєєᴅ:</b> <code>{ping_ms} ms</code>\n"
        f"⏳ <b>𝐔ᴘᴛɪᴍє:</b> <code>{uptime_str}</code>\n"
        f"🤖 <b>𝐅ꝛᴀᴍєᴡᴏꝛᴋ:</b> <code>Kurigram MTProto v2.2.25</code></blockquote>"
    )
