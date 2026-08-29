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
from pyrogram import Client, filters, types
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

def generate_totp(secret: str, digits: int = 6, interval: int = 30) -> tuple[str, int]:
    clean_secret = secret.replace(" ", "").upper().strip()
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

def build_2fa_card(secret: str) -> tuple[str, types.InlineKeyboardMarkup]:
    try:
        otp, rem_seconds = generate_totp(secret)
    except Exception as e:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Invalid 2FA Secret Key!')}</b>"),
            bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(e))}</code>\n\n<i>{font('Ensure you provide a valid Base32 secret key (e.g. JBSWY3DPEHPK3PXP).')}</i>")
        )
        return text, ikb([[cbtn("Back", "twofa_prompt", style="danger")]])

    t_title = font("2FA Authenticator OTP Generator")
    t_otp = font("2FA Verification Code:")
    t_valid = font("Validity:")
    t_sec = font("Secret Key:")
    t_guide = font("Tap the copy button below to copy your 6-digit authentication code directly to your clipboard!")

    # Format OTP with spaced visual display (e.g. 729 401)
    spaced_otp = f"{otp[:3]} {otp[3:]}"

    text = format_multi_bq(
        bq(f"<b>🔐 {t_title}</b>"),
        bq(
            f"🔑 <b>{t_otp}</b> <code>{spaced_otp}</code>\n"
            f"⏳ <b>{t_valid}</b> <code>{rem_seconds}s Remaining</code>\n"
            f"🛡️ <b>{t_sec}</b> <code>{html.escape(secret)}</code>"
        ),
        bq(f"💡 <i>{t_guide}</i>")
    )

    clean_sec = secret.replace(" ", "")

    buttons = [
        [
            cbtn(f"📋 Copy {otp}", copy_text=otp, style="success", raw_text=True),
            cbtn("🔄 Refresh OTP", f"twofa_ref:{clean_sec}", style="primary")
        ],
        [
            cbtn("🔙 Generate Another", "twofa_prompt", style="default"),
            cbtn("🏠 Main Dashboard", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["2fa", "totp", "otp"]) & filters.private)
async def twofa_cmd(client: Client, message: types.Message):
    if len(message.command) < 2:
        text = format_multi_bq(
            bq(f"<b>🔐 {font('2FA Live OTP Generator')}</b>"),
            bq(
                f"👉 <b>{font('Usage:')}</b>\n"
                f"<code>/2fa &lt;2fa_secret_key&gt;</code>\n\n"
                f"<i>Example:</i>\n"
                f"<code>/2fa JBSWY3DPEHPK3PXP</code>"
            ),
            bq(f"💡 <i>{font('Compatible with Google Authenticator, Heroku 2FA, GitHub, and Instagram.')}</i>")
        )
        return await message.reply(text, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    secret = " ".join(message.command[1:]).strip()
    text, markup = build_2fa_card(secret)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_prompt$"))
async def cb_twofa_prompt(client: Client, cq: types.CallbackQuery):
    text = format_multi_bq(
        bq(f"<b>🔐 {font('2FA Authenticator Generator')}</b>"),
        bq(
            f"👉 <b>{font('Send command to generate live 6-digit OTP code:')}</b>\n"
            f"<code>/2fa &lt;your_2fa_secret_key&gt;</code>\n\n"
            f"<i>Example:</i> <code>/2fa JBSWY3DPEHPK3PXP</code>"
        ),
        bq(f"🔒 <i>{font('Generated instantly on-the-fly according to RFC 6238 TOTP standards.')}</i>")
    )
    buttons = [
        [cbtn("🔙 Back to Settings", "settings_main", style="primary")],
        [cbtn("🏠 Main Dashboard", "dashboard_main", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_ref:(.+)$"))
async def cb_twofa_refresh(client: Client, cq: types.CallbackQuery):
    secret = cq.matches[0].group(1)
    text, markup = build_2fa_card(secret)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
        await cq.answer("🔄 2FA OTP Refreshed!")
    except Exception:
        await cq.answer("⏳ OTP is already up to date!")
