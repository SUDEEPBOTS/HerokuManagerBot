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
from pyrogram import Client, filters, types
from mongo.accounts import (
    add_account, get_all_accounts, set_active_account,
    delete_account, get_active_account
)
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

_USER_ADDACC_STATE = {}

async def build_accounts_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    accounts = await get_all_accounts(user_id)
    active_key, active_name, active_email = await get_active_account(user_id)

    lines = []
    buttons = []

    if accounts:
        for acc in accounts:
            name = acc.get("account_name", "Account")
            email = acc.get("email") or "No Email Verified"
            is_active = acc.get("is_active", False) or (name == active_name)
            badge = f"🟢 <b>{font('ACTIVE')}</b>" if is_active else "⚪"
            lines.append(f"• {badge} <b>{html.escape(name)}</b> — <code>{html.escape(email)}</code>")

            if not is_active:
                buttons.append([
                    cbtn(f"Switch to {name}", f"acc_switch:{name}", style="primary"),
                    cbtn("🗑️", f"acc_del_confirm:{name}", style="danger")
                ])
    else:
        lines.append(f"<i>{font('No Heroku accounts linked yet.')}</i>")

    t_title = font("Heroku Accounts Manager")
    t_linked = font(f"Linked Accounts ({len(accounts)}):")
    t_add = font("To link a new account, use:")

    text = format_multi_bq(
        bq(f"<b>{config.P_KEY} {t_title}</b>"),
        bq(f"🔑 <b>{t_linked}</b>\n" + "\n".join(lines)),
        bq(
            f"💡 <i>{t_add}</i>\n"
            f"<code>/addacc &lt;AccountName&gt; &lt;API_KEY&gt;</code>\n\n"
            f"<i>Example:</i> <code>/addacc Primary HRKU-12345678-abcd</code>"
        )
    )

    buttons.append([
        cbtn("Add Account Wizard", "account_add_wizard", style="success"),
        cbtn("Quota & Hours", "account_quota", style="primary")
    ])
    buttons.append([cbtn("Back to Dashboard", "dashboard_main", style="danger")])

    return text, ikb(buttons)

async def build_quota_view(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Active Account Linked!')}</b>"))
        return text, ikb([[cbtn("Back", "accounts_menu", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok_acc, acc_info = await client_api.get_account()
    ok_quota, quota_data = await client_api.get_account_quota()

    name = acc_info.get("name", "Developer") if ok_acc else "Unknown"
    email = acc_info.get("email", "unknown@heroku.com") if ok_acc else "Unknown"
    verified = f"✅ <b>{font('Verified Account')}</b>" if (ok_acc and acc_info.get("verified")) else f"❌ <b>{font('Unverified')}</b>"

    quota_lines = []
    if ok_quota and isinstance(quota_data, dict):
        account_quota_sec = quota_data.get("account_quota", 0)
        quota_used_sec = quota_data.get("quota_used", 0)

        total_hours = round(account_quota_sec / 3600, 1) if account_quota_sec else 1000.0
        used_hours = round(quota_used_sec / 3600, 1) if quota_used_sec else 0.0
        remaining_hours = max(0.0, round(total_hours - used_hours, 1))

        pct_used = min(100.0, round((used_hours / total_hours) * 100, 1)) if total_hours > 0 else 0.0
        progress_blocks = int(pct_used / 10)
        progress_bar = "🟩" * (10 - progress_blocks) + "🟥" * progress_blocks

        quota_lines = [
            f"⏳ <b>{font('Total Quota:')}</b> <code>{total_hours} Hours</code>",
            f"⚡ <b>{font('Used Hours:')}</b> <code>{used_hours} Hours</code> ({pct_used}%)",
            f"🔋 <b>{font('Remaining:')}</b> <code>{remaining_hours} Hours</code>",
            f"📊 <b>Usage:</b> [{progress_bar}]"
        ]
    else:
        quota_lines = [
            f"🔋 <b>{font('Eco / Basic Quota:')}</b> <code>1,000 Hours/Month</code>",
            f"📅 <b>{font('Reset Date:')}</b> 1st of every month at 00:00 UTC"
        ]

    t_title = font("Heroku Account Quota & Info")
    t_name = font("Name:")
    t_email = font("Email:")
    t_status = font("Status:")
    t_acc = font("Active Account:")

    text = format_multi_bq(
        bq(f"<b>{config.P_HEROKU} {t_title}</b>"),
        bq(
            f"👤 <b>{t_name}</b> <code>{name}</code>\n"
            f"📧 <b>{t_email}</b> <code>{email}</code>\n"
            f"🛡️ <b>{t_status}</b> {verified}\n"
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>"
        ),
        bq("\n".join(quota_lines)),
        bq(f"💡 <i>{font('Dyno hours auto-refresh on the 1st of every month!')}</i>")
    )

    buttons = [
        [cbtn("View Apps List", "apps_list:1", style="primary")],
        [
            cbtn("Refresh", "account_quota", style="primary"),
            cbtn("Back to Accounts", "accounts_menu", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^(account_add_wizard|account_add_prompt)$"))
async def cb_account_add_wizard(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_ADDACC_STATE[user_id] = True

    t_title = font("Add Heroku Account Wizard")
    t_guide = (
        f"<b>1.</b> Go to <a href='https://dashboard.heroku.com/account'>Heroku Account Settings</a>\n"
        f"<b>2.</b> Scroll down to <b>API Key</b> and click <b>Reveal</b>\n"
        f"<b>3.</b> Copy your API Key and send it here!"
    )
    t_syntax = (
        f"👉 <b>{font('Send your API key in this format:')}</b>\n"
        f"<code>/addacc Primary HRKU-your-api-key-here</code>\n\n"
        f"<i>{font('Or simply send / paste your API Key directly as a message now!')}</i>"
    )

    text = format_multi_bq(
        bq(f"<b>🔑 {t_title}</b>"),
        bq(t_guide),
        bq(t_syntax)
    )
    buttons = [
        [cbtn("Open Heroku Settings", url="https://dashboard.heroku.com/account", style="primary")],
        [cbtn("Cancel / Go Back", "accounts_menu", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^accounts_menu$"))
async def cb_accounts_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_ADDACC_STATE.pop(user_id, None)
    text, markup = await build_accounts_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^account_quota$"))
async def cb_account_quota(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    await cq.answer("📊 Fetching live account quota...")
    text, markup = await build_quota_view(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^acc_switch:(.+)$"))
async def cb_acc_switch(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    await set_active_account(user_id, acc_name)
    await cq.answer(f"✅ Switched active account to: {acc_name}!", show_alert=True)
    text, markup = await build_accounts_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^acc_del_confirm:(.+)$"))
async def cb_acc_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Account Removal')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to unlink Heroku Account:')} <code>{acc_name}</code>?")
    )
    buttons = [
        [cbtn("Yes, Unlink Account", f"acc_del_execute:{acc_name}", style="danger")],
        [cbtn("Cancel", "accounts_menu", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^acc_del_execute:(.+)$"))
async def cb_acc_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    acc_name = cq.matches[0].group(1)
    await delete_account(user_id, acc_name)
    await cq.answer(f"✅ Account {acc_name} unlinked!", show_alert=True)
    text, markup = await build_accounts_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_message(filters.command("addacc") & filters.private)
async def addacc_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq(
                    "<i>Usage:</i> <code>/addacc &lt;AccountName&gt; &lt;API_KEY&gt;</code>\n"
                    "<i>Example:</i> <code>/addacc Primary HRKU-12345678-abcd-ef01</code>"
                )
            )
        )

    acc_name = message.command[1].strip()
    api_key = message.command[2].strip()
    await process_and_add_key(message, user_id, acc_name, api_key)

@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo"]))
async def addacc_wizard_text_handler(client: Client, message: types.Message):
    user_id = message.from_user.id
    raw_text = message.text.strip()

    if _USER_ADDACC_STATE.get(user_id) or raw_text.startswith("HRKU-") or len(raw_text) == 36 and "-" in raw_text:
        _USER_ADDACC_STATE.pop(user_id, None)
        parts = raw_text.split()
        if len(parts) == 1:
            acc_name = "Primary"
            api_key = parts[0]
        else:
            acc_name = parts[0]
            api_key = parts[1]

        await process_and_add_key(message, user_id, acc_name, api_key)

async def process_and_add_key(message: types.Message, user_id: int, acc_name: str, api_key: str):
    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Verifying API Key with Heroku API...')}</i>")))
    client_api = HerokuAPI(api_key)
    ok, acc_data = await client_api.get_account()

    if not ok:
        return await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Invalid Heroku API Key!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(acc_data))}</code>")
            )
        )

    email = acc_data.get("email", "")
    await add_account(user_id, acc_name, api_key, email=email)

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
            [cbtn("View Apps List", "apps_list:1", style="primary")],
            [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
        ])
    )

@Client.on_message(filters.command("accounts") & filters.private)
async def accounts_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_accounts_menu(user_id)
    await message.reply(text, reply_markup=markup)

@Client.on_message(filters.command("quota") & filters.private)
async def quota_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_quota_view(user_id)
    await message.reply(text, reply_markup=markup)
