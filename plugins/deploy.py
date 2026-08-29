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
import uuid
import asyncio
import aiohttp
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.logger import log_event
import config

_DEPLOY_SESSIONS = {}
_USER_DEPLOY_STEP = {}

POPULAR_TEMPLATES = [
    {
        "title": "AnonXMusic (Kurigram Music Bot)",
        "repo": "https://github.com/TeamYukki/YukkiMusicBot",
        "desc": "High-performance Telegram Voice Chat music streaming engine.",
        "icon": "🎵"
    },
    {
        "title": "Telegram String Session Generator",
        "repo": "https://github.com/TeamYukki/YukkiSessionGenerator",
        "desc": "Web & bot based Pyrogram & Telethon string generator.",
        "icon": "🔑"
    },
    {
        "title": "File Store Sharing Robot",
        "repo": "https://github.com/CodeXBotz/File-Sharing-Bot",
        "desc": "Auto-filter and persistent media file storing bot.",
        "icon": "📁"
    },
    {
        "title": "Telegram Userbot (Pyrogram)",
        "repo": "https://github.com/UsergeTeam/Userge",
        "desc": "Pluggable telegram userbot with 150+ modules.",
        "icon": "⚡"
    }
]

async def build_quick_deploy_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("Heroku Quick 1-Click Deployer")
    t_desc = font("Deploy any GitHub repository directly to your Heroku account with auto app creation, buildpacks, and dyno startup:")

    text = format_multi_bq(
        bq(f"<b>🚀 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(f"👉 <i>{font('Select a popular template below, or deploy a custom GitHub URL:')}</i>")
    )

    rows = []
    for idx, tmpl in enumerate(POPULAR_TEMPLATES):
        rows.append([
            cbtn(f"{tmpl['icon']} {tmpl['title'][:22]}", f"deploy_tmpl:{idx}", style="primary", raw_text=True)
        ])

    rows.append([
        cbtn("🔗 Deploy Custom GitHub URL", "deploy_custom_url", style="success")
    ])
    rows.append([
        cbtn("🔙 Back to Dashboard", "dashboard_main", style="danger")
    ])
    return text, ikb(rows)

def build_branch_selection_menu(session_id: str, repo_url: str) -> tuple[str, types.InlineKeyboardMarkup]:
    repo_name = repo_url.replace("https://github.com/", "")
    t_title = font("Select Target Git Branch")
    text = format_multi_bq(
        bq(f"<b>🌿 {t_title}</b>"),
        bq(f"📦 <b>{font('Repository:')}</b> <code>{repo_name}</code>\n\n<i>{font('Choose which branch to deploy:')}</i>")
    )
    buttons = [
        [
            cbtn("main", f"deploy_br:{session_id}:main", style="primary"),
            cbtn("master", f"deploy_br:{session_id}:master", style="primary")
        ],
        [
            cbtn("dev", f"deploy_br:{session_id}:dev", style="primary"),
            cbtn("staging", f"deploy_br:{session_id}:staging", style="primary")
        ],
        [
            cbtn("Cancel", "quick_deploy", style="danger")
        ]
    ]
    return text, ikb(buttons)

def build_region_selection_menu(session_id: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("Select Cloud Region")
    text = format_multi_bq(
        bq(f"<b>🌐 {t_title}</b>"),
        bq(f"<i>{font('Choose geographical server location for your new app:')}</i>")
    )
    buttons = [
        [
            cbtn("🇺🇸 United States (US)", f"deploy_reg:{session_id}:us", style="primary"),
            cbtn("🇪🇺 Europe (EU)", f"deploy_reg:{session_id}:eu", style="primary")
        ],
        [cbtn("Cancel", "quick_deploy", style="danger")]
    ]
    return text, ikb(buttons)

def build_deploy_confirm_menu(session_id: str) -> tuple[str, types.InlineKeyboardMarkup]:
    sess = _DEPLOY_SESSIONS.get(session_id, {})
    repo = sess.get("repo_url", "").replace("https://github.com/", "")
    branch = sess.get("branch", "main")
    region = sess.get("region", "us").upper()
    app_name = sess.get("app_name", "Auto-Generate")

    t_title = font("Confirm App Deployment")
    text = format_multi_bq(
        bq(f"<b>🚀 {t_title}</b>"),
        bq(
            f"📦 <b>{font('Repository:')}</b> <code>{repo}</code>\n"
            f"🌿 <b>{font('Branch:')}</b> <code>{branch}</code>\n"
            f"🌐 <b>{font('Region:')}</b> <code>{region}</code>\n"
            f"📱 <b>{font('App Name:')}</b> <code>{app_name}</code>"
        ),
        bq(f"⚡ <i>{font('Click start to create the app and trigger buildpack compile on Heroku:')}</i>")
    )
    buttons = [
        [cbtn("🚀 Start Deployment", f"deploy_start_now:{session_id}", style="success")],
        [cbtn("Cancel", "quick_deploy", style="danger")]
    ]
    return text, ikb(buttons)

async def execute_heroku_deploy(client: Client, cq: types.CallbackQuery, session_id: str):
    user_id = cq.from_user.id
    first_name = cq.from_user.first_name or "User"
    username = cq.from_user.username or ""
    sess = _DEPLOY_SESSIONS.get(session_id)
    if not sess:
        return await cq.answer("⚠️ Deployment session expired! Please start again.", show_alert=True)

    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        return await cq.answer("❌ No active Heroku account found!", show_alert=True)

    client_api = HerokuAPI(api_key)
    repo_url = sess["repo_url"]
    branch = sess.get("branch", "main")
    region = sess.get("region", "us")
    chosen_name = sess.get("app_name")

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(f"⏳ <b>Step 1/3:</b> {font('Creating Heroku application container...')}")
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    created_app_name = chosen_name
    if not created_app_name:
        gen_prefix = "app-" + str(uuid.uuid4())[:6]
        ok_app, res_app = await client_api.create_app(name=gen_prefix, region=region)
        if not ok_app or not isinstance(res_app, dict) or "name" not in res_app:
            ok_app, res_app = await client_api.create_app(region=region)
            if not ok_app or not isinstance(res_app, dict) or "name" not in res_app:
                return await cq.message.edit_text(
                    format_multi_bq(
                        bq(f"<b>{config.P_CROSS} {font('App Creation Failed')}</b>"),
                        bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_app))}</code>")
                    ),
                    reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
                    link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                )
        created_app_name = res_app["name"]
    else:
        ok_app, res_app = await client_api.create_app(name=created_app_name, region=region)
        if not ok_app:
            return await cq.message.edit_text(
                format_multi_bq(
                    bq(f"<b>{config.P_CROSS} {font('App Creation Failed')}</b>"),
                    bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_app))}</code>\n\n<i>App name may already be taken on Heroku.</i>")
                ),
                reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
                link_preview_options=types.LinkPreviewOptions(is_disabled=True)
            )

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(
                f"✅ <b>Step 1/3:</b> Created app <code>{created_app_name}</code>\n"
                f"⏳ <b>Step 2/3:</b> {font('Creating source tarball & uploading buildpack...')}"
            )
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    tarball_url = f"{repo_url}/archive/refs/heads/{branch}.tar.gz"

    ok_source, source_resp = await client_api.create_source_blob()
    if not ok_source or not isinstance(source_resp, dict) or "source_blob" not in source_resp:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Source Blob Creation Failed')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(source_resp))}</code>")
            ),
            reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    put_url = source_resp["source_blob"]["put_url"]
    get_url = source_resp["source_blob"]["get_url"]

    try:
        async with aiohttp.ClientSession() as http_sess:
            async with http_sess.get(tarball_url, timeout=aiohttp.ClientTimeout(total=30)) as tar_resp:
                if tar_resp.status != 200:
                    return await cq.message.edit_text(
                        format_multi_bq(
                            bq(f"<b>{config.P_CROSS} {font('Git Tarball Download Failed')}</b>"),
                            bq(f"⚠️ Could not download <code>{branch}</code> branch archive from GitHub (HTTP {tar_resp.status}).")
                        ),
                        reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
                        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                    )
                tar_bytes = await tar_resp.read()

            async with http_sess.put(put_url, data=tar_bytes, timeout=aiohttp.ClientTimeout(total=45)) as put_resp:
                if put_resp.status not in (200, 201):
                    return await cq.message.edit_text(
                        format_multi_bq(
                            bq(f"<b>{config.P_CROSS} {font('Heroku S3 Upload Failed')}</b>"),
                            bq(f"⚠️ S3 Storage returned HTTP {put_resp.status}.")
                        ),
                        reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
                        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                    )
    except Exception as e:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Network Error During Upload')}</b>"),
                bq(f"⚠️ <code>{html.escape(str(e))}</code>")
            ),
            reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(
                f"✅ <b>Step 1/3:</b> Created app <code>{created_app_name}</code>\n"
                f"✅ <b>Step 2/3:</b> Uploaded GitHub code archive\n"
                f"⏳ <b>Step 3/3:</b> {font('Triggering Heroku build engine...')}"
            )
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    ok_build, build_resp = await client_api.create_build(created_app_name, source_url=get_url, version=f"{branch} (via HerokuBot)")
    if not ok_build or not isinstance(build_resp, dict) or "id" not in build_resp:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Build Trigger Failed')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(build_resp))}</code>")
            ),
            reply_markup=ikb([[cbtn("Back", "quick_deploy", style="danger")]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    build_id = build_resp["id"]

    await log_event(client, "deploy", {
        "user_id": user_id,
        "first_name": first_name,
        "username": username,
        "app_name": created_app_name,
        "repo": repo_url,
        "branch": branch,
        "region": region
    })

    t_succ = font("Deployment Dispatched Successfully!")
    t_app = font("Heroku App:")
    t_bid = font("Build ID:")
    t_br = font("Branch:")

    text = format_multi_bq(
        bq(f"<b>{config.P_CHECK} {t_succ}</b>"),
        bq(
            f"📱 <b>{t_app}</b> <code>{created_app_name}</code>\n"
            f"🌿 <b>{t_br}</b> <code>{branch}</code>\n"
            f"🆔 <b>{t_bid}</b> <code>{build_id[:16]}...</code>\n"
            f"🟢 <b>Status:</b> Compiling buildpack..."
        ),
        bq(f"📋 <i>{font('You can stream live build & runtime logs using the buttons below:')}</i>")
    )

    buttons = [
        [cbtn("📱 Open App Dashboard", f"app_view:{created_app_name}", style="success")],
        [
            cbtn("📋 Stream Live Logs", f"app_logs:{created_app_name}", style="primary"),
            cbtn("⚙️ Config Vars", f"app_vars_pag:{created_app_name}:1", style="primary")
        ],
        [cbtn("🏠 Main Dashboard", "dashboard_main", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    _DEPLOY_SESSIONS.pop(session_id, None)

@Client.on_callback_query(filters.regex(r"^quick_deploy$"))
async def cb_quick_deploy(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_quick_deploy_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_tmpl:(\d+)$"))
async def cb_deploy_tmpl(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    tmpl_idx = int(cq.matches[0].group(1))
    tmpl = POPULAR_TEMPLATES[tmpl_idx]

    session_id = str(uuid.uuid4())[:8]
    _DEPLOY_SESSIONS[session_id] = {
        "user_id": user_id,
        "repo_url": tmpl["repo"],
        "region": "us",
        "branch": "main"
    }
    text, markup = build_region_selection_menu(session_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_custom_url$"))
async def cb_deploy_custom(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    _USER_DEPLOY_STEP[user_id] = "awaiting_repo"

    text = format_multi_bq(
        bq(f"<b>🔗 {font('Deploy Custom GitHub Repository')}</b>"),
        bq(
            f"👉 <b>{font('Send the GitHub repository URL in this chat now:')}</b>\n\n"
            f"<i>Example:</i>\n"
            f"<code>https://github.com/TeamYukki/YukkiMusicBot</code>"
        )
    )
    buttons = [[cbtn("Cancel", "quick_deploy", style="danger")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_br:(.+?):(.+)$"))
async def cb_deploy_branch(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    branch = cq.matches[0].group(2)
    if session_id in _DEPLOY_SESSIONS:
        _DEPLOY_SESSIONS[session_id]["branch"] = branch
    text, markup = build_region_selection_menu(session_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_reg:(.+?):(.+)$"))
async def cb_deploy_region(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    region = cq.matches[0].group(2)
    if session_id in _DEPLOY_SESSIONS:
        _DEPLOY_SESSIONS[session_id]["region"] = region
    text, markup = build_deploy_confirm_menu(session_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_start_now:(.+)$"))
async def cb_deploy_start(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    await execute_heroku_deploy(client, cq, session_id)

@Client.on_message(filters.command("deploy") & filters.private)
async def deploy_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) > 1:
        repo_url = message.command[1].strip()
        app_name = message.command[2].strip() if len(message.command) > 2 else None
        if repo_url.startswith("https://github.com/"):
            session_id = str(uuid.uuid4())[:8]
            _DEPLOY_SESSIONS[session_id] = {
                "user_id": user_id,
                "repo_url": repo_url,
                "app_name": app_name,
                "region": "us",
                "branch": "main"
            }
            text, markup = build_deploy_confirm_menu(session_id)
            return await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    text, markup = await build_quick_deploy_menu(user_id)
    await message.reply(text, reply_markup=markup)

@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo", "2fa", "totp", "otp"]))
async def deploy_wizard_text_listener(client: Client, message: types.Message):
    user_id = message.from_user.id
    raw_text = message.text.strip()

    if raw_text.startswith("https://github.com/") or _USER_DEPLOY_STEP.get(user_id) == "awaiting_repo":
        if raw_text.startswith("https://github.com/"):
            repo_url = raw_text.rstrip("/")
            _USER_DEPLOY_STEP.pop(user_id, None)
            session_id = str(uuid.uuid4())[:8]
            _DEPLOY_SESSIONS[session_id] = {
                "user_id": user_id,
                "repo_url": repo_url,
                "region": "us"
            }
            text, markup = build_branch_selection_menu(session_id, repo_url)
            return await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    current_step = _USER_DEPLOY_STEP.get(user_id, "")
    if current_step.startswith("awaiting_appname:"):
        session_id = current_step.replace("awaiting_appname:", "")
        if session_id in _DEPLOY_SESSIONS:
            app_name = "".join(c for c in raw_text.lower() if c.isalnum() or c == "-")
            _DEPLOY_SESSIONS[session_id]["app_name"] = app_name
            _USER_DEPLOY_STEP.pop(user_id, None)
            text, markup = build_deploy_confirm_menu(session_id)
            return await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    message.continue_propagation()
