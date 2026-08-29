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
from mongo.accounts import get_active_account, get_all_accounts
from mongo.apps import get_active_app
from mongo.db import db
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq

async def build_settings_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, email = await get_active_account(user_id)
    all_accs = await get_all_accounts(user_id)
    active_app = await get_active_app(user_id)

    t_title = font("Heroku Bot Settings")
    t_acc = font("Active Account:")
    t_tot = font("Total Linked Accounts:")
    t_app = font("Active Selected App:")
    t_opt = font("Configure accounts, check dyno quotas, generate 2FA OTPs, or access advanced cloud tools below:")

    acc_txt = f"<code>{acc_name}</code> ({email})" if acc_name else f"<i>{font('No Account Connected')}</i>"
    app_txt = f"<code>{active_app}</code>" if active_app else f"<i>{font('None')}</i>"

    text = format_multi_bq(
        bq(f"<b>⚙️ {t_title}</b>"),
        bq(
            f"🔑 <b>{t_acc}</b> {acc_txt}\n"
            f"📱 <b>{t_app}</b> {app_txt}\n"
            f"📊 <b>{t_tot}</b> <code>{len(all_accs)}</code>"
        ),
        bq(f"👇 <i>{t_opt}</i>")
    )

    buttons = [
        [
            cbtn("Accounts Manager", "accounts_menu", style="primary"),
            cbtn("Add Account", "account_add_wizard", style="success")
        ],
        [
            cbtn("Quota & Hours", "account_quota", style="primary"),
            cbtn("Invoices & Billing", "account_invoices", style="primary")
        ],
        [
            cbtn("2FA OTP Generator", "twofa_prompt", style="success"),
            cbtn("SSH Keys Manager", "account_sshkeys", style="primary")
        ],
        [
            cbtn("Active API Tokens", "account_tokens", style="primary"),
            cbtn("More Tools Suite", "settings_more_tools", style="success")
        ],
        [
            cbtn("Bot Statistics", "bot_stats_view", style="primary"),
            cbtn("Back to Dashboard", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

async def build_more_tools_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    active_app = await get_active_app(user_id)
    app_display = f"<code>{active_app}</code>" if active_app else f"<i>{font('None (Choose App)')}</i>"

    t_title = font("Advanced Cloud Tools Suite")
    t_app = font("Target App:")
    t_desc = font("Select an advanced platform management utility below:")

    text = format_multi_bq(
        bq(f"<b>🛠️ {t_title}</b>"),
        bq(f"📱 <b>{t_app}</b> {app_display}"),
        bq(f"👇 <i>{t_desc}</i>")
    )

    app_target = active_app or "my-app"

    buttons = [
        [
            cbtn("2FA Generator", "twofa_prompt", style="success"),
            cbtn("Custom Domains", f"app_domains:{app_target}", style="primary")
        ],
        [
            cbtn("Release Rollback", f"app_releases_pro:{app_target}", style="primary"),
            cbtn("Feature Flags", f"app_features:{app_target}", style="primary")
        ],
        [
            cbtn("App Webhooks", f"app_webhooks:{app_target}", style="primary"),
            cbtn("Collaborators", f"app_collab:{app_target}", style="primary")
        ],
        [
            cbtn("External Drains", f"app_drains:{app_target}", style="primary"),
            cbtn("Purge Build Cache", f"app_cache:{app_target}", style="danger")
        ],
        [
            cbtn("Share Add-on (DB)", f"app_sharing:{app_target}", style="primary"),
            cbtn("Buildpacks", f"app_buildpacks:{app_target}", style="primary")
        ],
        [
            cbtn("Database Add-ons", f"app_addons:{app_target}", style="primary"),
            cbtn("Backup App", f"app_backup:{app_target}", style="primary")
        ],
        [
            cbtn("Clone App", f"app_clone_prompt:{app_target}", style="primary"),
            cbtn("Back to Settings", "settings_main", style="default")
        ],
        [
            cbtn("Main Dashboard", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^settings_main$"))
async def cb_settings_main(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_settings_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^settings_more_tools$"))
async def cb_settings_more(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_more_tools_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^bot_stats_view$"))
async def cb_bot_stats(client: Client, cq: types.CallbackQuery):
    users_count = 1
    accs_count = 1
    if db is not None:
        try:
            users_count = len(await db.accounts.distinct("user_id"))
            accs_count = await db.accounts.count_documents({})
        except Exception:
            pass

    t_title = font("Heroku Bot Global Statistics")
    t_users = font("Total Active Users:")
    t_accs = font("Total Linked Heroku Keys:")
    t_stat = font("Bot Engine Status:")
    t_fw = font("Framework:")

    text = format_multi_bq(
        bq(f"<b>📊 {t_title}</b>"),
        bq(
            f"👤 <b>{t_users}</b> <code>{users_count} Users</code>\n"
            f"🔑 <b>{t_accs}</b> <code>{accs_count} Accounts</code>\n"
            f"⚡ <b>{t_stat}</b> 🟢 <code>ONLINE (Layer 228)</code>\n"
            f"💎 <b>{t_fw}</b> <code>Kurigram MTProto v2.2.25</code>"
        ),
        bq(f"🔒 <i>{font('Multi-tenant encryption enabled. User data is strictly isolated.')}</i>")
    )
    buttons = [
        [cbtn("Back to Settings", "settings_main", style="primary")],
        [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("settings") & filters.private)
async def settings_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_settings_menu(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
