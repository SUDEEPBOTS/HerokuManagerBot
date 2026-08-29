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
from pyrogram import Client, enums, types
from mongo.system import get_fsub_config
from mongo.sudo import is_sudo
from utils.fonts import font, bq, format_multi_bq
from utils.keyboards import cbtn, ikb
import config

logger = logging.getLogger("HerokuBot.FSub")

async def check_fsub(client: Client, user_id: int) -> tuple[bool, str, str]:
    """
    Returns (is_passed, invite_link, channel_title)
    """
    if await is_sudo(user_id):
        return True, "", ""

    cfg = await get_fsub_config()
    if not cfg.get("enabled") or not cfg.get("chat_id"):
        return True, "", ""

    target_chat = cfg["chat_id"]
    try:
        if str(target_chat).startswith("-100") or str(target_chat).isdigit():
            target_chat = int(target_chat)
    except Exception:
        pass

    try:
        member = await client.get_chat_member(chat_id=target_chat, user_id=user_id)
        if member.status in [
            enums.ChatMemberStatus.MEMBER,
            enums.ChatMemberStatus.ADMINISTRATOR,
            enums.ChatMemberStatus.OWNER
        ]:
            return True, "", ""
    except Exception as e:
        err_str = str(e).lower()
        if "user_not_participant" in err_str or "chat_admin_required" in err_str or "peer_id_invalid" in err_str:
            pass
        else:
            logger.warning(f"FSub check error for {user_id} on {target_chat}: {e}")

    # Not joined - get invite link
    invite_link = cfg.get("invite_link")
    if not invite_link:
        if isinstance(target_chat, str) and not target_chat.startswith("-"):
            clean_user = target_chat.lstrip("@")
            invite_link = f"https://t.me/{clean_user}"
        else:
            try:
                chat = await client.get_chat(target_chat)
                invite_link = chat.invite_link or (f"https://t.me/{chat.username}" if chat.username else "")
            except Exception:
                invite_link = "https://t.me/sivamXpruff"

    return False, invite_link or "https://t.me/sivamXpruff", "Official Updates Channel"

def build_fsub_card(invite_link: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("Must Join Channel Required")
    t_desc = font("To access and use this Heroku Cloud Bot, you must be a member of our official updates channel.")
    t_step = font("Please click the button below to join, then tap 'Try Again' to continue:")

    text = format_multi_bq(
        bq(f"<b>📢 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>\n\n👉 <i>{t_step}</i>")
    )
    buttons = [
        [cbtn("📢 Join Updates Channel", url=invite_link, style="primary", raw_text=True)],
        [cbtn("🔄 Try Again / Refresh", "fsub_retry", style="success", raw_text=True)]
    ]
    return text, ikb(buttons)
