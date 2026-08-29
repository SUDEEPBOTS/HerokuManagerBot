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
import math
import io
import zipfile
import tarfile
from pyrogram import Client, filters, types, errors
from mongo.accounts import get_active_account
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.logger import log_event
import config

_DEPLOY_SESSIONS = {}
_USER_DEPLOY_STEP = {}

GITHUB_CATALOGUE = [
    {
        "title": "Yukki Music Bot",
        "repo": "https://github.com/TeamYukki/YukkiMusicBot",
        "desc": "High-performance Telegram Voice Chat music streaming engine.",
        "icon": "🎵",
        "branch": "master"
    },
    {
        "title": "AnonX Music Bot",
        "repo": "https://github.com/AnonymousX1025/AnonXMusic",
        "desc": "Feature-rich Telegram VC group music streaming robot.",
        "icon": "🎧",
        "branch": "master"
    },
    {
        "title": "String Session Generator",
        "repo": "https://github.com/TeamYukki/YukkiSessionGenerator",
        "desc": "Web & bot based Pyrogram & Telethon string generator.",
        "icon": "🔑",
        "branch": "main"
    },
    {
        "title": "File Store Sharing Robot",
        "repo": "https://github.com/CodeXBotz/File-Sharing-Bot",
        "desc": "Auto-filter and persistent media file storing bot.",
        "icon": "📁",
        "branch": "main"
    },
    {
        "title": "Telegram Userbot (Pyrogram)",
        "repo": "https://github.com/UsergeTeam/Userge",
        "desc": "Pluggable telegram userbot with 150+ modules.",
        "icon": "⚡",
        "branch": "master"
    },
    {
        "title": "Auto Filter Movie Bot",
        "repo": "https://github.com/EvaMariaTG/EvaMaria",
        "desc": "Channel search and auto-reply inline filter engine.",
        "icon": "🎬",
        "branch": "master"
    },
    {
        "title": "Video Stream & Call Bot",
        "repo": "https://github.com/TeamYukki/YukkiVideoStream",
        "desc": "Live video calling & media streaming into group VCs.",
        "icon": "📹",
        "branch": "master"
    },
    {
        "title": "ChatGPT Telegram Robot",
        "repo": "https://github.com/yokonsan/chatgpt-telegram-bot",
        "desc": "OpenAI ChatGPT and DALL-E image generating assistant.",
        "icon": "🤖",
        "branch": "main"
    },
    {
        "title": "Group Management Robot",
        "repo": "https://github.com/PaulSonOfLars/tgbot",
        "desc": "Supergroup administration, antispam, and filters bot.",
        "icon": "🛡️",
        "branch": "master"
    },
    {
        "title": "URL File Uploader Robot",
        "repo": "https://github.com/SpEcHiDe/AnyDLBot",
        "desc": "Direct HTTP URL to Telegram document downloader.",
        "icon": "📥",
        "branch": "master"
    },
    {
        "title": "Telegram File Stream Web",
        "repo": "https://github.com/TG-FileStreamBot/FileStreamBot",
        "desc": "Instant web download links for telegram files.",
        "icon": "🌐",
        "branch": "main"
    },
    {
        "title": "Telegraph Image Uploader",
        "repo": "https://github.com/Sandeep1702/Telegram-Telegraph-Uploader",
        "desc": "Photo to telegra.ph permanent web link converter.",
        "icon": "🖼️",
        "branch": "main"
    }
]

def build_github_repos_page(page: int = 1, target_app: str = "") -> tuple[str, types.InlineKeyboardMarkup]:
    per_page = 4
    total_items = len(GITHUB_CATALOGUE)
    total_pages = max(1, math.ceil(total_items / per_page))
    cur_page = max(1, min(page, total_pages))

    start_idx = (cur_page - 1) * per_page
    page_items = GITHUB_CATALOGUE[start_idx:start_idx + per_page]

    t_title = font("Deployment Engine & Repositories")
    t_desc = font("Select any pre-configured GitHub repository below, upload a private ZIP file, or deploy custom git URL:")

    app_banner = f"\n📱 <b>{font('Target App:')}</b> <code>{target_app}</code>" if target_app else ""

    text = format_multi_bq(
        bq(f"<b>🚀 {t_title}</b>{app_banner}"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(f"👉 <i>{font('Page')} {cur_page}/{total_pages} — {font('Tap a repository or choose a deployment method:')}</i>")
    )

    rows = []
    for idx_offset, item in enumerate(page_items):
        actual_idx = start_idx + idx_offset
        cb_data = f"deploy_repo_pick:{actual_idx}:{target_app}" if target_app else f"deploy_repo_pick:{actual_idx}"
        rows.append([
            cbtn(f"{item['icon']} {font(item['title'])}", cb_data, style="primary", raw_text=True)
        ])

    # Pagination navigation row
    prev_p = cur_page - 1
    next_p = cur_page + 1
    app_param = f":{target_app}" if target_app else ""

    nav_row = []
    if prev_p >= 1:
        nav_row.append(cbtn(f"⬅️ {font('Prev')}", f"deploy_gh_page:{prev_p}{app_param}", style="primary", raw_text=True))
    else:
        nav_row.append(cbtn("⏹️", "noop", style="default", raw_text=True))

    nav_row.append(cbtn(f"📄 {cur_page}/{total_pages}", "noop", style="default", raw_text=True))

    if next_p <= total_pages:
        nav_row.append(cbtn(f"{font('Next')} ➡️", f"deploy_gh_page:{next_p}{app_param}", style="primary", raw_text=True))
    else:
        nav_row.append(cbtn("⏹️", "noop", style="default", raw_text=True))

    rows.append(nav_row)

    custom_cb = f"deploy_custom_url:{target_app}" if target_app else "deploy_custom_url"
    zip_cb = f"deploy_zip_prompt:{target_app}" if target_app else "deploy_zip_prompt"
    cli_cb = f"deploy_git_cli_info:{target_app}" if target_app else "deploy_git_cli_info"

    rows.append([
        cbtn(f"🔗 {font('Custom Git URL')}", custom_cb, style="success", raw_text=True),
        cbtn(f"📦 {font('Upload ZIP File')}", zip_cb, style="primary", raw_text=True)
    ])
    rows.append([
        cbtn(f"💻 {font('Git CLI Push Info')}", cli_cb, style="default", raw_text=True),
        cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)
    ])

    return text, ikb(rows)

def build_branch_selection_menu(session_id: str, repo_url: str) -> tuple[str, types.InlineKeyboardMarkup]:
    repo_name = repo_url.replace("https://github.com/", "")
    sess = _DEPLOY_SESSIONS.get(session_id, {})
    app_name = sess.get("app_name", "")

    t_title = font("Select Target Git Branch")
    app_info = f"\n📱 <b>{font('Target App:')}</b> <code>{app_name}</code>" if app_name else ""

    text = format_multi_bq(
        bq(f"<b>🌿 {t_title}</b>{app_info}"),
        bq(f"📦 <b>{font('Repository:')}</b> <code>{repo_name}</code>\n\n<i>{font('Choose which branch to deploy:')}</i>")
    )
    buttons = [
        [
            cbtn("main", f"deploy_br:{session_id}:main", style="primary", raw_text=True),
            cbtn("master", f"deploy_br:{session_id}:master", style="primary", raw_text=True)
        ],
        [
            cbtn("dev", f"deploy_br:{session_id}:dev", style="primary", raw_text=True),
            cbtn("staging", f"deploy_br:{session_id}:staging", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🔙 {font('Back to Repos')}", "quick_deploy", style="danger", raw_text=True)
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
            cbtn("🇺🇸 United States (US)", f"deploy_reg:{session_id}:us", style="primary", raw_text=True),
            cbtn("🇪🇺 Europe (EU)", f"deploy_reg:{session_id}:eu", style="primary", raw_text=True)
        ],
        [cbtn(f"❌ {font('Cancel')}", "quick_deploy", style="danger", raw_text=True)]
    ]
    return text, ikb(buttons)

def build_deploy_confirm_menu(session_id: str) -> tuple[str, types.InlineKeyboardMarkup]:
    sess = _DEPLOY_SESSIONS.get(session_id, {})
    repo = sess.get("repo_url", "").replace("https://github.com/", "")
    branch = sess.get("branch", "main")
    region = sess.get("region", "us").upper()
    app_name = sess.get("app_name") or "Auto-Generate New App"

    t_title = font("Confirm App Deployment")
    text = format_multi_bq(
        bq(f"<b>🚀 {t_title}</b>"),
        bq(
            f"📦 <b>{font('Repository:')}</b> <code>{repo}</code>\n"
            f"🌿 <b>{font('Branch:')}</b> <code>{branch}</code>\n"
            f"🌐 <b>{font('Region:')}</b> <code>{region}</code>\n"
            f"📱 <b>{font('Target App:')}</b> <code>{app_name}</code>"
        ),
        bq(f"⚡ <i>{font('Click start to trigger buildpack compilation & startup on Heroku:')}</i>")
    )
    buttons = [
        [cbtn(f"🚀 {font('Start Deployment')}", f"deploy_start_now:{session_id}", style="success", raw_text=True)],
        [cbtn(f"❌ {font('Cancel')}", "quick_deploy", style="danger", raw_text=True)]
    ]
    return text, ikb(buttons)

def convert_zip_to_targz(zip_bytes: bytes) -> bytes:
    """Converts a zip file in memory to a .tar.gz format accepted by Heroku Source Blobs"""
    zip_buffer = io.BytesIO(zip_bytes)
    tar_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'r') as zf:
        with tarfile.open(fileobj=tar_buffer, mode='w:gz') as tf:
            for zip_info in zf.infolist():
                if zip_info.filename.endswith('/'):
                    continue
                file_data = zf.read(zip_info.filename)
                tar_info = tarfile.TarInfo(name=zip_info.filename)
                tar_info.size = len(file_data)
                tar_info.mtime = int(zip_info.date_time[0]) if zip_info.date_time else 0
                tar_info.mode = 0o755 if zip_info.filename.endswith(('.sh', '.py')) else 0o644
                tf.addfile(tar_info, io.BytesIO(file_data))

    tar_buffer.seek(0)
    return tar_buffer.getvalue()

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
    repo_url = sess.get("repo_url", "")
    branch = sess.get("branch", "main")
    region = sess.get("region", "us")
    chosen_name = sess.get("app_name")

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(f"⏳ <b>Step 1/3:</b> {font('Configuring Heroku application container...')}")
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    created_app_name = chosen_name
    if not created_app_name:
        gen_prefix = "app-" + str(uuid.uuid4())[:6]
        ok_app, res_app = await client_api.create_app(app_name=gen_prefix, region=region, stack="heroku-24")
        if not ok_app or not isinstance(res_app, dict) or "name" not in res_app:
            ok_app, res_app = await client_api.create_app(region=region, stack="heroku-24")
            if not ok_app or not isinstance(res_app, dict) or "name" not in res_app:
                return await cq.message.edit_text(
                    format_multi_bq(
                        bq(f"<b>{config.P_CROSS} {font('App Creation Failed')}</b>"),
                        bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_app))}</code>")
                    ),
                    reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
                    link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                )
        created_app_name = res_app["name"]

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(
                f"✅ <b>Step 1/3:</b> Container <code>{created_app_name}</code> ready\n"
                f"⏳ <b>Step 2/3:</b> {font('Downloading code & uploading to Heroku S3...')}"
            )
        ),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

    ok_source, source_resp = await client_api.create_source_blob()
    if not ok_source or not isinstance(source_resp, dict) or "source_blob" not in source_resp:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Source Blob Creation Failed')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(source_resp))}</code>")
            ),
            reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    put_url = source_resp["source_blob"]["put_url"]
    get_url = source_resp["source_blob"]["get_url"]

    # Download from Git repo or use in-memory tarball
    if "custom_tar_bytes" in sess:
        tar_bytes = sess["custom_tar_bytes"]
    else:
        tarball_url = f"{repo_url}/archive/refs/heads/{branch}.tar.gz"
        try:
            async with aiohttp.ClientSession() as http_sess:
                async with http_sess.get(tarball_url, timeout=aiohttp.ClientTimeout(total=30)) as tar_resp:
                    if tar_resp.status != 200:
                        return await cq.message.edit_text(
                            format_multi_bq(
                                bq(f"<b>{config.P_CROSS} {font('Git Tarball Download Failed')}</b>"),
                                bq(f"⚠️ Could not download <code>{branch}</code> branch archive from GitHub (HTTP {tar_resp.status}).")
                            ),
                            reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
                            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                        )
                    tar_bytes = await tar_resp.read()
        except Exception as e:
            return await cq.message.edit_text(
                format_multi_bq(
                    bq(f"<b>{config.P_CROSS} {font('Network Error During Download')}</b>"),
                    bq(f"⚠️ <code>{html.escape(str(e))}</code>")
                ),
                reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
                link_preview_options=types.LinkPreviewOptions(is_disabled=True)
            )

    try:
        async with aiohttp.ClientSession() as http_sess:
            async with http_sess.put(put_url, data=tar_bytes, timeout=aiohttp.ClientTimeout(total=45)) as put_resp:
                if put_resp.status not in (200, 201):
                    return await cq.message.edit_text(
                        format_multi_bq(
                            bq(f"<b>{config.P_CROSS} {font('Heroku S3 Upload Failed')}</b>"),
                            bq(f"⚠️ S3 Storage returned HTTP {put_resp.status}.")
                        ),
                        reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
                        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
                    )
    except Exception as e:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Network Error During Upload')}</b>"),
                bq(f"⚠️ <code>{html.escape(str(e))}</code>")
            ),
            reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>🚀 {font('Deployment Initializing...')}</b>"),
            bq(
                f"✅ <b>Step 1/3:</b> Container ready <code>{created_app_name}</code>\n"
                f"✅ <b>Step 2/3:</b> Code archive uploaded to S3\n"
                f"⏳ <b>Step 3/3:</b> {font('Triggering Heroku build engine & buildpacks...')}"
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
            reply_markup=ikb([[cbtn(f"🔙 {font('Back')}", "quick_deploy", style="danger", raw_text=True)]]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )

    build_id = build_resp["id"]

    await log_event(client, "deploy", {
        "user_id": user_id,
        "first_name": first_name,
        "username": username,
        "app_name": created_app_name,
        "repo": repo_url or "Direct File Upload",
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
        [cbtn(f"📱 {font('Open App Dashboard')}", f"app_view:{created_app_name}", style="success", raw_text=True)],
        [
            cbtn(f"📋 {font('Stream Live Logs')}", f"app_logs:{created_app_name}", style="primary", raw_text=True),
            cbtn(f"⚙️ {font('Config Vars')}", f"app_vars_pag:{created_app_name}:1", style="primary", raw_text=True)
        ],
        [cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="danger", raw_text=True)]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    _DEPLOY_SESSIONS.pop(session_id, None)

# ═════════════════════════════════════════════════════════════════════
# CALLBACK ROUTERS
# ═════════════════════════════════════════════════════════════════════
@Client.on_callback_query(filters.regex(r"^quick_deploy$"))
async def cb_quick_deploy(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_github_repos_page(page=1)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^deploy_gh_page:(\d+)(?::(.+))?$"))
async def cb_deploy_gh_page(client: Client, cq: types.CallbackQuery):
    page_idx = int(cq.matches[0].group(1))
    target_app = cq.matches[0].group(2) or ""
    await cq.answer()
    text, markup = build_github_repos_page(page=page_idx, target_app=target_app)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^deploy_repo_pick:(\d+)(?::(.+))?$"))
async def cb_deploy_repo_pick(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    repo_idx = int(cq.matches[0].group(1))
    target_app = cq.matches[0].group(2) or ""
    item = GITHUB_CATALOGUE[repo_idx]

    session_id = str(uuid.uuid4())[:8]
    _DEPLOY_SESSIONS[session_id] = {
        "user_id": user_id,
        "repo_url": item["repo"],
        "app_name": target_app,
        "region": "us",
        "branch": item.get("branch", "main")
    }

    if target_app:
        text, markup = build_deploy_confirm_menu(session_id)
    else:
        text, markup = build_branch_selection_menu(session_id, item["repo"])

    await cq.answer()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^deploy_custom_url(?::(.+))?$"))
async def cb_deploy_custom(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    target_app = cq.matches[0].group(1) or ""
    _USER_DEPLOY_STEP[user_id] = f"awaiting_repo:{target_app}" if target_app else "awaiting_repo"
    await cq.answer()

    text = format_multi_bq(
        bq(f"<b>🔗 {font('Deploy Custom GitHub Repository')}</b>"),
        bq(
            f"👉 <b>{font('Send the GitHub repository URL in this chat now:')}</b>\n\n"
            f"<i>Example:</i>\n"
            f"<code>https://github.com/TeamYukki/YukkiMusicBot</code>"
        )
    )
    buttons = [[cbtn(f"❌ {font('Cancel')}", "quick_deploy", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_zip_prompt(?::(.+))?$"))
async def cb_deploy_zip_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    target_app = cq.matches[0].group(1) or ""
    _USER_DEPLOY_STEP[user_id] = f"awaiting_zip:{target_app}" if target_app else "awaiting_zip"
    await cq.answer()

    t_title = font("Deploy Private ZIP Code Archive")
    text = format_multi_bq(
        bq(f"<b>📦 {t_title}</b>"),
        bq(
            f"👉 <b>{font('Upload / Send your bot .zip or .tar.gz file in this chat now:')}</b>\n\n"
            f"🔒 <i>{font('The bot will convert it in memory, upload to Heroku S3, and trigger buildpacks automatically!')}</i>"
        ),
        bq(f"💡 <i>{font('Ensure Procfile, requirements.txt, and code files are included inside the archive.')}</i>")
    )
    buttons = [[cbtn(f"❌ {font('Cancel')}", "quick_deploy", style="danger", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_git_cli_info(?::(.+))?$"))
async def cb_deploy_git_cli_info(client: Client, cq: types.CallbackQuery):
    target_app = cq.matches[0].group(1) or "your-app-name"
    await cq.answer()

    t_title = font("Heroku Git CLI Deployment Instructions")
    text = format_multi_bq(
        bq(f"<b>💻 {t_title}</b>"),
        bq(
            f"👉 <b>{font('Deploy via Terminal / Termux / VS Code:')}</b>\n\n"
            f"1️⃣ <b>{font('Login to Heroku CLI:')}</b>\n"
            f"<code>heroku login</code>\n\n"
            f"2️⃣ <b>{font('Add Heroku Git Remote:')}</b>\n"
            f"<code>heroku git:remote -a {target_app}</code>\n"
            f"<i>(Or: <code>git remote add heroku https://git.heroku.com/{target_app}.git</code>)</i>\n\n"
            f"3️⃣ <b>{font('Push & Deploy Live:')}</b>\n"
            f"<code>git push heroku main</code>"
        ),
        bq(f"💡 <i>{font('For password during git push, paste your Heroku API Key!')}</i>")
    )
    buttons = [[cbtn(f"🔙 {font('Back to Repos')}", "quick_deploy", style="primary", raw_text=True)]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^deploy_br:(.+?):(.+)$"))
async def cb_deploy_branch(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    branch = cq.matches[0].group(2)
    if session_id in _DEPLOY_SESSIONS:
        _DEPLOY_SESSIONS[session_id]["branch"] = branch
        if not _DEPLOY_SESSIONS[session_id].get("app_name"):
            text, markup = build_region_selection_menu(session_id)
        else:
            text, markup = build_deploy_confirm_menu(session_id)
    else:
        return await cq.answer("⚠️ Session expired!", show_alert=True)

    await cq.answer()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^deploy_reg:(.+?):(.+)$"))
async def cb_deploy_region(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    region = cq.matches[0].group(2)
    if session_id in _DEPLOY_SESSIONS:
        _DEPLOY_SESSIONS[session_id]["region"] = region
    text, markup = build_deploy_confirm_menu(session_id)
    await cq.answer()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^deploy_start_now:(.+)$"))
async def cb_deploy_start(client: Client, cq: types.CallbackQuery):
    session_id = cq.matches[0].group(1)
    await execute_heroku_deploy(client, cq, session_id)

@Client.on_message(filters.command("deploy") & filters.private)
async def deploy_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) > 1:
        repo_url = message.command[1].strip()
        app_name = message.command[2].strip() if len(message.command) > 2 else ""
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
            return await client.send_message(
                chat_id=message.chat.id,
                text=text,
                reply_markup=markup,
                link_preview_options=types.LinkPreviewOptions(is_disabled=True)
            )

    text, markup = build_github_repos_page(page=1)
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

# ═════════════════════════════════════════════════════════════════════
# ZIP ARCHIVE DOCUMENT LISTENER
# ═════════════════════════════════════════════════════════════════════
@Client.on_message(filters.document & filters.private)
async def deploy_zip_file_listener(client: Client, message: types.Message):
    user_id = message.from_user.id
    step_info = _USER_DEPLOY_STEP.get(user_id, "")
    doc = message.document

    is_archive = doc.file_name and doc.file_name.lower().endswith((".zip", ".tar.gz", ".tgz"))
    if not is_archive and not step_info.startswith("awaiting_zip"):
        message.continue_propagation()
        return

    _USER_DEPLOY_STEP.pop(user_id, None)
    target_app = step_info.replace("awaiting_zip:", "") if ":" in step_info else ""

    status_msg = await client.send_message(
        chat_id=message.chat.id,
        text=format_multi_bq(bq(f"⚡ <i>{font('Downloading & converting code archive in memory...')}</i>"))
    )

    try:
        file_bytes_io = await client.download_media(message, in_memory=True)
        raw_data = file_bytes_io.getbuffer().tobytes()

        if doc.file_name.lower().endswith(".zip"):
            tar_bytes = convert_zip_to_targz(raw_data)
        else:
            tar_bytes = raw_data

        session_id = str(uuid.uuid4())[:8]
        _DEPLOY_SESSIONS[session_id] = {
            "user_id": user_id,
            "repo_url": f"ZIP: {doc.file_name}",
            "custom_tar_bytes": tar_bytes,
            "app_name": target_app,
            "region": "us",
            "branch": "custom-upload"
        }

        if target_app:
            text, markup = build_deploy_confirm_menu(session_id)
        else:
            text, markup = build_region_selection_menu(session_id)

        await status_msg.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except Exception as e:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Archive Processing Failed')}</b>"),
                bq(f"⚠️ <code>{html.escape(str(e))}</code>")
            )
        )

# ═════════════════════════════════════════════════════════════════════
# TEXT WIZARD LISTENER
# ═════════════════════════════════════════════════════════════════════
@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo", "2fa", "totp", "otp", "stats", "cmds", "guide"]))
async def deploy_wizard_text_listener(client: Client, message: types.Message):
    user_id = message.from_user.id
    raw_text = message.text.strip()

    step_info = _USER_DEPLOY_STEP.get(user_id, "")
    if raw_text.startswith("https://github.com/") or step_info.startswith("awaiting_repo"):
        if raw_text.startswith("https://github.com/"):
            repo_url = raw_text.rstrip("/")
            target_app = step_info.replace("awaiting_repo:", "") if ":" in step_info else ""
            _USER_DEPLOY_STEP.pop(user_id, None)
            session_id = str(uuid.uuid4())[:8]
            _DEPLOY_SESSIONS[session_id] = {
                "user_id": user_id,
                "repo_url": repo_url,
                "app_name": target_app,
                "region": "us"
            }
            text, markup = build_branch_selection_menu(session_id, repo_url)
            return await client.send_message(
                chat_id=message.chat.id,
                text=text,
                reply_markup=markup,
                link_preview_options=types.LinkPreviewOptions(is_disabled=True)
            )

    message.continue_propagation()

@Client.on_callback_query(filters.regex(r"^noop$"))
async def cb_noop(client: Client, cq: types.CallbackQuery):
    await cq.answer()
