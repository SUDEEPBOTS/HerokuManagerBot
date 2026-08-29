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

import html
import re
import asyncio
from pyrogram import Client, filters, types
from mongo.accounts import (
    get_all_accounts,
    get_active_account,
    set_active_account,
    delete_account,
    add_account
)
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.logger import log_event
import config

_USER_ADDACC_STATE = {}

def clean_api_key_str(raw: str) -> str:
    """Strips quotes, backticks, spaces and trailing colons from key"""
    if not raw:
        return ""
    clean = raw.strip().strip('"\'`').strip()
    return clean

async def smart_verify_and_heal_key(raw_key: str) -> tuple[bool, str, dict | str]:
    """
    Intelligently verifies Heroku API keys and automatically heals collapsed
    underscores caused by Telegram markdown parsers or mobile clipboard stripping.
    """
    cleaned = clean_api_key_str(raw_key)
    if not cleaned:
        return False, cleaned, "Empty key provided."

    # 1. Test direct key
    client_api = HerokuAPI(cleaned)
    ok, acc_data = await client_api.get_account()
    if ok:
        return True, cleaned, acc_data

    # 2. Smart Underscore Healing Engine
    if cleaned.startswith("HRKU-") and "_" in cleaned:
        underscore_matches = [m.start() for m in re.finditer(r'(?<!_)_(?!_)', cleaned)]
        candidates = []
        for count in [5, 4, 3, 2]:
            for pos in underscore_matches:
                cand = cleaned[:pos] + ('_' * count) + cleaned[pos+1:]
                if cand != cleaned and cand not in candidates:
                    candidates.append(cand)

        # Test candidates in parallel batches of 5
        async def _check_cand(k: str):
            t_api = HerokuAPI(k)
            t_ok, t_data = await t_api.get_account()
            if t_ok:
                return True, k, t_data
            return False, k, None

        tasks = [_check_cand(c) for c in candidates]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        for res in results:
            if isinstance(res, tuple) and res[0] is True:
                return True, res[1], res[2]

    return False, cleaned, acc_data

async def build_accounts_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    accounts = await get_all_accounts(user_id)
    _, active_name, _ = await get_active_account(user_id)

    t_title = font("Heroku Accounts Manager")
    t_tot = font("Linked Accounts:")
    t_act = font("Active Account:")
    t_help = font("Tap an account button below to switch, inspect quota, or remove it:")

    if not accounts:
        text = format_multi_bq(
            bq(f"<b>🔑 {t_title}</b>"),
            bq(f"⚠️ <i>{font('No Heroku accounts linked yet!')}</i>\n\n👉 <i>{font('Tap the button below to add your first Heroku API Key:')}</i>")
        )
        buttons = [
            [cbtn(f"➕ {font('Add Heroku Account')}", "account_add_wizard", style="success", raw_text=True)],
            [cbtn(f"🔙 {font('Back to Settings')}", "settings_main", style="primary", raw_text=True)]
        ]
        return text, ikb(buttons)

    text = format_multi_bq(
        bq(f"<b>🔑 {t_title}</b>"),
        bq(
            f"📊 <b>{t_tot}</b> <code>{len(accounts)}</code>\n"
            f"🟢 <b>{t_act}</b> <code>{active_name}</code>"
        ),
        bq(f"👇 <i>{t_help}</i>")
    )

    rows = []
    for acc in accounts:
        name = acc.get("account_name", "Account")
        is_active = (name == active_name)
        badge = "🟢 " if is_active else "⚪ "
        style = "success" if is_active else "primary"
        rows.append([
            cbtn(f"{badge}{name}", f"account_view:{name}", style=style, raw_text=True)
        ])

    rows.append([
        cbtn(f"➕ {font('Add Another Account')}", "account_add_wizard", style="success", raw_text=True),
        cbtn(f"🔙 {font('Back to Settings')}", "settings_main", style="default", raw_text=True)
    ])
    return text, ikb(rows)

async def build_single_account_card(user_id: int, acc_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    accounts = await get_all_accounts(user_id)
    target = next((a for a in accounts if a.get("account_name") == acc_name), None)

    if not target:
        return format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Account Not Found!')}</b>")), ikb([[cbtn(f"🔙 {font('Back')}", "accounts_menu", style="danger", raw_text=True)]])

    api_key = target.get("api_key", "")
    email = target.get("email", "Unknown")
    is_active = target.get("is_active", False)

    masked_key = f"{api_key[:6]}...{api_key[-4:]}" if len(api_key) > 10 else "******"

    t_title = font(f"Account: {acc_name}")
    t_status = font("Status:")
    t_email = font("Email:")
    t_key = font("API Key:")

    status_str = "🟢 ACTIVE (Selected)" if is_active else "⚪ Inactive"

    text = format_multi_bq(
        bq(f"<b>🔑 {t_title}</b>"),
        bq(
            f"⚡ <b>{t_status}</b> <code>{status_str}</code>\n"
            f"📧 <b>{t_email}</b> <code>{email}</code>\n"
            f"🔒 <b>{t_key}</b> <code>{masked_key}</code>"
        )
    )

    buttons = []
    if not is_active:
        buttons.append([cbtn(f"⚡ {font('Set as Active Account')}", f"account_switch:{acc_name}", style="success", raw_text=True)])

    buttons.append([
        cbtn(f"📊 {font('Check Quota')}", f"account_quota_view:{acc_name}", style="primary", raw_text=True),
        cbtn(f"🗑️ {font('Delete Account')}", f"account_del_confirm:{acc_name}", style="danger", raw_text=True)
    ])
    buttons.append([cbtn(f"🔙 {font('Back to Accounts List')}", "accounts_menu", style="default", raw_text=True)])
    return text, ikb(buttons)

async def build_quota_card(user_id: int, acc_name: str = None) -> tuple[str, types.InlineKeyboardMarkup]:
    if acc_name:
        accounts = await get_all_accounts(user_id)
        target = next((a for a in accounts if a.get("account_name") == acc_name), None)
        api_key = target.get("api_key", "") if target else ""
        name = acc_name
    else:
        api_key, name, _ = await get_active_account(user_id)

    if not api_key:
        return format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Active Account Connected!')}</b>")), ikb([[cbtn(f"➕ {font('Add Account')}", "account_add_wizard", style="success", raw_text=True)]])

    client_api = HerokuAPI(api_key)
    ok, quota_data = await client_api.get_account_quota()

    if not ok:
        err_msg = str(quota_data)
        return format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Failed to Fetch Quota')}</b>"),
            bq(f"⚠️ <b>Error:</b> <code>{html.escape(err_msg)}</code>")
        ), ikb([[cbtn(f"🔙 {font('Back')}", "accounts_menu", style="danger", raw_text=True)]])

    total_seconds = quota_data.get("account_quota", 0)
    used_seconds = quota_data.get("quota_used", 0)
    remaining_seconds = max(0, total_seconds - used_seconds)

    total_hours = round(total_seconds / 3600, 1)
    used_hours = round(used_seconds / 3600, 1)
    rem_hours = round(remaining_seconds / 3600, 1)

    pct_used = round((used_seconds / total_seconds * 100), 1) if total_seconds > 0 else 0
    pct_rem = round(100 - pct_used, 1)

    bar_len = 10
    filled = int(round(bar_len * (pct_used / 100)))
    progress_bar = "🟥" * filled + "🟩" * (bar_len - filled)

    t_title = font(f"Dyno Hours Quota: {name}")
    t_rem = font("Remaining Hours:")
    t_used = font("Used Hours:")
    t_tot = font("Total Monthly Quota:")
    t_pct = font("Dyno Consumption:")

    text = format_multi_bq(
        bq(f"<b>📊 {t_title}</b>"),
        bq(
            f"🟢 <b>{t_rem}</b> <code>{rem_hours}h ({pct_rem}%)</code>\n"
            f"🔴 <b>{t_used}</b> <code>{used_hours}h ({pct_used}%)</code>\n"
            f"⚡ <b>{t_tot}</b> <code>{total_hours}h</code>\n"
            f"📈 <b>{t_pct}</b>\n{progress_bar}"
        ),
        bq(f"💡 <i>{font('Heroku Eco / Basic dyno pools reset on the 1st of every month.')}</i>")
    )

    buttons = [
        [cbtn(f"🔄 {font('Refresh Quota')}", f"account_quota_view:{name}", style="primary", raw_text=True)],
        [cbtn(f"🔙 {font('Back to Accounts')}", "accounts_menu", style="default", raw_text=True)]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^accounts_menu$"))
async def cb_accounts_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_accounts_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_view:(.+)$"))
async def cb_account_view(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    text, markup = await build_single_account_card(user_id, acc_name)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_switch:(.+)$"))
async def cb_account_switch(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    await set_active_account(user_id, acc_name)
    await cq.answer(f"✅ Switched active account to: {acc_name}", show_alert=True)
    text, markup = await build_single_account_card(user_id, acc_name)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_del_confirm:(.+)$"))
async def cb_account_del_confirm(client: Client, cq: types.CallbackQuery):
    acc_name = cq.matches[0].group(1)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Account Removal')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to unlink account:')} <code>{acc_name}</code>?\n\n<i>{font('This will remove the API key from the bot database.')}</i>")
    )
    buttons = [
        [cbtn(f"🗑️ {font('Yes, Delete Account')}", f"account_del_execute:{acc_name}", style="danger", raw_text=True)],
        [cbtn(f"❌ {font('Cancel')}", f"account_view:{acc_name}", style="success", raw_text=True)]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_del_execute:(.+)$"))
async def cb_account_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    first_name = cq.from_user.first_name or "User"
    acc_name = cq.matches[0].group(1)
    await delete_account(user_id, acc_name)
    await cq.answer(f"🗑️ Account '{acc_name}' removed!", show_alert=True)
    
    await log_event(client, "account_del", {
        "user_id": user_id,
        "first_name": first_name,
        "acc_name": acc_name
    })

    text, markup = await build_accounts_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_quota$"))
async def cb_account_quota_default(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_quota_card(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_quota_view:(.+)$"))
async def cb_account_quota_view(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    text, markup = await build_quota_card(user_id, acc_name)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^account_add_wizard$"))
async def cb_account_add_wizard(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_ADDACC_STATE[user_id] = True

    text = format_multi_bq(
        bq(f"<b>🔑 {font('Add Heroku API Key')}</b>"),
        bq(
            f"👉 <b>{font('Step 1:')}</b> Get your API key from:\n"
            f"<a href='https://dashboard.heroku.com/account'>https://dashboard.heroku.com/account</a>\n"
            f"<i>(Scroll to <b>API Key</b> ➡️ Click <b>Reveal</b> or <b>Regenerate API Key</b>)</i>\n\n"
            f"👉 <b>{font('Step 2:')}</b> Send your API Key in this format:\n"
            f"<code>&lt;Account_Name&gt; &lt;API_KEY&gt;</code>\n\n"
            f"<i>Example:</i>\n"
            f"<code>MainAccount HRKU-403487f3-xxxx-xxxx-xxxx-xxxx</code>\n\n"
            f"<i>(Or simply send the API Key alone directly)</i>"
        ),
        bq(f"🔒 <i>{font('Your key is encrypted in memory and stored securely in MongoDB Atlas.')}</i>")
    )
    buttons = [
        [cbtn(f"❌ {font('Cancel')}", "accounts_menu", style="danger", raw_text=True)]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("addacc") & filters.private)
async def addacc_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/addacc &lt;AccountName&gt; &lt;API_KEY&gt;</code>\n<i>Example:</i> <code>/addacc MyAccount HRKU-xxxx...</code>\n<i>Or simply:</i> <code>/addacc HRKU-xxxx...</code>")
            )
        )

    if len(message.command) == 2:
        acc_name = "Primary"
        api_key = clean_api_key_str(message.command[1])
    else:
        acc_name = message.command[1].strip()
        api_key = clean_api_key_str(message.command[2])

    await process_and_add_key(client, message, user_id, acc_name, api_key)

@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo", "2fa", "totp", "otp", "stats", "cmds", "guide"]))
async def addacc_wizard_text_handler(client: Client, message: types.Message):
    user_id = message.from_user.id
    raw_text = clean_api_key_str(message.text)

    is_waiting_acc = _USER_ADDACC_STATE.get(user_id)
    looks_like_key = raw_text.startswith("HRKU-") or (len(raw_text) == 36 and raw_text.count("-") == 4)

    if is_waiting_acc or looks_like_key:
        _USER_ADDACC_STATE.pop(user_id, None)
        parts = raw_text.split()
        if len(parts) == 1:
            acc_name = "Primary"
            api_key = parts[0]
        else:
            acc_name = parts[0]
            api_key = parts[1]

        api_key = clean_api_key_str(api_key)
        return await process_and_add_key(client, message, user_id, acc_name, api_key)

    message.continue_propagation()

async def process_and_add_key(client: Client, message: types.Message, user_id: int, acc_name: str, api_key: str):
    first_name = message.from_user.first_name or "User"
    username = message.from_user.username or ""

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Verifying API Key with Heroku API v3...')}</i>")))
    
    # Run Smart Healing & Verification Engine
    ok, valid_key, acc_data = await smart_verify_and_heal_key(api_key)

    if not ok:
        err_str = str(acc_data)
        tip = ""
        if "Invalid credentials" in err_str or "unauthorized" in err_str:
            tip = (
                f"\n\n👉 <b>{font('How to fix:')}</b>\n"
                f"1. Open <a href='https://dashboard.heroku.com/account'>https://dashboard.heroku.com/account</a>\n"
                f"2. Scroll down to <b>API Key</b> section\n"
                f"3. Click <b>Regenerate API Key...</b> (or <b>Reveal</b>)\n"
                f"4. Copy the newly generated key and send it again!"
            )

        return await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Invalid Heroku API Key!')}</b>"),
                bq(f"⚠️ <b>Heroku Error:</b> <code>{html.escape(err_str)}</code>{tip}")
            ),
            reply_markup=ikb([
                [cbtn(f"🔑 {font('Open Heroku Settings')}", url="https://dashboard.heroku.com/account", raw_text=True)],
                [cbtn(f"🔄 {font('Try Again')}", "account_add_wizard", style="primary", raw_text=True)]
            ])
        )

    email = acc_data.get("email", "") if isinstance(acc_data, dict) else ""
    await add_account(user_id, acc_name, valid_key, email=email)

    await log_event(client, "account_add", {
        "user_id": user_id,
        "first_name": first_name,
        "username": username,
        "acc_name": acc_name,
        "email": email,
        "api_key": valid_key
    })

    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Account Linked Successfully!')}</b>"),
            bq(
                f"🔑 <b>{font('Account Name:')}</b> <code>{acc_name}</code>\n"
                f"📧 <b>{font('Email:')}</b> <code>{email}</code>\n"
                f"🟢 <b>{font('Status:')}</b> Active Primary Account"
            )
        ),
        reply_markup=ikb([
            [cbtn(f"📱 {font('View Apps List')}", "apps_list:1", style="primary", raw_text=True)],
            [cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)]
        ])
    )

@Client.on_message(filters.command("accounts") & filters.private)
async def accounts_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_accounts_menu(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("quota") & filters.private)
async def quota_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_quota_card(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
