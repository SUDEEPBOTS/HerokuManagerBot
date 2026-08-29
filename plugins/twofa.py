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
import io
import secrets
import urllib.parse
from pyrogram import Client, filters, types, errors
from mongo.twofa import get_saved_2fa_keys, save_2fa_key, delete_saved_2fa_key
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

try:
    import PIL.Image
    from pyzbar.pyzbar import decode as decode_qr
    QR_SUPPORTED = True
except Exception:
    QR_SUPPORTED = False

try:
    import qrcode
    QR_GEN_SUPPORTED = True
except Exception:
    QR_GEN_SUPPORTED = False

_ACTIVE_2FA_TASKS = {}
_USER_2FA_STATE = {}
_USER_2FA_SAVE_PENDING = {}

def extract_secret_from_text(raw_text: str) -> str:
    if "otpauth://" in raw_text:
        try:
            parsed = urllib.parse.urlparse(raw_text)
            params = urllib.parse.parse_qs(parsed.query)
            if "secret" in params:
                return params["secret"][0].strip().upper()
        except Exception:
            pass
    m = re.search(r'([A-Za-z2-7]{8,64})', raw_text)
    if m:
        return m.group(1).upper()
    return raw_text.strip().upper()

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

def build_2fa_mode_menu(saved_count: int = 0) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("2FA Authenticator & TOTP Suite")
    t_desc = font("Generate live 6-digit TOTP verification codes on-the-fly according to RFC 6238 standards with automatic 30s auto-rotation:")

    text = format_multi_bq(
        bq(f"<b>🔐 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(f"👉 <i>{font('Select an option below to generate or manage your 2FA security codes:')}</i>")
    )

    vault_label = f"🗄️ {font('My Saved Keys')} ({saved_count})" if saved_count > 0 else f"🗄️ {font('Saved Keys Vault')}"

    buttons = [
        [
            cbtn(f"✍️ {font('Enter Key Manually')}", "twofa_mode_manual", style="primary", raw_text=True),
            cbtn(f"📷 {font('Scan QR Code Image')}", "twofa_mode_qr", style="success", raw_text=True)
        ],
        [
            cbtn(vault_label, "twofa_vault_menu", style="primary", raw_text=True),
            cbtn(f"🎲 {font('Generate New Key')}", "twofa_gen_new", style="primary", raw_text=True)
        ],
        [
            cbtn(f"📖 {font('Heroku 2FA Guide')}", "twofa_guide", style="default", raw_text=True),
            cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

def build_2fa_card(secret: str, issuer: str = "") -> tuple[str, types.InlineKeyboardMarkup, str]:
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
    t_guide = font("Code and copy button auto-update every 30s. Tap the button below to copy code!")

    spaced_otp = f"{otp[:3]} {otp[3:]}"
    clean_sec = re.sub(r'[^A-Za-z2-7]', '', secret).upper()

    sec_display = f"{clean_sec[:4]}...{clean_sec[-4:]}" if len(clean_sec) > 12 else clean_sec
    header_extra = f" ({html.escape(issuer)})" if issuer else ""

    # Visual Progress Bar (10 segments)
    bar_len = 10
    filled = int(round(bar_len * (rem_seconds / 30)))
    progress_bar = "🟩" * filled + "⬜" * (bar_len - filled)

    text = format_multi_bq(
        bq(f"<b>🔐 {t_title}{header_extra}</b>"),
        bq(
            f"🔑 <b>{t_otp}</b> <code>{spaced_otp}</code>\n"
            f"⏳ <b>{t_valid}</b> <code>{rem_seconds}s Remaining</code>\n"
            f"📊 {progress_bar}\n"
            f"🛡️ <b>{t_sec}</b> <code>{html.escape(sec_display)}</code>"
        ),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons = [
        [
            cbtn(f"📋 Copy {otp}", copy_text=otp, style="success", raw_text=True),
            cbtn(f"🔄 {font('Sync Code')}", f"twofa_ref:{clean_sec}", style="primary", raw_text=True)
        ],
        [
            cbtn(f"💾 {font('Save to Vault')}", f"twofa_save_prompt:{clean_sec}", style="primary", raw_text=True),
            cbtn(f"🖼️ {font('Get QR Image')}", f"twofa_get_qr:{clean_sec}", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🔙 {font('2FA Menu')}", "twofa_prompt", style="default", raw_text=True),
            cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons), otp

async def build_2fa_vault_view(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    saved = await get_saved_2fa_keys(user_id)
    t_title = font("My Saved 2FA Security Vault")

    if not saved:
        text = format_multi_bq(
            bq(f"<b>🗄️ {t_title}</b>"),
            bq(f"⚠️ <i>{font('You have not saved any 2FA accounts yet!')}</i>\n\n💡 <i>{font('When you scan or enter a 2FA key, click Save to Vault to keep it bookmark for 1-click OTPs anytime.')}</i>")
        )
        buttons = [
            [cbtn(f"➕ {font('Add 2FA Key')}", "twofa_mode_manual", style="success", raw_text=True)],
            [cbtn(f"🔙 {font('Back to 2FA Menu')}", "twofa_prompt", style="danger", raw_text=True)]
        ]
        return text, ikb(buttons)

    text = format_multi_bq(
        bq(f"<b>🗄️ {t_title}</b>"),
        bq(f"📊 <b>{font('Saved Accounts:')}</b> <code>{len(saved)}</code>\n\n👉 <i>{font('Tap any account below to instantly fetch its live 6-digit OTP:')}</i>")
    )

    rows = []
    for item in saved:
        label = item.get("label", "Account")
        sec = item.get("secret", "")
        clean_sec = re.sub(r'[^A-Za-z2-7]', '', sec).upper()
        rows.append([
            cbtn(f"🔑 {label}", f"twofa_view_saved:{clean_sec}", style="primary", raw_text=True),
            cbtn("🗑️", f"twofa_del_saved:{label}", style="danger", raw_text=True)
        ])

    rows.append([
        cbtn(f"➕ {font('Add New Key')}", "twofa_mode_manual", style="success", raw_text=True),
        cbtn(f"🔙 {font('Back to 2FA Menu')}", "twofa_prompt", style="default", raw_text=True)
    ])
    return text, ikb(rows)

async def _auto_refresh_2fa_loop(client: Client, chat_id: int, message_id: int, secret: str):
    task_key = f"{chat_id}:{message_id}"
    try:
        for _ in range(6):
            now = int(time.time())
            sleep_duration = 30 - (now % 30)
            await asyncio.sleep(sleep_duration + 0.2)

            text, markup, _ = build_2fa_card(secret)
            try:
                await client.edit_message_text(
                    chat_id=chat_id,
                    message_id=message_id,
                    text=text,
                    reply_markup=markup,
                    link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                )
            except errors.MessageNotModified:
                pass
            except Exception:
                break
    finally:
        _ACTIVE_2FA_TASKS.pop(task_key, None)

# ═════════════════════════════════════════════════════════════════════
# HANDLERS (GROUP=-1 TOP PRIORITY)
# ═════════════════════════════════════════════════════════════════════
@Client.on_callback_query(filters.regex(r"^twofa_prompt$"), group=-1)
async def cb_twofa_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    saved = await get_saved_2fa_keys(user_id)
    await cq.answer()
    text, markup = build_2fa_mode_menu(len(saved))
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^twofa_mode_manual$"), group=-1)
async def cb_twofa_mode_manual(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_2FA_STATE[user_id] = "awaiting_manual"
    await cq.answer()

    text = format_multi_bq(
        bq(f"<b>✍️ {font('Enter 2FA Secret Key')}</b>"),
        bq(
            f"👉 <b>{font('Please send your Base32 secret key in this chat now:')}</b>\n\n"
            f"<i>Example:</i>\n"
            f"<code>JBSWY3DPEHPK3PXP</code>\n\n"
            f"<i>{font('Or use command:')}</i> <code>/2fa &lt;secret_key&gt;</code>"
        ),
        bq(f"🔒 <i>{font('Your OTP will be generated instantly with a 1-tap copy button.')}</i>")
    )
    buttons = [[cbtn(f"🔙 {font('Back')}", "twofa_prompt", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_mode_qr$"), group=-1)
async def cb_twofa_mode_qr(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_2FA_STATE[user_id] = "awaiting_qr"
    await cq.answer()

    text = format_multi_bq(
        bq(f"<b>📷 {font('Scan 2FA QR Code Image')}</b>"),
        bq(
            f"👉 <b>{font('Please send / upload a photo or screenshot of the QR Code in this chat now:')}</b>\n\n"
            f"📸 <i>{font('The bot will automatically scan the QR code, extract the secret key, and generate your live OTP instantly!')}</i>"
        ),
        bq(f"🔒 <i>{font('Supports Google Authenticator, Heroku, GitHub, AWS QR codes.')}</i>")
    )
    buttons = [[cbtn(f"🔙 {font('Back')}", "twofa_prompt", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_vault_menu$"), group=-1)
async def cb_twofa_vault(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    await cq.answer()
    text, markup = await build_2fa_vault_view(user_id)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^twofa_view_saved:(.+)$"), group=-1)
async def cb_twofa_view_saved(client: Client, cq: types.CallbackQuery):
    secret = cq.matches[0].group(1)
    text, markup, _ = build_2fa_card(secret)
    await cq.answer("🔑 Loading Saved 2FA Key...")
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^twofa_del_saved:(.+)$"), group=-1)
async def cb_twofa_del_saved(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    label = cq.matches[0].group(1)
    await delete_saved_2fa_key(user_id, label)
    await cq.answer(f"🗑️ Removed '{label}' from Vault!", show_alert=True)
    text, markup = await build_2fa_vault_view(user_id)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^twofa_save_prompt:(.+)$"), group=-1)
async def cb_twofa_save_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    secret = cq.matches[0].group(1)
    _USER_2FA_SAVE_PENDING[user_id] = secret
    _USER_2FA_STATE[user_id] = "awaiting_label"
    await cq.answer()

    text = format_multi_bq(
        bq(f"<b>💾 {font('Save 2FA Key to Vault')}</b>"),
        bq(
            f"👉 <b>{font('Send a nickname or account label for this key in this chat:')}</b>\n\n"
            f"<i>Examples:</i>\n"
            f"• <code>Heroku Personal</code>\n"
            f"• <code>Work GitHub</code>\n"
            f"• <code>Cloudflare Main</code>"
        )
    )
    buttons = [[cbtn(f"🔙 {font('Cancel')}", f"twofa_ref:{secret}", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_gen_new$"), group=-1)
async def cb_twofa_gen_new(client: Client, cq: types.CallbackQuery):
    await cq.answer("🎲 Generating fresh 2FA Key...")
    raw_b32_alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
    new_secret = "".join(secrets.choice(raw_b32_alphabet) for _ in range(16))
    text, markup, _ = build_2fa_card(new_secret, issuer="Generated")
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^twofa_guide$"), group=-1)
async def cb_twofa_guide(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    t_title = font("Heroku 2FA Setup Walkthrough")
    text = format_multi_bq(
        bq(f"<b>📖 {t_title}</b>"),
        bq(
            f"1️⃣ <b>{font('Open Heroku Account Settings:')}</b>\n"
            f"Go to <a href='https://dashboard.heroku.com/account'>https://dashboard.heroku.com/account</a>\n\n"
            f"2️⃣ <b>{font('Enable Multi-Factor Authentication:')}</b>\n"
            f"Scroll down to <i>Two-Factor Authentication</i> and click <b>Manage 2FA</b> ➡️ <b>Enable 2FA</b>.\n\n"
            f"3️⃣ <b>{font('Scan QR Code with HerokuBot:')}</b>\n"
            f"Take a screenshot of the QR Code shown on Heroku, and send the photo here in this chat!\n\n"
            f"4️⃣ <b>{font('Copy & Confirm OTP:')}</b>\n"
            f"The bot generates your 6-digit code. Tap the copy button, paste it into Heroku, and your account is secured!"
        ),
        bq(f"💡 <i>{font('You can also save the key in your Bot Vault for 1-click access anytime!')}</i>")
    )
    buttons = [
        [cbtn(f"📷 {font('Scan Heroku QR Code Now')}", "twofa_mode_qr", style="success", raw_text=True)],
        [cbtn(f"🔙 {font('Back to 2FA Menu')}", "twofa_prompt", style="default", raw_text=True)]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^twofa_get_qr:(.+)$"), group=-1)
async def cb_twofa_get_qr(client: Client, cq: types.CallbackQuery):
    secret = cq.matches[0].group(1)
    if not QR_GEN_SUPPORTED:
        return await cq.answer("⚠️ QR Generation not supported on this server.", show_alert=True)

    await cq.answer("🖼️ Generating QR Code image...")
    otpauth_uri = f"otpauth://totp/HerokuBot:User?secret={secret}&issuer=HerokuBot"

    img = qrcode.make(otpauth_uri)
    bio = io.BytesIO()
    bio.name = f"2FA_QR_{secret[:6]}.png"
    img.save(bio, "PNG")
    bio.seek(0)

    await client.send_photo(
        chat_id=cq.message.chat.id,
        photo=bio,
        caption=format_multi_bq(
            bq(f"<b>🖼️ {font('2FA QR Code Image')}</b>"),
            bq(
                f"🛡️ <b>Secret:</b> <code>{secret}</code>\n"
                f"🔗 <b>URI:</b> <code>{otpauth_uri}</code>"
            )
        )
    )

@Client.on_callback_query(filters.regex(r"^twofa_ref:(.+)$"), group=-1)
async def cb_twofa_refresh(client: Client, cq: types.CallbackQuery):
    secret = cq.matches[0].group(1)
    text, markup, _ = build_2fa_card(secret)
    await cq.answer("🔄 2FA Code Synced!")
    try:
        await cq.message.edit_text(
            text=text,
            reply_markup=markup,
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )
    except errors.MessageNotModified:
        pass

@Client.on_message(filters.command(["2fa", "totp", "otp"]) & filters.private, group=-1)
async def twofa_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 2:
        saved = await get_saved_2fa_keys(user_id)
        text, markup = build_2fa_mode_menu(len(saved))
        return await client.send_message(
            chat_id=message.chat.id,
            text=text,
            reply_markup=markup,
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    secret = extract_secret_from_text(message.command[1])
    text, markup, _ = build_2fa_card(secret)
    msg = await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    task_key = f"{msg.chat.id}:{msg.id}"
    old_task = _ACTIVE_2FA_TASKS.get(task_key)
    if old_task and not old_task.done():
        old_task.cancel()
    _ACTIVE_2FA_TASKS[task_key] = asyncio.create_task(
        _auto_refresh_2fa_loop(client, msg.chat.id, msg.id, secret)
    )

# ═════════════════════════════════════════════════════════════════════
# QR CODE SCANNER LISTENER (PHOTOS & DOCUMENT IMAGES)
# ═════════════════════════════════════════════════════════════════════
@Client.on_message((filters.photo | filters.document) & filters.private, group=-1)
async def qr_code_image_listener(client: Client, message: types.Message):
    user_id = message.from_user.id
    is_awaiting_qr = (_USER_2FA_STATE.get(user_id) == "awaiting_qr")

    if not QR_SUPPORTED:
        if is_awaiting_qr:
            _USER_2FA_STATE.pop(user_id, None)
            return await client.send_message(
                chat_id=message.chat.id,
                text="⚠️ QR Decoder is not available. Please send the text secret key instead."
            )
        message.continue_propagation()
        return

    is_image = False
    if message.photo:
        is_image = True
    elif message.document and message.document.mime_type and message.document.mime_type.startswith("image/"):
        is_image = True

    if not is_image and not is_awaiting_qr:
        message.continue_propagation()
        return

    try:
        _USER_2FA_STATE.pop(user_id, None)
        status_msg = await client.send_message(
            chat_id=message.chat.id,
            text=format_multi_bq(bq(f"⚡ <i>{font('Scanning image for 2FA QR Code...')}</i>"))
        )

        file_bytes = await client.download_media(message, in_memory=True)
        img = PIL.Image.open(io.BytesIO(file_bytes.getbuffer()))
        decoded_objs = decode_qr(img)

        if not decoded_objs:
            return await status_msg.edit_text(
                format_multi_bq(
                    bq(f"<b>{config.P_CROSS} {font('No QR Code Detected!')}</b>"),
                    bq(f"⚠️ <i>{font('Could not find a valid 2FA QR code in this image. Please send a clearer screenshot or enter the key manually.')}</i>")
                ),
                reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "twofa_prompt", style="danger", raw_text=True)]])
            )

        raw_qr_data = decoded_objs[0].data.decode("utf-8")
        secret = extract_secret_from_text(raw_qr_data)

        issuer = ""
        if "otpauth://" in raw_qr_data:
            try:
                parsed = urllib.parse.urlparse(raw_qr_data)
                params = urllib.parse.parse_qs(parsed.query)
                issuer = params.get("issuer", [""])[0] or parsed.path.strip("/").split(":")[-1]
            except Exception:
                pass

        text, markup, _ = build_2fa_card(secret, issuer=issuer)
        await status_msg.edit_text(
            text=text,
            reply_markup=markup,
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

        task_key = f"{status_msg.chat.id}:{status_msg.id}"
        old_task = _ACTIVE_2FA_TASKS.get(task_key)
        if old_task and not old_task.done():
            old_task.cancel()
        _ACTIVE_2FA_TASKS[task_key] = asyncio.create_task(
            _auto_refresh_2fa_loop(client, status_msg.chat.id, status_msg.id, secret)
        )

    except Exception as e:
        if is_awaiting_qr:
            await client.send_message(
                chat_id=message.chat.id,
                text=f"⚠️ Error reading image: <code>{html.escape(str(e))}</code>"
            )
        else:
            message.continue_propagation()

# ═════════════════════════════════════════════════════════════════════
# RAW BASE32 TEXT & VAULT LABEL LISTENER
# ═════════════════════════════════════════════════════════════════════
@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo", "stats", "cmds", "commands"]), group=-1)
async def catch_raw_2fa_input(client: Client, message: types.Message):
    user_id = message.from_user.id
    raw_text = message.text.strip()

    # Handle Vault Label input
    if _USER_2FA_STATE.get(user_id) == "awaiting_label":
        secret = _USER_2FA_SAVE_PENDING.pop(user_id, "")
        _USER_2FA_STATE.pop(user_id, None)
        if secret:
            label = raw_text[:30]
            await save_2fa_key(user_id, label, secret)
            await message.reply(
                format_multi_bq(
                    bq(f"<b>{config.P_CHECK} {font('Saved to 2FA Vault!')}</b>"),
                    bq(f"🏷️ <b>Label:</b> <code>{label}</code>\n🔑 <b>Key:</b> <code>{secret[:4]}...{secret[-4:]}</code>")
                ),
                reply_markup=ikb([
                    [cbtn(f"🗄️ {font('Open 2FA Vault')}", "twofa_vault_menu", style="primary", raw_text=True)],
                    [cbtn(f"🔙 {font('Back to 2FA Menu')}", "twofa_prompt", style="default", raw_text=True)]
                ])
            )
            return

    is_waiting_2fa = (_USER_2FA_STATE.get(user_id) == "awaiting_manual")
    clean_candidate = re.sub(r'[^A-Za-z2-7]', '', raw_text).upper()

    if is_waiting_2fa or (len(clean_candidate) in (16, 26, 32, 52, 64) and not raw_text.startswith("HRKU-") and not raw_text.startswith("https://") and " " not in raw_text):
        _USER_2FA_STATE.pop(user_id, None)
        try:
            secret = extract_secret_from_text(raw_text)
            text, markup, _ = build_2fa_card(secret)
            msg = await client.send_message(
                chat_id=message.chat.id,
                text=text,
                reply_markup=markup,
                link_preview_options=types.LinkPreviewOptions(is_disabled=True)
            )

            task_key = f"{msg.chat.id}:{msg.id}"
            old_task = _ACTIVE_2FA_TASKS.get(task_key)
            if old_task and not old_task.done():
                old_task.cancel()
            _ACTIVE_2FA_TASKS[task_key] = asyncio.create_task(
                _auto_refresh_2fa_loop(client, msg.chat.id, msg.id, secret)
            )
            return
        except Exception:
            pass

    message.continue_propagation()
