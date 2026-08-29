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
from pyrogram import Client, filters, types
from mongo.sudo import is_sudo
from mongo.accounts import get_active_account, get_all_accounts
from mongo.apps import get_active_app
from mongo.users import register_user, is_banned, get_users_count
from mongo.system import is_maintenance_mode
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.fsub import check_fsub, build_fsub_card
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
            log_dest = config.LOG_CHANNEL or config.OWNER_ID
            if log_dest:
                total_u = await get_users_count()
                alert_text = format_multi_bq(
                    bq(f"<b>👤 {font('New User Started Bot')}</b>"),
                    bq(
                        f"👤 <b>Name:</b> {html.escape(first_name)}\n"
                        f"🎯 <b>Username:</b> @{username if username else 'None'}\n"
                        f"🪪 <b>User ID:</b> <code>{user_id}</code>\n"
                        f"📊 <b>Total Users:</b> <code>{total_u}</code>"
                    )
                )
                await client.send_message(chat_id=log_dest, text=alert_text)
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

    t_title = font("Heroku Manager Bot")
    t_user = font("User ID:")
    t_acc = font("Active Account:")
    t_app = font("Active App:")
    t_total = font("Total Accounts:")
    t_desc = font("Control your Heroku dynos, real-time logplex streams, environment variables, and 1-click deployments directly from Telegram!")

    body = format_multi_bq(
        bq(f"<b>{config.P_HEROKU} {t_title}</b>"),
        bq(
            f"👤 <b>{t_user}</b> <code>{user_id}</code>\n"
            f"🔑 <b>{t_acc}</b> {acc_display}\n"
            f"📱 <b>{t_app}</b> {app_display}\n"
            f"📊 <b>{t_total}</b> <code>{len(all_accs)}</code>",
            expandable=True
        ),
        bq(f"⚡ <i>{t_desc}</i>")
    )

    text = f"<a href='{BANNER_LINK}'>&#8203;</a>{body}"

    buttons = [
        [
            cbtn("Apps List", "apps_list:1", style="primary"),
            cbtn("Quick Deploy", "quick_deploy", style="success")
        ],
        [
            cbtn("2FA OTP Generator", "twofa_prompt", style="success"),
            cbtn("Quota Info", "account_quota", style="primary")
        ],
        [
            cbtn("Settings", "settings_main", style="primary"),
            cbtn("Help & Commands", "help_page:1", style="default")
        ]
    ]

    if is_admin:
        buttons.append([
            cbtn("👑 Admin Control Panel", "admin_panel_main", style="danger")
        ])

    return text, ikb(buttons)

HELP_PAGES = [
    {
        "title": "App Management Commands",
        "icon": "📱",
        "content": (
            "• <code>/apps</code> — Paginated inline browser of all apps\n"
            "• <code>/app &lt;app_name&gt;</code> — Dedicated app control center\n"
            "• <code>/createapp &lt;app&gt; [us/eu]</code> — Create new Heroku application\n"
            "• <code>/deploy &lt;repo_url&gt; &lt;app&gt;</code> — 1-Click GitHub repo deploy\n"
            "• <code>/renameapp &lt;old&gt; &lt;new&gt;</code> — 1-Click rename application\n"
            "• <code>/cloneapp &lt;src&gt; &lt;dest&gt;</code> — Duplicate full app configuration"
        )
    },
    {
        "title": "Dyno Control & Resource Metrics",
        "icon": "⚡",
        "content": (
            "• <code>/restart &lt;app_name&gt;</code> — Instant restart of all dynos\n"
            "• <code>/scale &lt;app&gt; &lt;0/1&gt; [type]</code> — Turn worker or web on/off\n"
            "• <code>/metrics &lt;app_name&gt;</code> — Live RAM & CPU visual load monitor\n"
            "• <code>/run &lt;app&gt; &lt;cmd&gt;</code> — One-off bash command executer\n"
            "• <b>Dyno Tiers:</b> Change size (Eco, Basic, Standard-1X, Standard-2X)"
        )
    },
    {
        "title": "Live Logs & External Drains",
        "icon": "📋",
        "content": (
            "• <code>/logs &lt;app_name&gt;</code> — Real-time live logplex stream\n"
            "• <b>Dump Logs:</b> Pushes 1000 lines to <code>yukiapi.site</code> dark web paste\n"
            "• <b>Send as .LOG:</b> Sends raw log document as Telegram file\n"
            "• <b>Errors Only:</b> Filters out noise and shows only crashes/exceptions\n"
            "• <code>/drains &lt;app&gt;</code> — Manage external syslog / Papertrail drains\n"
            "• <code>/adddrain &lt;app&gt; &lt;url&gt;</code> — Attach external log drain"
        )
    },
    {
        "title": "Config Vars & Backup Recovery",
        "icon": "⚙️",
        "content": (
            "• <code>/vars &lt;app_name&gt;</code> — View paginated config variables\n"
            "• <code>/setvar &lt;app&gt; &lt;KEY&gt; &lt;VAL&gt;</code> — Set or update variable\n"
            "• <code>/delvar &lt;app&gt; &lt;KEY&gt;</code> — Delete an environment variable\n"
            "• <code>/backup &lt;app_name&gt;</code> — Export full encrypted JSON backup\n"
            "• <b>Export .ENV:</b> 1-Click Telegram .env document backup"
        )
    },
    {
        "title": "Custom Domains & Releases",
        "icon": "🌐",
        "content": (
            "• <code>/domains &lt;app_name&gt;</code> — List custom domains & CNAME targets\n"
            "• <code>/adddomain &lt;app&gt; &lt;host&gt;</code> — Attach custom domain + SSL ACM\n"
            "• <code>/rollback &lt;app&gt; &lt;v45&gt;</code> — 1-Click rollback to past release\n"
            "• <code>/buildpacks &lt;app&gt;</code> — Manage Python, Node, Apt/FFmpeg buildpacks\n"
            "• <code>/clearcache &lt;app&gt;</code> — Purge build cache for fresh compile"
        )
    },
    {
        "title": "Accounts, SSH & Tokens",
        "icon": "🔑",
        "content": (
            "• <code>/accounts</code> — Switch active account or view linked keys\n"
            "• <code>/addacc &lt;Name&gt; &lt;KEY&gt;</code> — Link a new Heroku API Key\n"
            "• <code>/quota</code> — View monthly remaining dyno hours & % used\n"
            "• <code>/sshkeys</code> — Manage account public SSH keys for git push\n"
            "• <code>/addssh &lt;key_string&gt;</code> — Attach public SSH key\n"
            "• <code>/tokens</code> — View active API tokens & revoke sessions"
        )
    },
    {
        "title": "2FA Authenticator & Webhooks",
        "icon": "🔐",
        "content": (
            "• <code>/2fa &lt;secret&gt;</code> — Live 6-digit TOTP OTP generator\n"
            "• <code>/webhooks &lt;app&gt;</code> — Manage real-time app event webhooks\n"
            "• <code>/addwebhook &lt;app&gt; &lt;url&gt;</code> — Attach notification webhook\n"
            "• <code>/shareaddon &lt;app&gt; &lt;addon_id&gt;</code> — Attach existing database to app\n"
            "• <code>/features &lt;app&gt;</code> — Toggle runtime platform feature flags\n"
            "• <code>/invoices</code> — View monthly billing charges and paid receipts"
        )
    }
]

def build_help_page(page_idx: int) -> tuple[str, types.InlineKeyboardMarkup]:
    total_pages = len(HELP_PAGES)
    current_page = max(1, min(page_idx, total_pages))
    page_data = HELP_PAGES[current_page - 1]

    t_header = font("Heroku Bot Help & Command Center")
    t_title = font(page_data["title"])
    t_page = font(f"Category {current_page} of {total_pages}")

    text = format_multi_bq(
        bq(f"<b>❓ {t_header}</b>"),
        bq(f"{page_data['icon']} <b>{t_title}</b> ({t_page})\n\n" + page_data["content"], expandable=True),
        bq(f"💡 <i>{font('Use Next and Prev buttons below to navigate all 7 command categories:')}</i>")
    )

    nav_row = []
    if current_page > 1:
        nav_row.append(cbtn(f"⬅️ {font('Prev')}", f"help_page:{current_page - 1}", style="primary", raw_text=True))
    nav_row.append(cbtn(f"📄 {current_page}/{total_pages}", f"help_page:{current_page}", style="default", raw_text=True))
    if current_page < total_pages:
        nav_row.append(cbtn(f"{font('Next')} ➡️", f"help_page:{current_page + 1}", style="primary", raw_text=True))

    cat_row1 = [
        cbtn(f"📱 {font('Apps')}", "help_page:1", style="success" if current_page==1 else "primary", raw_text=True),
        cbtn(f"⚡ {font('Dynos')}", "help_page:2", style="success" if current_page==2 else "primary", raw_text=True),
        cbtn(f"📋 {font('Logs')}", "help_page:3", style="success" if current_page==3 else "primary", raw_text=True)
    ]
    cat_row2 = [
        cbtn(f"⚙️ {font('Vars')}", "help_page:4", style="success" if current_page==4 else "primary", raw_text=True),
        cbtn(f"🌐 {font('Domains')}", "help_page:5", style="success" if current_page==5 else "primary", raw_text=True),
        cbtn(f"🔑 {font('Accs')}", "help_page:6", style="success" if current_page==6 else "primary", raw_text=True)
    ]
    cat_row3 = [
        cbtn(f"🔐 {font('2FA & Tools')}", "help_page:7", style="success" if current_page==7 else "primary", raw_text=True)
    ]

    buttons = [
        nav_row,
        cat_row1,
        cat_row2,
        cat_row3,
        [
            cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)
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
        return await message.reply(format_multi_bq(bq(f"<b>🚫 {font('You are banned from using this bot!')}</b>")))

    if maint and not is_admin:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>🚧 {font('Maintenance Mode Active')}</b>"),
                bq(f"<i>{font('The bot is currently undergoing scheduled infrastructure upgrades. Please check back shortly!')}</i>")
            )
        )

    fsub_ok, invite_link, _ = await check_fsub(client, user_id)
    if not fsub_ok:
        text, markup = build_fsub_card(invite_link)
        return await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    asyncio.create_task(_background_register_and_notify(client, user_id, username, first_name))

    text, markup = await get_main_dashboard(user_id)
    await message.reply(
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

    text, markup = await get_main_dashboard(user_id)
    await cq.message.edit_text(
        text=text,
        reply_markup=markup,
        link_preview_options=get_link_preview_options()
    )

@Client.on_callback_query(filters.regex(r"^help_page:(\d+)$"))
async def cb_help_page(client: Client, cq: types.CallbackQuery):
    page_idx = int(cq.matches[0].group(1))
    text, markup = build_help_page(page_idx)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^(help_main|help_main:\d+|help_apps|help_dynos|help_logs|help_vars|help_accs)$"))
async def cb_help_main_alias(client: Client, cq: types.CallbackQuery):
    text, markup = build_help_page(1)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("help") & filters.private)
async def help_cmd(client: Client, message: types.Message):
    text, markup = build_help_page(1)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
