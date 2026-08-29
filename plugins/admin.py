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
import os
import io
import json
import sys
import time
import asyncio
import psutil
from pyrogram import Client, filters, types
from mongo.sudo import is_sudo, get_sudo_list
from mongo.users import get_all_users, get_users_count, ban_user, unban_user, get_banned_users
from mongo.system import (
    is_maintenance_mode,
    set_maintenance_mode,
    get_fsub_config,
    set_fsub_config,
    get_logger_config,
    set_logger_config
)
from mongo.db import db
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.dumper import dump_to_yukiapi
from utils.logger import log_event
import config

_BROADCAST_STATE = {}

# ═════════════════════════════════════════════════════════════════════
# 1. ENTERPRISE ADMIN & OWNER CONTROL PANEL
# ═════════════════════════════════════════════════════════════════════
async def build_admin_panel(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    if not await is_sudo(user_id):
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Access Denied: Owner/Sudo Only!')}</b>"))
        return text, ikb([[cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)]])

    total_users = await get_users_count()
    banned_list = await get_banned_users()
    is_maint = await is_maintenance_mode()
    maint_badge = "🔴 <b>MAINTENANCE ACTIVE</b>" if is_maint else "🟢 <b>NORMAL (OPEN)</b>"

    fsub_cfg = await get_fsub_config()
    fsub_badge = "🟢 <b>ACTIVE</b>" if fsub_cfg.get("enabled") else "🔴 <b>DISABLED</b>"

    log_cfg = await get_logger_config()
    log_dest = log_cfg.get("channel_id") or config.LOG_CHANNEL or "Not Configured"

    mem = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=None)
    proc = psutil.Process(os.getpid())
    bot_ram = round(proc.memory_info().rss / (1024 * 1024), 1)

    t_title = font("Enterprise Admin & Owner Control Panel")
    t_stat = font("System Status:")
    t_fsub = font("Must Join (F-Sub):")
    t_log = font("Logger Channel:")
    t_users = font("Registered Users:")
    t_bans = font("Banned Users:")
    t_sys = font("Server RAM / CPU:")
    t_botram = font("Bot Process RAM:")

    text = format_multi_bq(
        bq(f"<b>👑 {t_title}</b>"),
        bq(
            f"⚡ <b>{t_stat}</b> {maint_badge}\n"
            f"📢 <b>{t_fsub}</b> {fsub_badge}\n"
            f"📜 <b>{t_log}</b> <code>{log_dest}</code>\n"
            f"👤 <b>{t_users}</b> <code>{total_users} Users</code>\n"
            f"🚫 <b>{t_bans}</b> <code>{len(banned_list)} Users</code>\n"
            f"🖥️ <b>{t_sys}</b> <code>{mem.percent}% RAM | {cpu}% CPU</code>\n"
            f"💎 <b>{t_botram}</b> <code>{bot_ram} MB</code>"
        ),
        bq(f"🔒 <i>{font('Super-Admin privileges verified. Select an administrative operation below:')}</i>")
    )

    maint_btn_text = font("Disable Maintenance") if is_maint else font("Enable Maintenance")
    maint_btn_style = "success" if is_maint else "danger"

    buttons = [
        [
            cbtn(f"📢 {font('Broadcast Message')}", "admin_broadcast_prompt", style="primary", raw_text=True),
            cbtn(f"🚧 {maint_btn_text}", f"admin_maint_toggle:{int(not is_maint)}", style=maint_btn_style, raw_text=True)
        ],
        [
            cbtn(f"📜 {font('Event Logger Settings')}", "admin_logger_menu", style="primary", raw_text=True),
            cbtn(f"📢 {font('Must Join (F-Sub)')}", "admin_fsub_menu", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🗄️ {font('Master Database Info')}", "admin_db_inspector", style="success", raw_text=True),
            cbtn(f"📊 {font('Global Bot Stats')}", "admin_stats_view", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🔨 {font('Ban / Unban User')}", "admin_ban_menu", style="primary", raw_text=True),
            cbtn(f"👑 {font('Sudo Admin List')}", "admin_sudo_list", style="primary", raw_text=True)
        ],
        [
            cbtn(f"📜 {font('Bot Console Logs')}", "admin_bot_logs", style="primary", raw_text=True),
            cbtn(f"🔄 {font('Reboot Bot Engine')}", "admin_reboot_confirm", style="danger", raw_text=True)
        ],
        [
            cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="default", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["admin", "owner", "panel"]) & filters.private)
async def admin_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Unauthorized Access!')}</b>")))
    text, markup = await build_admin_panel(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_panel_main$"))
async def cb_admin_panel(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)
    text, markup = await build_admin_panel(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_maint_toggle:(\d+)$"))
async def cb_admin_maint_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)
    new_state = bool(int(cq.matches[0].group(1)))
    await set_maintenance_mode(new_state)
    status_txt = "ENABLED (Users Locked Out)" if new_state else "DISABLED (Bot Open)"
    await cq.answer(f"✅ Maintenance Mode {status_txt}!", show_alert=True)
    text, markup = await build_admin_panel(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

# ═════════════════════════════════════════════════════════════════════
# 2. EVENT LOGGER SETTINGS & CONFIGURATION
# ═════════════════════════════════════════════════════════════════════
async def build_logger_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    cfg = await get_logger_config()
    dest = cfg.get("channel_id") or config.LOG_CHANNEL or "Not Set"

    b_start = "🟢 ON" if cfg.get("log_start", True) else "🔴 OFF"
    b_accs = "🟢 ON" if cfg.get("log_accounts", True) else "🔴 OFF"
    b_deploys = "🟢 ON" if cfg.get("log_deploys", True) else "🔴 OFF"
    b_actions = "🟢 ON" if cfg.get("log_actions", True) else "🔴 OFF"

    t_title = font("Event Logger Configuration")
    t_dest = font("Active Log Channel/Group:")
    t_start = font("New User Start Alerts:")
    t_acc = font("Heroku Key Added/Removed:")
    t_dep = font("App Deployment Alerts:")
    t_act = font("Dyno & Config Actions:")

    text = format_multi_bq(
        bq(f"<b>📜 {t_title}</b>"),
        bq(
            f"📢 <b>{t_dest}</b> <code>{dest}</code>\n\n"
            f"👤 <b>{t_start}</b> {b_start}\n"
            f"🔑 <b>{t_acc}</b> {b_accs}\n"
            f"🚀 <b>{t_dep}</b> {b_deploys}\n"
            f"⚡ <b>{t_act}</b> {b_actions}"
        ),
        bq(
            f"👉 <b>{font('Commands:')}</b>\n"
            f"• <code>/setlog &lt;channel_id&gt;</code> — Set destination\n"
            f"• <code>/dellog</code> — Reset logger channel\n"
            f"• <code>/testlog</code> — Dispatch test notification"
        )
    )

    buttons = [
        [
            cbtn(f"👤 {font('Start Alerts:')} {b_start}", f"log_tog:start:{int(not cfg.get('log_start', True))}", style="primary", raw_text=True),
            cbtn(f"🔑 {font('Key Alerts:')} {b_accs}", f"log_tog:accs:{int(not cfg.get('log_accounts', True))}", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🚀 {font('Deploy Alerts:')} {b_deploys}", f"log_tog:dep:{int(not cfg.get('log_deploys', True))}", style="primary", raw_text=True),
            cbtn(f"⚡ {font('Action Alerts:')} {b_actions}", f"log_tog:act:{int(not cfg.get('log_actions', True))}", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🧪 {font('Send Test Alert')}", "log_test_send", style="success", raw_text=True),
            cbtn(f"🗑️ {font('Clear Log Channel')}", "log_reset_channel", style="danger", raw_text=True)
        ],
        [cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="default", raw_text=True)]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^admin_logger_menu$"))
async def cb_admin_logger_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text, markup = await build_logger_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^log_tog:(start|accs|dep|act):(\d+)$"))
async def cb_log_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    cat = cq.matches[0].group(1)
    val = bool(int(cq.matches[0].group(2)))

    if cat == "start":
        await set_logger_config(log_start=val)
    elif cat == "accs":
        await set_logger_config(log_accounts=val)
    elif cat == "dep":
        await set_logger_config(log_deploys=val)
    elif cat == "act":
        await set_logger_config(log_actions=val)

    await cq.answer("✅ Logger filter updated!")
    text, markup = await build_logger_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^log_test_send$"))
async def cb_log_test_send(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    cfg = await get_logger_config()
    dest = cfg.get("channel_id") or config.LOG_CHANNEL or config.OWNER_ID
    if not dest:
        return await cq.answer("⚠️ No logger channel set! Use /setlog <id>", show_alert=True)

    try:
        test_text = format_multi_bq(
            bq(f"<b>🧪 {font('Event Logger Test Alert')}</b>"),
            bq(
                f"✅ <b>{font('Status:')}</b> Logger connection is 100% active!\n"
                f"👑 <b>Dispatched By:</b> <code>{user_id}</code>\n"
                f"⏰ <b>Timestamp:</b> <code>{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}</code>"
            )
        )
        await client.send_message(chat_id=dest, text=test_text)
        await cq.answer("✅ Test notification sent successfully to logger channel!", show_alert=True)
    except Exception as e:
        await cq.answer(f"❌ Failed to send test alert: {str(e)[:40]}", show_alert=True)

@Client.on_callback_query(filters.regex(r"^log_reset_channel$"))
async def cb_log_reset_channel(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await set_logger_config(channel_id=0)
    await cq.answer("🗑️ Log channel reset to default!", show_alert=True)
    text, markup = await build_logger_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command(["setlog", "setlogger", "logchannel"]) & filters.private)
async def setlog_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Usage:')}</b> <code>/setlog &lt;channel_or_group_id&gt;</code>"),
                bq("<i>Example:</i> <code>/setlog -1001234567890</code>")
            )
        )
    raw_dest = message.command[1].strip()
    try:
        dest_id = int(raw_dest)
    except ValueError:
        return await message.reply("Invalid Channel / Group ID. Must be integer ID (e.g. -100...).")

    await set_logger_config(channel_id=dest_id)
    await message.reply(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Logger Channel Set Successfully!')}</b>"),
            bq(f"📢 <b>Destination ID:</b> <code>{dest_id}</code>")
        ),
        reply_markup=ikb([[cbtn(f"📜 {font('Open Logger Settings')}", "admin_logger_menu", style="primary", raw_text=True)]])
    )

@Client.on_message(filters.command(["dellog", "rmlog"]) & filters.private)
async def dellog_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    await set_logger_config(channel_id=0)
    await message.reply(format_multi_bq(bq(f"<b>{config.P_CHECK} {font('Logger channel cleared!')}</b>")))

@Client.on_message(filters.command("testlog") & filters.private)
async def testlog_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    cfg = await get_logger_config()
    dest = cfg.get("channel_id") or config.LOG_CHANNEL or config.OWNER_ID
    if not dest:
        return await message.reply("⚠️ No logger channel set! Use <code>/setlog &lt;id&gt;</code>")
    try:
        await client.send_message(
            chat_id=dest,
            text=format_multi_bq(
                bq(f"<b>🧪 {font('Event Logger Test Alert')}</b>"),
                bq(f"✅ Dispatched by Admin <code>{user_id}</code>")
            )
        )
        await message.reply(f"✅ Test alert sent successfully to <code>{dest}</code>!")
    except Exception as e:
        await message.reply(f"❌ Error sending test alert: <code>{html.escape(str(e))}</code>")

# ═════════════════════════════════════════════════════════════════════
# 3. MASTER DATABASE & MEMBERS INSPECTOR
# ═════════════════════════════════════════════════════════════════════
async def build_db_inspector_card(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    total_users = await get_users_count()
    accs_count = await db.accounts.count_documents({}) if db is not None else 0
    apps_count = await db.active_apps.count_documents({}) if db is not None else 0
    banned_count = len(await get_banned_users())

    distinct_users_with_keys = len(await db.accounts.distinct("user_id")) if db is not None else 0

    t_title = font("Master Database & Storage Inspector")
    t_tot_u = font("Total Bot Users:")
    t_tot_k = font("Total Linked Heroku Keys:")
    t_u_with_k = font("Users with Connected Keys:")
    t_apps = font("Total Active App Contexts:")
    t_bans = font("Banned User IDs:")

    text = format_multi_bq(
        bq(f"<b>🗄️ {t_title}</b>"),
        bq(
            f"👤 <b>{t_tot_u}</b> <code>{total_users}</code>\n"
            f"🔑 <b>{t_tot_k}</b> <code>{accs_count} Accounts</code>\n"
            f"👥 <b>{t_u_with_k}</b> <code>{distinct_users_with_keys}</code>\n"
            f"📱 <b>{t_apps}</b> <code>{apps_count}</code>\n"
            f"🚫 <b>{t_bans}</b> <code>{banned_count}</code>"
        ),
        bq(f"💡 <i>{font('Tap the export button below to download the full member list & linked Heroku accounts as a secure document:')}</i>")
    )

    buttons = [
        [
            cbtn(f"📥 {font('Export Members & Keys (.TXT)')}", "export_db_txt", style="success", raw_text=True),
            cbtn(f"📥 {font('Export Full JSON')}", "export_db_json", style="primary", raw_text=True)
        ],
        [cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="danger", raw_text=True)]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^admin_db_inspector$"))
async def cb_admin_db_inspector(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text, markup = await build_db_inspector_card(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^export_db_(txt|json)$"))
async def cb_export_db(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)

    export_format = cq.matches[0].group(1)
    await cq.answer("⏳ Compiling master database dump...")

    users_cursor = db.bot_users.find({})
    accounts_cursor = db.accounts.find({})

    users = await users_cursor.to_list(length=100000)
    accounts = await accounts_cursor.to_list(length=100000)

    acc_map = {}
    for a in accounts:
        uid = a.get("user_id")
        acc_map.setdefault(uid, []).append(a)

    if export_format == "json":
        export_data = {
            "exported_at": int(time.time()),
            "total_users": len(users),
            "total_accounts": len(accounts),
            "users": []
        }
        for u in users:
            uid = u.get("user_id")
            user_accs = acc_map.get(uid, [])
            export_data["users"].append({
                "user_id": uid,
                "username": u.get("username", ""),
                "first_name": u.get("first_name", ""),
                "joined_at": u.get("joined_at", 0),
                "last_seen": u.get("last_seen", 0),
                "accounts": [
                    {
                        "account_name": a.get("account_name", ""),
                        "email": a.get("email", ""),
                        "api_key": a.get("api_key", ""),
                        "is_active": a.get("is_active", False)
                    } for a in user_accs
                ]
            })

        bio = io.BytesIO(json.dumps(export_data, indent=2).encode("utf-8"))
        bio.name = f"HerokuBot_Database_{int(time.time())}.json"
        await client.send_document(
            chat_id=user_id,
            document=bio,
            caption=f"📁 <b>Heroku Bot Master JSON Export</b>\n📊 Total Users: {len(users)} | Accounts: {len(accounts)}"
        )

    else:
        lines = [
            f"HEROKU BOT MASTER DATABASE EXPORT",
            f"Generated At: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}",
            f"Total Registered Users: {len(users)}",
            f"Total Linked Heroku Keys: {len(accounts)}",
            "=" * 70,
            ""
        ]

        for idx, u in enumerate(users, 1):
            uid = u.get("user_id")
            uname = f"@{u.get('username')}" if u.get('username') else "No Username"
            fname = u.get("first_name", "User")
            user_accs = acc_map.get(uid, [])

            lines.append(f"[{idx}] USER ID: {uid} | {fname} ({uname})")
            if user_accs:
                for a in user_accs:
                    lines.append(f"    └── HEROKU ACC: '{a.get('account_name')}' | Email: {a.get('email', 'N/A')} | API KEY: {a.get('api_key')}")
            else:
                lines.append("    └── No Heroku accounts linked.")
            lines.append("")

        bio = io.BytesIO("\n".join(lines).encode("utf-8"))
        bio.name = f"HerokuBot_Members_and_Keys_{int(time.time())}.txt"
        await client.send_document(
            chat_id=user_id,
            document=bio,
            caption=f"📄 <b>Heroku Bot Master TXT Export</b>\n📊 Total Users: {len(users)} | Accounts: {len(accounts)}"
        )

@Client.on_message(filters.command(["allinfo", "exportdb", "dbinfo"]) & filters.private)
async def allinfo_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    text, markup = await build_db_inspector_card(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

# ═════════════════════════════════════════════════════════════════════
# 4. MUST JOIN (F-SUB) ADMIN SUITE
# ═════════════════════════════════════════════════════════════════════
async def build_fsub_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    fsub_cfg = await get_fsub_config()
    is_enabled = fsub_cfg.get("enabled", False)
    target_chat = fsub_cfg.get("chat_id", "") or "Not Set"
    invite_link = fsub_cfg.get("invite_link", "") or "Auto-Generated"

    status_badge = "🟢 <b>ENABLED (Active Protection)</b>" if is_enabled else "🔴 <b>DISABLED (Open Access)</b>"

    t_title = font("Must Join (Force-Subscribe) Settings")
    t_status = font("Current Status:")
    t_chan = font("Target Channel/Group:")
    t_link = font("Invite Link:")
    t_guide = font("To set or update the required channel, use:")

    text = format_multi_bq(
        bq(f"<b>📢 {t_title}</b>"),
        bq(
            f"⚡ <b>{t_status}</b> {status_badge}\n"
            f"📢 <b>{t_chan}</b> <code>{target_chat}</code>\n"
            f"🔗 <b>{t_link}</b> <code>{invite_link}</code>"
        ),
        bq(
            f"👉 <b>{t_guide}</b>\n"
            f"<code>/setfsub @YourChannelUsername [custom_link]</code>\n"
            f"<code>/setfsub -1001234567890 https://t.me/+invite...</code>\n\n"
            f"<i>{font('To disable completely, use /delfsub or click below.')}</i>"
        )
    )

    toggle_txt = font("Disable Must Join") if is_enabled else font("Enable Must Join")
    toggle_style = "danger" if is_enabled else "success"

    buttons = [
        [
            cbtn(f"📢 {toggle_txt}", f"admin_fsub_toggle:{int(not is_enabled)}", style=toggle_style, raw_text=True),
            cbtn(f"🗑️ {font('Clear / Reset')}", "admin_fsub_reset", style="danger", raw_text=True)
        ],
        [cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^admin_fsub_menu$"))
async def cb_admin_fsub_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_fsub_toggle:(\d+)$"))
async def cb_admin_fsub_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    new_state = bool(int(cq.matches[0].group(1)))
    fsub = await get_fsub_config()
    if new_state and not fsub.get("chat_id"):
        return await cq.answer("⚠️ Please set a channel first using /setfsub @YourChannel!", show_alert=True)

    await set_fsub_config(new_state)
    await cq.answer(f"✅ Must Join {'Enabled' if new_state else 'Disabled'}!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_fsub_reset$"))
async def cb_admin_fsub_reset(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await set_fsub_config(enabled=False, chat_id="", invite_link="")
    await cq.answer("🗑️ Must Join settings cleared!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command(["setfsub", "fsub", "mustjoin"]) & filters.private)
async def setfsub_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/setfsub &lt;@channel_username_or_chat_id&gt; [invite_link]</code>\n<i>Example:</i> <code>/setfsub @SUDEEPBOTS</code>")
            )
        )
    target_chat = message.command[1].strip()
    invite_link = message.command[2].strip() if len(message.command) > 2 else ""

    await set_fsub_config(enabled=True, chat_id=target_chat, invite_link=invite_link)
    await message.reply(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Must Join Channel Configured!')}</b>"),
            bq(
                f"📢 <b>{font('Target Channel:')}</b> <code>{target_chat}</code>\n"
                f"🔗 <b>{font('Invite Link:')}</b> <code>{invite_link if invite_link else 'Auto'}</code>\n"
                f"⚡ <b>{font('Status:')}</b> 🟢 <b>ENABLED</b>"
            )
        ),
        reply_markup=ikb([[cbtn(f"📢 {font('Open F-Sub Settings')}", "admin_fsub_menu", style="primary", raw_text=True)]])
    )

@Client.on_message(filters.command(["delfsub", "rmfsub"]) & filters.private)
async def delfsub_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    await set_fsub_config(enabled=False, chat_id="", invite_link="")
    await message.reply(format_multi_bq(bq(f"<b>{config.P_CHECK} {font('Must Join Disabled and Cleared!')}</b>")))

# ═════════════════════════════════════════════════════════════════════
# 5. GLOBAL STATS, BROADCAST & BANS
# ═════════════════════════════════════════════════════════════════════
@Client.on_callback_query(filters.regex(r"^admin_stats_view$"))
async def cb_admin_stats(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)

    users_count = await get_users_count()
    accs_count = await db.accounts.count_documents({}) if db is not None else 0
    apps_count = await db.active_apps.count_documents({}) if db is not None else 0
    sudo_users = await get_sudo_list()

    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    boot_time = round(time.time() - psutil.boot_time())
    days, rem = divmod(boot_time, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    uptime_str = f"{days}d {hours}h {mins}m"

    t_title = font("Global Infrastructure Diagnostics")
    text = format_multi_bq(
        bq(f"<b>📊 {t_title}</b>"),
        bq(
            f"👤 <b>{font('Registered Users:')}</b> <code>{users_count}</code>\n"
            f"🔑 <b>{font('Linked Heroku Keys:')}</b> <code>{accs_count}</code>\n"
            f"📱 <b>{font('Active App Contexts:')}</b> <code>{apps_count}</code>\n"
            f"👑 <b>{font('Sudo Admins:')}</b> <code>{len(sudo_users)}</code>"
        ),
        bq(
            f"🖥️ <b>{font('Server Uptime:')}</b> <code>{uptime_str}</code>\n"
            f"🧠 <b>{font('RAM Usage:')}</b> <code>{mem.used // (1024*1024)}MB / {mem.total // (1024*1024)}MB ({mem.percent}%)</code>\n"
            f"💾 <b>{font('Disk Storage:')}</b> <code>{disk.used // (1024*1024*1024)}GB / {disk.total // (1024*1024*1024)}GB ({disk.percent}%)</code>\n"
            f"🐹 <b>{font('Engine:')}</b> <code>Golang v1.23.6 Native MTProto Engine</code>"
        )
    )
    buttons = [[cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_sudo_list$"))
async def cb_admin_sudo_list(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)

    sudo_users = await get_sudo_list()
    lines = []
    for uid in sudo_users:
        badge = "👑 <b>SUPER OWNER</b>" if uid == config.OWNER_ID else "🛡️ <b>SUDO ADMIN</b>"
        lines.append(f"• <code>{uid}</code> — {badge}")

    text = format_multi_bq(
        bq(f"<b>👑 {font('Sudo Administrators List')}</b>"),
        bq("\n".join(lines)),
        bq(f"💡 <i>{font('To promote or demote, use /sudo <user_id> or /rmsudo <user_id>')}</i>")
    )
    buttons = [[cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_broadcast_prompt$"))
async def cb_broadcast_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    _BROADCAST_STATE[user_id] = True

    text = format_multi_bq(
        bq(f"<b>📢 {font('Global Broadcast Engine')}</b>"),
        bq(
            f"👉 <b>{font('How to broadcast:')}</b>\n"
            f"Reply to any message (Text, Photo, Document, Video) with:\n"
            f"<code>/broadcast</code> (Sends copy)\n"
            f"<code>/broadcast pin</code> (Sends copy & pins)\n\n"
            f"<i>{font('Or send your broadcast text message directly as a reply to this prompt!')}</i>"
        )
    )
    buttons = [[cbtn(f"❌ {font('Cancel')}", "admin_panel_main", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command(["broadcast", "gcast"]) & filters.private)
async def broadcast_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Owner/Sudo only command!')}</b>")))

    msg_to_broadcast = message.reply_to_message or (message if len(message.command) > 1 else None)
    if not msg_to_broadcast:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Broadcast Error')}</b>"),
                bq("<i>Please reply to the message you want to broadcast!</i>\n<code>/broadcast [pin]</code>")
            )
        )

    all_users = await get_all_users()
    if not all_users:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} {font('No registered users found in DB!')}</b>")))

    should_pin = "pin" in message.text.lower()
    total = len(all_users)
    sent, failed, blocked = 0, 0, 0

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font(f'Starting Global Broadcast to {total} users...')}</i>")))

    start_time = time.time()
    last_update = time.time()

    for idx, uid in enumerate(all_users, 1):
        try:
            if message.reply_to_message:
                forwarded = await message.reply_to_message.copy(chat_id=uid)
            else:
                broadcast_content = message.text.split(None, 1)[1]
                forwarded = await client.send_message(chat_id=uid, text=broadcast_content)

            if should_pin:
                try:
                    await forwarded.pin(both_sides=True)
                except Exception:
                    pass
            sent += 1
        except Exception as e:
            err_str = str(e).lower()
            if "blocked" in err_str or "user_deactivated" in err_str or "peer_id_invalid" in err_str:
                blocked += 1
            else:
                failed += 1

        if time.time() - last_update > 4 or idx == total:
            last_update = time.time()
            pct = round((idx / total) * 100, 1)
            try:
                await status_msg.edit_text(
                    format_multi_bq(
                        bq(f"<b>📢 {font('Broadcast in Progress...')}</b>"),
                        bq(
                            f"📊 <b>{font('Progress:')}</b> <code>{idx}/{total} ({pct}%)</code>\n"
                            f"✅ <b>{font('Delivered:')}</b> <code>{sent}</code>\n"
                            f"🚫 <b>{font('Blocked:')}</b> <code>{blocked}</code>\n"
                            f"❌ <b>{font('Failed:')}</b> <code>{failed}</code>"
                        )
                    )
                )
            except Exception:
                pass
        await asyncio.sleep(0.05)

    duration = round(time.time() - start_time, 1)
    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Global Broadcast Completed!')}</b>"),
            bq(
                f"👥 <b>{font('Total Recipients:')}</b> <code>{total}</code>\n"
                f"✅ <b>{font('Successful:')}</b> <code>{sent}</code>\n"
                f"🚫 <b>{font('Blocked/Deleted:')}</b> <code>{blocked}</code>\n"
                f"❌ <b>{font('Failed:')}</b> <code>{failed}</code>\n"
                f"⏱️ <b>{font('Time Taken:')}</b> <code>{duration}s</code>"
            )
        ),
        reply_markup=ikb([[cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]])
    )

@Client.on_callback_query(filters.regex(r"^admin_ban_menu$"))
async def cb_ban_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)

    banned = await get_banned_users()
    lines = []
    if banned:
        for b in banned[:8]:
            uid = b.get("user_id")
            reason = b.get("reason", "Violations")
            lines.append(f"• <code>{uid}</code>: <i>{reason}</i>")
    else:
        lines.append(f"<i>{font('No users are currently banned from this bot.')}</i>")

    text = format_multi_bq(
        bq(f"<b>🔨 {font('User Blacklist & Bans')}</b>"),
        bq(
            f"👉 <b>{font('Commands:')}</b>\n"
            f"• <code>/ban &lt;user_id&gt; [reason]</code>\n"
            f"• <code>/unban &lt;user_id&gt;</code>\n\n"
            f"<b>{font('Currently Banned:')}</b>\n" + "\n".join(lines)
        )
    )
    buttons = [[cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("ban") & filters.private)
async def ban_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} Usage:</b> <code>/ban &lt;user_id&gt; [reason]</code>")))
    try:
        target_uid = int(message.command[1].strip())
    except ValueError:
        return await message.reply("Invalid user ID.")
    reason = " ".join(message.command[2:]).strip() or "Banned by administrator"
    await ban_user(target_uid, reason)
    await message.reply(
        format_multi_bq(
            bq(f"<b>🔨 {font('User Banned Successfully!')}</b>"),
            bq(f"👤 <b>User ID:</b> <code>{target_uid}</code>\n📝 <b>Reason:</b> <code>{reason}</code>")
        )
    )

@Client.on_message(filters.command("unban") & filters.private)
async def unban_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} Usage:</b> <code>/unban &lt;user_id&gt;</code>")))
    try:
        target_uid = int(message.command[1].strip())
    except ValueError:
        return await message.reply("Invalid user ID.")
    ok = await unban_user(target_uid)
    if ok:
        await message.reply(format_multi_bq(bq(f"<b>🔓 {font('User Unbanned Successfully!')}</b>"), bq(f"<code>{target_uid}</code> is now permitted to use the bot.")))
    else:
        await message.reply(f"User {target_uid} was not found in banned list.")

@Client.on_callback_query(filters.regex(r"^admin_bot_logs$"))
async def cb_bot_logs(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await cq.answer("📜 Exporting system logs...")

    proc = await asyncio.create_subprocess_shell(
        "tmux capture-pane -pt heroku_bot_run | tail -n 250",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, _ = await proc.communicate()
    log_text = stdout.decode("utf-8") if stdout else "No recent console logs recorded."

    ok_dump, d_res = await dump_to_yukiapi(f"Herk0bot Console Logs\n{'='*40}\n\n" + log_text)
    if ok_dump and "url" in d_res:
        text = format_multi_bq(
            bq(f"<b>📜 {font('Bot System Console Logs')}</b>"),
            bq(f"🌐 <b>{font('Live Log URL:')}</b> <a href='{d_res['url']}'>{d_res['url']}</a>"),
            bq(f"🔒 <i>{font('Logs dumped securely via YukiAPI.')}</i>")
        )
        buttons = [
            [cbtn(f"🌐 {font('Open Web Logs')}", url=d_res["url"], raw_text=True)],
            [cbtn(f"🔙 {font('Back to Admin Panel')}", "admin_panel_main", style="primary", raw_text=True)]
        ]
        await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.message.reply_text(f"<pre>{html.escape(log_text[-3000:])}</pre>")

@Client.on_callback_query(filters.regex(r"^admin_reboot_confirm$"))
async def cb_reboot_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Bot Reboot')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to gracefully reboot the bot engine?')}\n\n<i>{font('The bot will restart in 3 seconds.')}</i>")
    )
    buttons = [
        [cbtn(f"🔥 {font('Yes, Reboot Bot')}", "admin_reboot_execute", style="danger", raw_text=True)],
        [cbtn(f"❌ {font('Cancel')}", "admin_panel_main", style="success", raw_text=True)]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_reboot_execute$"))
async def cb_reboot_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await cq.answer("🔄 Rebooting Heroku Manager Bot...")
    await cq.message.edit_text(format_multi_bq(bq(f"⚡ <i>{font('Rebooting bot process... Bot will be back online in 3 seconds!')}</i>")))
    os.execv(sys.executable, [sys.executable] + sys.argv)
