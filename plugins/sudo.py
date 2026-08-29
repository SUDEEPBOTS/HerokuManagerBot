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

from pyrogram import Client, filters, types
from mongo.sudo import is_sudo, add_sudo, remove_sudo, get_sudo_list
import config

@Client.on_message(filters.command("sudo") & filters.user(config.OWNER_ID))
async def add_sudo_cmd(client: Client, message: types.Message):
    if len(message.command) < 2:
        return await message.reply("<blockquote><i>Usage:</i> <code>/sudo &lt;user_id&gt;</code></blockquote>")
    target_id = int(message.command[1].strip())
    await add_sudo(target_id, added_by=message.from_user.id)
    await message.reply(f"<blockquote><b>{config.P_CHECK} 𝐒ᴜᴅᴏ 𝐔sєꝛ 𝐀ᴅᴅєᴅ:</b> <code>{target_id}</code></blockquote>")

@Client.on_message(filters.command("rmsudo") & filters.user(config.OWNER_ID))
async def rm_sudo_cmd(client: Client, message: types.Message):
    if len(message.command) < 2:
        return await message.reply("<blockquote><i>Usage:</i> <code>/rmsudo &lt;user_id&gt;</code></blockquote>")
    target_id = int(message.command[1].strip())
    await remove_sudo(target_id)
    await message.reply(f"<blockquote><b>{config.P_CHECK} 𝐒ᴜᴅᴏ 𝐔sєꝛ 𝐑єᴍᴏᴠєᴅ:</b> <code>{target_id}</code></blockquote>")

@Client.on_message(filters.command("sudolist") & filters.private)
async def sudo_list_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return await message.reply(f"<blockquote><b>{config.P_CROSS} 𝐀ᴄᴄєss 𝐃єɴɪєᴅ!</b></blockquote>")

    s_list = await get_sudo_list()
    lines = [f"• <code>{u}</code>" + (" (Owner)" if u == config.OWNER_ID else "") for u in s_list]
    text = (
        f"<blockquote><b>👑 𝐀ᴜᴛʜᴏꝛɪᴢєᴅ 𝐒ᴜᴅᴏ 𝐔sєꝛs ({len(s_list)})</b></blockquote>\n\n"
        f"<blockquote>" + "\n".join(lines) + "</blockquote>"
    )
    await message.reply(text)
