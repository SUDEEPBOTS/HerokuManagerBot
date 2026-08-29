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

import hmac
import hashlib
import time
import struct
import base64
import html
import asyncio
import re
from pyrogram import Client, filters, types, errors
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

_ACTIVE_2FA_TASKS = {}
_USER_2FA_STATE = {}

def generate_totp(secret: str, digits: int = 6, interval: int = 30) -> tuple[str, int]:
    clean_secret = re.sub(r'[^A-Za-z2-7]', '', secret).upper()
    if not clean_secret:
        raise ValueError("Secret key contains no valid Base32 characters (A-Z, 2-7).")

    missing_padding = len(clean_secret) % 8
    if missing_padding:
        clean_secret += "=" * (8 - missing_padding)
    
    key = base64.b32decode(clean_secret, casefold=True)
    now = int(time.time())
    counter = now // interval
    remaining_seconds = interval - (now % interval)

    msg = struct.pack(">Q", counter)
    h = hmac.new(key, msg, hashlib.sha1).digest()
    offset = h[-1] & 0x0F
    code = struct.unpack(">I", h[offset:offset + 4])[0] & 0x7FFFFFFF
    otp = str(code % (10 ** digits)).zfill(digits)
    return otp, remaining_seconds

def build_2fa_card(secret: str) -> tuple[str, types.InlineKeyboardMarkup, str]:
    try:
        otp, rem_seconds = generate_totp(secret)
    except Exception as e:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Invalid 2FA Secret Key!')}</b>"),
            bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(e))}</code>\n\n<i>{font('Ensure you provide a valid Base32 secret key (e.g. JBSWY3DPEHPK3PXP).')}</i>")
        )
        return text, ikb([[cbtn("Back", "twofa_prompt", style="danger")]]), ""

    t_title = font("2FA Authenticator (Live Auto-Sync)")
    t_otp = font("Live 2FA Code:")
    t_valid = font("Expires In:")
    t_sec = font("Secret Key:")
    t_guide = font("Code and copy button auto-update when the 30-second cycle completes. Tap the button below to copy code!")

    spaced_otp = f"{otp[:3]} {otp[3:]}"

    text = format_multi_bq(
        bq(f"<b>🔐 {t_title}</b>"),
        bq(
            f"🔑 <b>{t_otp}</b> <code>{spaced_otp}</code>\n"
            f"⏳ <b>{t_valid}</b> <code>{rem_seconds}s Remaining (Auto-Rotates)</code>\n"
            f"🛡️ <b>{t_sec}</b> <code>{html.escape(secret)}</code>"
        ),
        bq(f"💡 <i>{t_guide}</i>")
    )

    clean_sec = re.sub(r'[^A-Za-z2-7]', '', secret).upper()

    buttons = [
        [
            cbtn(f"📋 Copy {otp}", copy_text=otp, style="success", raw_text=True),
            cbtn("🔄 Sync Code", f"twofa_ref:{clean_sec}", style="primary")
        ],
        [
            cbtn("🔙 Generate Another", "twofa_prompt", style="default"),
            cbtn("🏠 Main Dashboard", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons), otp

async def _auto_refresh_2fa_loop(client: Client, chat_id: int, message_id: int, secret: str):
    task_key = f"{chat_id}:{message_id}"
    try:
        for _ in range(6):
            now = int(time.time())
            sleep_duration = 30 - (now % 30)
            await asyncio.sleep(sleep_duration + 0.2)

            if _ACTIVE_2FA_TASKS.get(task_key) != asyncio.current_task():
                break

            text, markup, current_otp = build_2fa_card(secret)
            if not current_otp:
                break

            try:
                await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=text,
                    reply_markup=markup,
                    link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                )
            except errors.FloodWait as f_err:
                await asyncio.sleep(f_err.value)
            except errors.MessageNotModified:
                pass
            except Exception:
                break
    except Exception:
        pass
    finally:
        _ACTIVE_2FA_TASKS.pop(task_key, None)

@Client.on_message(filters.command(["2fa", "totp", "otp"]) & filters.private)
async def twofa_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    _USER_2FA_STATE.pop(user_id, None)

    if len(message.command) < 2:
        _USER_2FA_STATE[user_id] = True
        text = format_multi_bq(
            bq(f"<b>🔐 {font('2FA Live OTP Generator')}</b>"),
            bq(
                f"👉 <b>{font('Send your 2FA Secret Key directly in this chat now:')}</b>\n\n"
                f"<i>Example:</i> <code>JBSWY3DPEHPK3PXP</code>\n"
                f"<i>Or with command:</i> <code>/2fa JBSWY3DPEHPK3PXP</code>"
            ),
            bq(f"💡 <i>{font('Compatible with Google Authenticator, Heroku 2FA, GitHub, and Instagram.')}</i>")
        )
        return await message.reply(text, reply_markup=ikb([[cbtn("Cancel", "dashboard_main", style="danger")]]), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    secret = " ".join(message.command[1:]).strip()
    text, markup, otp = build_2fa_card(secret)
    sent_msg = await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    if otp:
        task_key = f"{sent_msg.chat.id}:{sent_msg.id}"
        task = asyncio.create_task(_auto_refresh_2fa_loop(client, sent_msg.chat.id, sent_msg.id, secret))
        _ACTIVE_2FA_TASKS[task_key] = task

@Client.on_callback_query(filters.regex(r"^twofa_prompt$"))
async def cb_twofa_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_2FA_STATE[user_id] = True

    text = format_multi_bq(
        bq(f"<b>🔐 {font('2FA Authenticator Generator')}</b>"),
        bq(
            f"👉 <b>{font('Please send your 2FA Secret Key now in this chat:')}</b>\n\n"
            f"<i>Example:</i> <code>JBSWY3DPEHPK3PXP</code>\n"
            f"<i>Or use:</i> <code>/2fa &lt;secret&gt;</code>"
        ),
        bq(f"🔒 <i>{font('Generated instantly on-the-fly according to RFC 6238 TOTP standards with automatic 30s auto-rotation.')}</i>")
    )
    buttons = [
        [cbtn("🔙 Back to Settings", "settings_main", style="primary")],
        [cbtn("🏠 Main Dashboard", "dashboard_main", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.private & filters.text & ~filters.command(["start", "help", "apps", "settings", "admin", "broadcast", "2fa", "totp", "otp", "vars", "logs", "scale", "restart", "deploy"]))
async def catch_raw_2fa_input(client: Client, message: types.Message):
    user_id = message.from_user.id
    text_content = message.text.strip()

    # If user was in 2FA prompt mode OR sent a raw Base32 secret string (12 to 128 chars of A-Z, 2-7, spaces)
    is_state_waiting = _USER_2FA_STATE.get(user_id, False)
    clean_candidate = re.sub(r'[\s=-]', '', text_content).upper()
    is_base32_like = bool(re.fullmatch(r'^[A-Z2-7]{12,128}$', clean_candidate))

    if is_state_waiting or is_base32_like:
        _USER_2FA_STATE.pop(user_id, None)
        text, markup, otp = build_2fa_card(text_content)
        sent_msg = await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
        if otp:
            task_key = f"{sent_msg.chat.id}:{sent_msg.id}"
            task = asyncio.create_task(_auto_refresh_2fa_loop(client, sent_msg.chat.id, sent_msg.id, text_content))
            _ACTIVE_2FA_TASKS[task_key] = task

@Client.on_callback_query(filters.regex(r"^twofa_ref:(.+)$"))
async def cb_twofa_refresh(client: Client, cq: types.CallbackQuery):
    secret = cq.matches[0].group(1)
    text, markup, otp = build_2fa_card(secret)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
        await cq.answer("🔄 2FA OTP Synced!")
    except Exception:
        await cq.answer("⏳ OTP is currently in sync!")

    if otp:
        task_key = f"{cq.message.chat.id}:{cq.message.id}"
        task = asyncio.create_task(_auto_refresh_2fa_loop(client, cq.message.chat.id, cq.message.id, secret))
        _ACTIVE_2FA_TASKS[task_key] = task
