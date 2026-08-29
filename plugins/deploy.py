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
import random
import string
import aiohttp
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

_DEPLOY_SESSIONS = {}
_USER_DEPLOY_STEP = {}

async def fetch_github_app_json(repo_url: str, branch: str = "main") -> tuple[bool, dict]:
    clean_url = repo_url.rstrip("/").replace("https://github.com/", "")
    raw_url = f"https://raw.githubusercontent.com/{clean_url}/{branch}/app.json"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(raw_url, timeout=aiohttp.ClientTimeout(total=8)) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    return True, data
                elif resp.status == 404 and branch == "main":
                    raw_master = f"https://raw.githubusercontent.com/{clean_url}/master/app.json"
                    async with session.get(raw_master, timeout=aiohttp.ClientTimeout(total=8)) as m_resp:
                        if m_resp.status == 200:
                            data = await m_resp.json(content_type=None)
                            return True, data
                return False, {}
    except Exception:
        return False, {}

def generate_random_app_name(repo_url: str) -> str:
    base = repo_url.rstrip("/").split("/")[-1].lower()
    base = "".join(c for c in base if c.isalnum() or c == "-")[:18]
    rand_suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=5))
    return f"{base}-{rand_suffix}"

async def build_quick_deploy_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    _USER_DEPLOY_STEP[user_id] = "awaiting_repo"

    t_title = font("1-Click GitHub Repo Deployer")
    t_desc = font("Deploy any public GitHub repository directly to your Heroku account!")
    t_steps = (
        f"<b>1.</b> {font('Send / paste the GitHub Repository URL below')}\n"
        f"<b>2.</b> {font('Choose branch (main / master / dev) via inline buttons')}\n"
        f"<b>3.</b> {font('Set or Auto-Generate App Name & 1-Click Launch!')}"
    )

    text = format_multi_bq(
        bq(f"<b>{config.P_HEROKU} {t_title}</b>"),
        bq(f"🚀 <i>{t_desc}</i>\n\n{t_steps}"),
        bq(f"👉 <b>{font('Please send the GitHub Repo URL now:')}</b>\n<code>https://github.com/Username/Repository</code>")
    )
    buttons = [
        [cbtn("View Apps List", "apps_list:1", style="primary")],
        [cbtn("Cancel / Go Back", "dashboard_main", style="danger")]
    ]
    return text, ikb(buttons)

def build_branch_selection_menu(session_id: str, repo_url: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("Select Repository Branch")
    t_repo = font("Repository:")
    t_choose = font("Click on the branch you wish to deploy:")

    text = format_multi_bq(
        bq(f"<b>🌿 {t_title}</b>"),
        bq(f"📦 <b>{t_repo}</b> <a href='{repo_url}'>{repo_url}</a>"),
        bq(f"👇 <i>{t_choose}</i>")
    )
    buttons = [
        [
            cbtn("🌿 main", f"dep_branch:{session_id}:main", style="primary", raw_text=True),
            cbtn("🌿 master", f"dep_branch:{session_id}:master", style="success", raw_text=True)
        ],
        [
            cbtn("🌿 dev", f"dep_branch:{session_id}:dev", style="primary", raw_text=True),
            cbtn("🌿 beta", f"dep_branch:{session_id}:beta", style="primary", raw_text=True)
        ],
        [
            cbtn("Cancel", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

def build_appname_menu(session_id: str, repo_url: str, branch: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font("Choose App Name")
    t_repo = font("Repository:")
    t_br = font("Branch:")
    t_prompt = font("Send your desired Heroku App Name in chat, or click Auto-Generate below:")

    text = format_multi_bq(
        bq(f"<b>📱 {t_title}</b>"),
        bq(
            f"📦 <b>{t_repo}</b> <a href='{repo_url}'>{repo_url}</a>\n"
            f"🌿 <b>{t_br}</b> <code>{branch}</code>"
        ),
        bq(f"👉 <i>{t_prompt}</i>")
    )
    buttons = [
        [cbtn("🎲 Auto-Generate App Name", f"dep_app_auto:{session_id}", style="success")],
        [cbtn("Cancel", "dashboard_main", style="danger")]
    ]
    return text, ikb(buttons)

def build_deploy_confirm_menu(session_id: str) -> tuple[str, types.InlineKeyboardMarkup]:
    sess = _DEPLOY_SESSIONS.get(session_id, {})
    repo_url = sess.get("repo_url", "")
    branch = sess.get("branch", "main")
    app_name = sess.get("app_name", "app")
    region = sess.get("region", "us").upper()

    t_title = font("Ready to Deploy!")
    t_desc = font("Please confirm your application details:")
    t_repo = font("Repository:")
    t_br = font("Branch:")
    t_app = font("App Name:")
    t_reg = font("Region:")

    text = format_multi_bq(
        bq(f"<b>🚀 {t_title}</b>"),
        bq(
            f"📦 <b>{t_repo}</b> <a href='{repo_url}'>{repo_url}</a>\n"
            f"🌿 <b>{t_br}</b> <code>{branch}</code>\n"
            f"📱 <b>{t_app}</b> <code>{app_name}</code>\n"
            f"🌍 <b>{t_reg}</b> <code>{region}</code>"
        ),
        bq(f"⚡ <i>{t_desc}</i>")
    )
    buttons = [
        [cbtn("🚀 Start Deployment Now", f"dep_execute:{session_id}", style="success")],
        [cbtn("Cancel", "dashboard_main", style="danger")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^quick_deploy$"))
async def cb_quick_deploy(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_quick_deploy_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^dep_branch:(.+?):(.+)$"))
async def cb_dep_branch(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    session_id = cq.matches[0].group(1)
    branch = cq.matches[0].group(2)

    if session_id not in _DEPLOY_SESSIONS:
        return await cq.answer("⚠️ Session expired! Please start deploy again.", show_alert=True)

    _DEPLOY_SESSIONS[session_id]["branch"] = branch
    _USER_DEPLOY_STEP[user_id] = f"awaiting_appname:{session_id}"

    repo_url = _DEPLOY_SESSIONS[session_id]["repo_url"]
    text, markup = build_appname_menu(session_id, repo_url, branch)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^dep_app_auto:(.+)$"))
async def cb_dep_app_auto(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    session_id = cq.matches[0].group(1)

    if session_id not in _DEPLOY_SESSIONS:
        return await cq.answer("⚠️ Session expired! Please start deploy again.", show_alert=True)

    repo_url = _DEPLOY_SESSIONS[session_id]["repo_url"]
    auto_name = generate_random_app_name(repo_url)
    _DEPLOY_SESSIONS[session_id]["app_name"] = auto_name
    _USER_DEPLOY_STEP.pop(user_id, None)

    text, markup = build_deploy_confirm_menu(session_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^dep_execute:(.+)$"))
async def cb_dep_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    session_id = cq.matches[0].group(1)

    if session_id not in _DEPLOY_SESSIONS:
        return await cq.answer("⚠️ Session expired! Please start deploy again.", show_alert=True)

    sess = _DEPLOY_SESSIONS.pop(session_id, {})
    repo_url = sess.get("repo_url")
    branch = sess.get("branch", "main")
    app_name = sess.get("app_name")
    region = sess.get("region", "us")

    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        return await cq.answer("❌ No Heroku account connected!", show_alert=True)

    client_api = HerokuAPI(api_key)

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>⚙️ {font(f'Step 1/3: Creating App: {app_name}...') }</b>"),
            bq(f"<i>{font('Provisioning application container in US region with stack heroku-24...')}</i>")
        )
    )

    ok_create, res_create = await client_api.create_app(app_name=app_name, region=region, stack="heroku-24")
    if not ok_create:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Create App!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_create))}</code>")
            ),
            reply_markup=ikb([[cbtn("Back to Dashboard", "dashboard_main", style="danger")]])
        )

    has_app_json, app_json = await fetch_github_app_json(repo_url, branch=branch)
    default_env = {}
    if has_app_json and isinstance(app_json, dict) and "env" in app_json:
        for k, v in app_json["env"].items():
            if isinstance(v, dict) and "value" in v:
                default_env[k] = str(v["value"])

    if default_env:
        await client_api.set_config_vars(app_name, default_env)

    tarball_url = f"{repo_url}/tarball/{branch}"
    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>📦 {font('Step 2/3: Triggering Source Build on Heroku...')}</b>"),
            bq(
                f"🌐 <b>Tarball:</b> <code>{tarball_url}</code>\n"
                f"⚡ <i>{font('Compiling source code on Heroku build server...')}</i>"
            )
        )
    )

    build_payload = {"source_blob": {"url": tarball_url}}
    ok_build, res_build = await client_api._request("POST", f"/apps/{app_name}/builds", json_data=build_payload)

    if not ok_build:
        return await cq.message.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Build Trigger Failed!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_build))}</code>")
            ),
            reply_markup=ikb([[cbtn("Back to Dashboard", "dashboard_main", style="danger")]])
        )

    build_id = res_build.get("id", "build")
    build_status = res_build.get("status", "pending")

    await cq.message.edit_text(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Deployment Triggered Successfully!')}</b>"),
            bq(
                f"📱 <b>{font('App Name:')}</b> <code>{app_name}</code>\n"
                f"⚡ <b>{font('Build ID:')}</b> <code>{build_id}</code>\n"
                f"📊 <b>{font('Status:')}</b> 🟢 <code>{build_status.upper()}</code>\n"
                f"📦 <b>{font('Repo:')}</b> <a href='{repo_url}'>{repo_url}</a>\n"
                f"🌿 <b>{font('Branch:')}</b> <code>{branch}</code>"
            ),
            bq(f"💡 <i>{font('Your bot is currently compiling. Monitor the live build progress anytime using the button below!')}</i>")
        ),
        reply_markup=ikb([
            [cbtn("View Live Logs", f"app_logs:{app_name}", style="primary")],
            [cbtn("App Control Center", f"app_view:{app_name}", style="success")]
        ]),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

@Client.on_message(filters.command("deploy") & filters.private)
async def deploy_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) > 1:
        repo_url = message.command[1].strip().rstrip("/")
        if repo_url.startswith("http"):
            session_id = str(uuid.uuid4())[:8]
            _DEPLOY_SESSIONS[session_id] = {
                "user_id": user_id,
                "repo_url": repo_url,
                "region": "us"
            }
            text, markup = build_branch_selection_menu(session_id, repo_url)
            return await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

    text, markup = await build_quick_deploy_menu(user_id)
    await message.reply(text, reply_markup=markup)

@Client.on_message(filters.text & filters.private & ~filters.command(["start", "help", "apps", "app", "logs", "vars", "setvar", "delvar", "restart", "scale", "quota", "accounts", "deploy", "buildpacks", "addons", "ping", "sudo"]))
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
