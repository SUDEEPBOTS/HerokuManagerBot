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
import asyncio
from pyrogram import Client, filters, types, errors
from mongo.sudo import is_sudo
from mongo.accounts import get_active_account, get_all_accounts
from mongo.apps import get_active_app
from mongo.users import register_user, is_banned, get_users_count
from mongo.system import is_maintenance_mode
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.fsub import check_fsub, build_fsub_card
from utils.logger import log_event
import config

BANNER_LINK = "https://yukiapi.site/file/LrHc89Wl"

def get_link_preview_options(url: str = BANNER_LINK) -> types.LinkPreviewOptions:
    return types.LinkPreviewOptions(
        is_disabled=False,
        url=url,
        prefer_large_media=True,
        show_above_text=True
    )

async def _background_register_and_notify(client: Client, user_id: int, username: str, first_name: str):
    try:
        is_new = await register_user(user_id, username, first_name)
        if is_new:
            total_u = await get_users_count()
            await log_event(client, "start", {
                "user_id": user_id,
                "first_name": first_name,
                "username": username,
                "total_users": total_u
            })
    except Exception:
        pass

async def get_main_dashboard(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    (acc_tuple, active_app, all_accs, is_admin) = await asyncio.gather(
        get_active_account(user_id),
        get_active_app(user_id),
        get_all_accounts(user_id),
        is_sudo(user_id)
    )
    api_key, acc_name, email = acc_tuple

    acc_display = f"<code>{html.escape(acc_name)}</code>" if acc_name else f"<i>{font('No Account Linked')}</i>"
    if email:
        acc_display += f" ({html.escape(email)})"

    app_display = f"<code>{html.escape(active_app)}</code>" if active_app else f"<i>{font('None (Select from Apps)')}</i>"

    t_title = font("Heroku Cloud Controller")
    t_sub = font("Enterprise Multi-Account Dyno & Log Engine")
    t_user = font("User ID:")
    t_acc = font("Active Account:")
    t_app = font("Active App:")
    t_total = font("Connected Accounts:")
    t_engine = font("Core Engine:")
    t_desc = font("Real-time dyno scaling, live logplex streaming, GitHub 1-click deploys, config vars management, and live 2FA OTPs directly from Telegram!")

    body = format_multi_bq(
        bq(f"<b>⚡ {t_title}</b>\n<i>{t_sub}</i>"),
        bq(
            f"👤 <b>{t_user}</b> <code>{user_id}</code>\n"
            f"🔑 <b>{t_acc}</b> {acc_display}\n"
            f"📱 <b>{t_app}</b> {app_display}\n"
            f"📊 <b>{t_total}</b> <code>{len(all_accs)} Linked</code>\n"
            f"🐹 <b>{t_engine}</b> <code>🟢 Optimal (Golang Native)</code>",
            expandable=True
        ),
        bq(f"🚀 <i>{t_desc}</i>")
    )

    text = f"<a href='{BANNER_LINK}'>&#8203;</a>{body}"

    buttons = [
        [
            cbtn(f"📱 {font('Apps Manager')}", "apps_list:1", style="primary", raw_text=True),
            cbtn(f"🚀 {font('Quick Deploy')}", "quick_deploy", style="success", raw_text=True)
        ],
        [
            cbtn(f"🔐 {font('2FA Authenticator')}", "twofa_prompt", style="success", raw_text=True),
            cbtn(f"📊 {font('Dyno Quota')}", "account_quota", style="primary", raw_text=True)
        ],
        [
            cbtn(f"⚙️ {font('Settings')}", "settings_main", style="primary", raw_text=True),
            cbtn(f"❓ {font('Help & Commands')}", "help_main_grid", style="default", raw_text=True)
        ]
    ]

    if is_admin:
        buttons.append([
            cbtn(f"👑 {font('Admin Control Panel')}", "admin_panel_main", style="danger", raw_text=True)
        ])

    return text, ikb(buttons)

HELP_MODULES = {
    "apps": {
        "title": "Application Management",
        "icon": "📱",
        "btn_title": "Apps",
        "content": (
            "• <code>/apps</code> — Paginated inline browser of all apps\n"
            "• <code>/app &lt;app_name&gt;</code> — Dedicated app control center\n"
            "• <code>/createapp &lt;app&gt; [us/eu]</code> — Create new Heroku application\n"
            "• <code>/deploy &lt;repo_url&gt; &lt;app&gt;</code> — 1-Click GitHub repo deploy\n"
            "• <code>/renameapp &lt;old&gt; &lt;new&gt;</code> — 1-Click rename application\n"
            "• <code>/cloneapp &lt;src&gt; &lt;dest&gt;</code> — Duplicate full app configuration\n"
            "• <code>/backup &lt;app_name&gt;</code> — Encrypted JSON backup archive"
        )
    },
    "dynos": {
        "title": "Dyno Control & Resource Metrics",
        "icon": "⚡",
        "btn_title": "Dynos",
        "content": (
            "• <code>/restart &lt;app_name&gt;</code> — Instant restart of all dynos\n"
            "• <code>/scale &lt;app&gt; &lt;0/1&gt; [type]</code> — Turn worker or web on/off\n"
            "• <code>/metrics &lt;app_name&gt;</code> — Live RAM & CPU visual load monitor\n"
            "• <code>/run &lt;app&gt; &lt;cmd&gt;</code> — One-off bash command executer\n"
            "• <b>Dyno Tiers:</b> Eco, Basic, Standard-1X, Standard-2X sizing"
        )
    },
    "logs": {
        "title": "Live Logs & External Drains",
        "icon": "📋",
        "btn_title": "Logs",
        "content": (
            "• <code>/logs &lt;app_name&gt;</code> — Real-time live logplex stream\n"
            "• <b>Dump Logs:</b> Pushes 1000 lines to YukiAPI dark web paste\n"
            "• <b>Send as .LOG:</b> Sends raw log document as Telegram file\n"
            "• <b>Errors Only:</b> Filters out noise and shows only crashes/exceptions\n"
            "• <code>/drains &lt;app&gt;</code> — Manage external syslog / Papertrail drains\n"
            "• <code>/adddrain &lt;app&gt; &lt;url&gt;</code> — Attach external log drain"
        )
    },
    "vars": {
        "title": "Config Vars & Environment",
        "icon": "⚙️",
        "btn_title": "Vars",
        "content": (
            "• <code>/vars &lt;app_name&gt;</code> — View paginated config variables\n"
            "• <code>/setvar &lt;app&gt; &lt;KEY&gt; &lt;VAL&gt;</code> — Set or update variable\n"
            "• <code>/delvar &lt;app&gt; &lt;KEY&gt;</code> — Delete an environment variable\n"
            "• <b>Export .ENV:</b> 1-Click Telegram .env document backup"
        )
    },
    "domains": {
        "title": "Custom Domains & Releases",
        "icon": "🌐",
        "btn_title": "Domains",
        "content": (
            "• <code>/domains &lt;app_name&gt;</code> — List custom domains & CNAME targets\n"
            "• <code>/adddomain &lt;app&gt; &lt;host&gt;</code> — Attach custom domain + SSL ACM\n"
            "• <code>/rollback &lt;app&gt; &lt;v45&gt;</code> — 1-Click rollback to past release\n"
            "• <code>/buildpacks &lt;app&gt;</code> — Manage Python, Node, FFmpeg buildpacks\n"
            "• <code>/clearcache &lt;app&gt;</code> — Purge build cache for fresh compile"
        )
    },
    "accs": {
        "title": "Accounts, SSH & Tokens",
        "icon": "🔑",
        "btn_title": "Accounts",
        "content": (
            "• <code>/accounts</code> — Switch active account or view linked keys\n"
            "• <code>/addacc &lt;Name&gt; &lt;KEY&gt;</code> — Link a new Heroku API Key\n"
            "• <code>/quota</code> — View monthly remaining dyno hours & % used\n"
            "• <code>/sshkeys</code> — Manage account public SSH keys for git push\n"
            "• <code>/addssh &lt;key_string&gt;</code> — Attach public SSH key\n"
            "• <code>/tokens</code> — View active API tokens & revoke sessions"
        )
    },
    "tools": {
        "title": "2FA Authenticator & Webhooks",
        "icon": "🔐",
        "btn_title": "2FA & Tools",
        "content": (
            "• <code>/2fa &lt;secret&gt;</code> — Live 6-digit TOTP OTP generator\n"
            "• <code>/webhooks &lt;app&gt;</code> — Manage real-time app event webhooks\n"
            "• <code>/addwebhook &lt;app&gt; &lt;url&gt;</code> — Attach notification webhook\n"
            "• <code>/shareaddon &lt;app&gt; &lt;addon_id&gt;</code> — Attach database to app\n"
            "• <code>/features &lt;app&gt;</code> — Toggle runtime platform feature flags\n"
            "• <code>/invoices</code> — View monthly billing charges and receipts"
        )
    },
    "admin": {
        "title": "Super Admin & Owner Suite",
        "icon": "👑",
        "btn_title": "Admin",
        "content": (
            "• <code>/admin</code> — Enterprise owner control dashboard\n"
            "• <code>/broadcast [pin]</code> — Global broadcast with live delivery status\n"
            "• <code>/setfsub &lt;channel&gt;</code> — Set required Must Join channel\n"
            "• <code>/setlog &lt;channel_id&gt;</code> — Configure real-time event logger\n"
            "• <code>/allinfo</code> — Master database members & Heroku keys inspector\n"
            "• <code>/ban &lt;uid&gt;</code> & <code>/unban &lt;uid&gt;</code> — User blacklist manager"
        )
    }
}

def build_help_grid_menu() -> tuple[str, types.InlineKeyboardMarkup]:
    t_header = font("Heroku Bot Help & Command Center")
    t_desc = font("Welcome to the Help Center! Tap any category button below to explore commands, features, and usage guides:")

    text = format_multi_bq(
        bq(f"<b>❓ {t_header}</b>"),
        bq(f"💡 <i>{t_desc}</i>")
    )

    buttons = [
        [
            cbtn(f"📱 {font('Apps')}", "help_mod:apps", style="primary", raw_text=True),
            cbtn(f"⚡ {font('Dynos')}", "help_mod:dynos", style="primary", raw_text=True),
            cbtn(f"📋 {font('Logs')}", "help_mod:logs", style="primary", raw_text=True)
        ],
        [
            cbtn(f"⚙️ {font('Vars')}", "help_mod:vars", style="primary", raw_text=True),
            cbtn(f"🌐 {font('Domains')}", "help_mod:domains", style="primary", raw_text=True),
            cbtn(f"🔑 {font('Accounts')}", "help_mod:accs", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🔐 {font('2FA Tools')}", "help_mod:tools", style="primary", raw_text=True),
            cbtn(f"👑 {font('Admin Suite')}", "help_mod:admin", style="danger", raw_text=True)
        ],
        [
            cbtn(f"📖 {font('Interactive User Guide')}", "guide_main", style="success", raw_text=True),
            cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="default", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

def build_help_module_card(mod_key: str) -> tuple[str, types.InlineKeyboardMarkup]:
    mod_data = HELP_MODULES.get(mod_key, HELP_MODULES["apps"])
    t_title = font(mod_data["title"])

    text = format_multi_bq(
        bq(f"<b>{mod_data['icon']} {t_title}</b>"),
        bq(mod_data["content"], expandable=True),
        bq(f"💡 <i>{font('Use buttons below to return to the Help Menu or Main Dashboard:')}</i>")
    )

    buttons = [
        [
            cbtn(f"🔙 {font('Back to Help Menu')}", "help_main_grid", style="primary", raw_text=True),
            cbtn(f"📖 {font('User Guide')}", "guide_main", style="success", raw_text=True)
        ],
        [
            cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["start", "dashboard"]) & filters.private)
async def start_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    first_name = message.from_user.first_name or "User"
    username = message.from_user.username or ""

    banned, maint, is_admin = await asyncio.gather(
        is_banned(user_id),
        is_maintenance_mode(),
        is_sudo(user_id)
    )

    if banned:
        return await client.send_message(
            chat_id=message.chat.id,
            text=format_multi_bq(bq(f"<b>🚫 {font('You are banned from using this bot!')}</b>"))
        )

    if maint and not is_admin:
        return await client.send_message(
            chat_id=message.chat.id,
            text=format_multi_bq(
                bq(f"<b>🚧 {font('Maintenance Mode Active')}</b>"),
                bq(f"<i>{font('The bot is currently undergoing scheduled infrastructure upgrades. Please check back shortly!')}</i>")
            )
        )

    fsub_ok, invite_link, _ = await check_fsub(client, user_id)
    if not fsub_ok:
        text, markup = build_fsub_card(invite_link)
        return await client.send_message(
            chat_id=message.chat.id,
            text=text,
            reply_markup=markup,
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    asyncio.create_task(_background_register_and_notify(client, user_id, username, first_name))

    text, markup = await get_main_dashboard(user_id)
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=get_link_preview_options()
    )

@Client.on_callback_query(filters.regex(r"^fsub_retry$"))
async def cb_fsub_retry(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    fsub_ok, invite_link, _ = await check_fsub(client, user_id)
    if not fsub_ok:
        await cq.answer("⚠️ You have not joined our channel yet! Please join first.", show_alert=True)
        text, markup = build_fsub_card(invite_link)
        try:
            await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
        except Exception:
            pass
        return

    await cq.answer("✅ Thank you for joining! Access granted.", show_alert=False)
    text, markup = await get_main_dashboard(user_id)
    await cq.message.edit_text(
        text=text,
        reply_markup=markup,
        link_preview_options=get_link_preview_options()
    )

@Client.on_callback_query(filters.regex(r"^dashboard_main$"))
async def cb_dashboard(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if await is_banned(user_id):
        return await cq.answer("🚫 You are banned from using this bot!", show_alert=True)

    await cq.answer()
    text, markup = await get_main_dashboard(user_id)
    try:
        await cq.message.edit_text(
            text=text,
            reply_markup=markup,
            link_preview_options=get_link_preview_options()
        )
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^(help_main_grid|help_main|help_page:1)$"))
async def cb_help_main_grid(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_help_grid_menu()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^help_mod:(.+)$"))
async def cb_help_mod(client: Client, cq: types.CallbackQuery):
    mod_key = cq.matches[0].group(1)
    await cq.answer()
    text, markup = build_help_module_card(mod_key)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^help_page:(\d+)$"))
async def cb_help_page_fallback(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_help_grid_menu()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_message(filters.command("help") & filters.private)
async def help_cmd(client: Client, message: types.Message):
    text, markup = build_help_grid_menu()
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )
