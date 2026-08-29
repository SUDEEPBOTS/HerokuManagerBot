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
import math
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from mongo.apps import set_active_app
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

APPS_PER_PAGE = 6

async def build_paginated_apps_menu(user_id: int, page: int = 1) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, email = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(
            bq(f"<b>{config.P_WARN} {font('No Heroku Account Found!')}</b>"),
            bq(f"<i>{font('Please connect your Heroku API Key first using /accounts or the button below:')}</i>")
        )
        buttons = [
            [cbtn("Add Heroku Account", "account_add_wizard", style="success")],
            [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
        ]
        return text, ikb(buttons)

    client = HerokuAPI(api_key)
    ok, apps_data = await client.list_apps()

    if not ok:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Failed to Fetch Apps')}</b>"),
            bq(f"⚠️ <b>{font('Error:')}</b> <code>{html.escape(str(apps_data))}</code>\n🔑 <b>{font('Account:')}</b> <code>{acc_name}</code>")
        )
        buttons = [
            [cbtn("Retry", "apps_list:1", style="primary")],
            [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
        ]
        return text, ikb(buttons)

    if not apps_data:
        text = format_multi_bq(
            bq(f"<b>{config.P_APP} {font('Your Heroku Apps')}</b>"),
            bq(f"<i>{font('No applications found on connected account:')} <code>{acc_name}</code></i>")
        )
        buttons = [
            [cbtn("Create New App", "app_create_prompt", style="success")],
            [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
        ]
        return text, ikb(buttons)

    sorted_apps = sorted(apps_data, key=lambda x: x.get("name", "").lower())
    total_apps = len(sorted_apps)
    total_pages = max(1, math.ceil(total_apps / APPS_PER_PAGE))
    current_page = max(1, min(page, total_pages))

    start_idx = (current_page - 1) * APPS_PER_PAGE
    end_idx = start_idx + APPS_PER_PAGE
    page_apps = sorted_apps[start_idx:end_idx]

    t_apps_title = font(f"Your Heroku Apps ({total_apps})")
    t_acc = font("Active Account:")
    t_page = font("Page:")
    t_click = font("Click on any application button below to open its dedicated Control Center:")

    text = format_multi_bq(
        bq(f"<b>{config.P_APP} {t_apps_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n📄 <b>{t_page}</b> <code>{current_page}/{total_pages}</code>"),
        bq(f"👇 <i>{t_click}</i>")
    )

    buttons = []
    row = []
    for app in page_apps:
        app_name = app.get("name", "unknown")
        row.append(cbtn(f"📱 {app_name}", f"app_view:{app_name}", style="primary", raw_text=True))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    nav_row = []
    if current_page > 1:
        nav_row.append(cbtn("Prev", f"apps_list:{current_page - 1}", style="primary"))
    nav_row.append(cbtn(f"📄 {current_page}/{total_pages}", f"apps_list:{current_page}", style="default", raw_text=True))
    if current_page < total_pages:
        nav_row.append(cbtn("Next", f"apps_list:{current_page + 1}", style="primary"))

    buttons.append(nav_row)
    buttons.append([
        cbtn("Create App", "app_create_prompt", style="success"),
        cbtn("Refresh", f"apps_list:{current_page}", style="primary")
    ])
    buttons.append([cbtn("Back to Dashboard", "dashboard_main", style="danger")])

    return text, ikb(buttons)

async def build_app_detail(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    await set_active_app(user_id, app_name)
    api_key, acc_name, _ = await get_active_account(user_id)
    client = HerokuAPI(api_key)

    ok, app_info = await client.get_app(app_name)
    if not ok:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('App Not Found')}</b>"),
            bq(f"⚠️ <b>{font('Error:')}</b> <code>{html.escape(str(app_info))}</code>")
        )
        buttons = [[cbtn("Back to Apps", "apps_list:1", style="danger")]]
        return text, ikb(buttons)

    _, dynos = await client.list_dynos(app_name)
    dyno_status_lines = []
    is_running = False

    if isinstance(dynos, list) and dynos:
        for d in dynos:
            d_name = d.get("name", "dyno")
            d_state = d.get("state", "unknown")
            d_size = d.get("size", "Eco")
            icon = "🟢" if d_state == "up" else ("🟡" if d_state == "starting" else "🔴")
            if d_state == "up":
                is_running = True
            dyno_status_lines.append(f"{icon} <code>{d_name}</code> ({d_size}): <b>{d_state.upper()}</b>")
    else:
        dyno_status_lines.append(f"🔴 <i>{font('No active dynos running (Scaled to 0)')}</i>")

    dyno_text = "\n".join(dyno_status_lines)

    region = app_info.get("region", {}).get("name", "us").upper()
    stack = app_info.get("stack", {}).get("name", "heroku-24")
    web_url = app_info.get("web_url", f"https://{app_name}.herokuapp.com/")
    git_url = app_info.get("git_url", f"https://git.heroku.com/{app_name}.git")
    created_at = (app_info.get("created_at") or "")[:10]
    updated_at = (app_info.get("updated_at") or "")[:10]
    is_maintenance = app_info.get("maintenance", False)

    if is_maintenance:
        status_badge = f"⏸️ <b>{font('MAINTENANCE MODE')}</b>"
    elif is_running:
        status_badge = f"🟢 <b>{font('RUNNING (ACTIVE)')}</b>"
    else:
        status_badge = f"🔴 <b>{font('IDLE / STOPPED')}</b>"

    t_ctrl = font(f"App Control Center: {app_name}")
    t_stat = font("Status:")
    t_reg = font("Region:")
    t_stk = font("Stack:")
    t_upd = font("Updated:")
    t_dyn = font("Dyno Formation:")
    t_web = font("Web URL:")
    t_git = font("Git URL:")

    text = format_multi_bq(
        bq(f"<b>{config.P_HEROKU} {t_ctrl}</b>"),
        bq(
            f"📊 <b>{t_stat}</b> {status_badge}\n"
            f"🌍 <b>{t_reg}</b> <code>{region}</code> | 📦 <b>{t_stk}</b> <code>{stack}</code>\n"
            f"📅 <b>{t_upd}</b> <code>{updated_at}</code> (Created: <code>{created_at}</code>)"
        ),
        bq(f"⚡ <b>{t_dyn}</b>\n{dyno_text}"),
        bq(
            f"🌐 <b>{t_web}</b> <a href='{web_url}'>{web_url}</a>\n"
            f"📦 <b>{t_git}</b> <code>{git_url}</code>"
        )
    )

    maint_btn_text = "Disable Maintenance" if is_maintenance else "Enable Maintenance"

    buttons = [
        [
            cbtn("Live Logs", f"app_logs:{app_name}", style="primary"),
            cbtn("Dump Logs", f"app_dump:{app_name}", style="success")
        ],
        [
            cbtn("Restart Dyno", f"app_restart:{app_name}", style="danger"),
            cbtn("Scale Dyno", f"app_scale_menu:{app_name}", style="success")
        ],
        [
            cbtn("Live Metrics", f"app_metrics:{app_name}", style="primary"),
            cbtn("Config Vars", f"app_vars:{app_name}:1:1", style="primary")
        ],
        [
            cbtn("Custom Domains", f"app_domains:{app_name}", style="primary"),
            cbtn("Releases & Rollback", f"app_releases_pro:{app_name}", style="primary")
        ],
        [
            cbtn("Buildpacks", f"app_buildpacks:{app_name}", style="primary"),
            cbtn("Add-ons (DB)", f"app_addons:{app_name}", style="primary")
        ],
        [
            cbtn("Collaborators", f"app_collab:{app_name}", style="primary"),
            cbtn("External Drains", f"app_drains:{app_name}", style="primary")
        ],
        [
            cbtn("Backup App", f"app_backup:{app_name}", style="primary"),
            cbtn("Clone App", f"app_clone_prompt:{app_name}", style="primary")
        ],
        [
            cbtn("Rename App", f"app_rename_prompt:{app_name}", style="primary"),
            cbtn("Purge Cache", f"app_cache:{app_name}", style="danger")
        ],
        [
            cbtn(maint_btn_text, f"app_maint_toggle:{app_name}:{int(not is_maintenance)}", style="primary"),
            cbtn("Copy Git URL", copy_text=git_url, raw_text=True)
        ],
        [
            cbtn("Delete App", f"app_del_confirm:{app_name}", style="danger"),
            cbtn("Back to Apps", "apps_list:1", style="default")
        ],
        [
            cbtn("Main Dashboard", "dashboard_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_create_prompt$"))
async def cb_app_create_prompt(client: Client, cq: types.CallbackQuery):
    t_title = font("Create New Heroku App")
    t_desc = font("To create a brand new application on your connected Heroku account:")
    text = format_multi_bq(
        bq(f"<b>➕ {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>\n\n<code>/createapp &lt;app_name&gt; [us/eu]</code>\n\n<i>Example:</i> <code>/createapp my-new-telegram-bot us</code>"),
        bq(f"🚀 <i>{font('Default Stack: heroku-24 (Ubuntu 24.04 LTS)')}</i>")
    )
    buttons = [
        [cbtn("View Apps List", "apps_list:1", style="primary")],
        [cbtn("Back to Dashboard", "dashboard_main", style="danger")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_message(filters.command("createapp") & filters.private)
async def createapp_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/createapp &lt;app_name&gt; [region: us/eu]</code>\n<i>Example:</i> <code>/createapp my-music-bot us</code>")
            )
        )

    app_name = message.command[1].strip().lower()
    region = message.command[2].strip().lower() if len(message.command) > 2 else "us"

    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Heroku account connected! Use /addacc first.')}</b>")))

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Creating Heroku App')} <code>{app_name}</code> {font('on region')} <code>{region}</code>...</i>")))
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.create_app(app_name=app_name, region=region, stack="heroku-24")

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('App Created Successfully!')}</b>"),
                bq(
                    f"📱 <b>{font('App Name:')}</b> <code>{app_name}</code>\n"
                    f"🌍 <b>{font('Region:')}</b> <code>{region.upper()}</code>\n"
                    f"🔑 <b>{font('Account:')}</b> <code>{acc_name}</code>"
                )
            ),
            reply_markup=ikb([
                [
                    cbtn(f"🐙 {font('GitHub Repositories')}", f"deploy_gh_page:1:{app_name}", style="success", raw_text=True),
                    cbtn(f"🔗 {font('Custom Repo URL')}", f"deploy_custom_url:{app_name}", style="primary", raw_text=True)
                ],
                [
                    cbtn(f"📱 {font('Open Control Center')}", f"app_view:{app_name}", style="primary", raw_text=True),
                    cbtn(f"🔙 {font('Apps List')}", "apps_list:1", style="default", raw_text=True)
                ]
            ])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Create App!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )

@Client.on_message(filters.command("apps") & filters.private)
async def apps_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_paginated_apps_menu(user_id, page=1)
    await message.reply(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^apps_list(?::(\d+))?$"))
async def cb_apps_list(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    page_str = cq.matches[0].group(1)
    page = int(page_str) if page_str else 1
    text, markup = await build_paginated_apps_menu(user_id, page=page)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_view:(.+)$"))
async def cb_app_view(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_app_detail(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^app_maint_toggle:(.+):(\d+)$"))
async def cb_app_maint_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    enable_maint = bool(int(cq.matches[0].group(2)))

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.set_maintenance(app_name, enable_maint)

    if ok:
        status_txt = "Enabled" if enable_maint else "Disabled"
        await cq.answer(f"✅ Maintenance Mode {status_txt} for {app_name}!", show_alert=True)
        text, markup = await build_app_detail(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_callback_query(filters.regex(r"^app_del_confirm:(.+)$"))
async def cb_app_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm App Deletion')}</b>"),
        bq(
            f"⚠️ <b>{font('Are you sure you want to permanently delete:')}</b> <code>{app_name}</code>?\n\n"
            f"<i>{font('This action cannot be undone. All dynos and config variables will be wiped immediately.')}</i>"
        )
    )
    buttons = [
        [cbtn("Yes, Delete Permanently", f"app_del_execute:{app_name}", style="danger")],
        [cbtn("Cancel / Go Back", f"app_view:{app_name}", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^app_del_execute:(.+)$"))
async def cb_app_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_app(app_name)

    if ok:
        text = format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('App Deleted Successfully!')}</b>"),
            bq(f"🗑️ <b>Deleted:</b> <code>{app_name}</code>")
        )
        buttons = [[cbtn("Return to Apps List", "apps_list:1", style="primary")]]
        await cq.message.edit_text(text, reply_markup=ikb(buttons))
    else:
        await cq.answer(f"❌ Failed to delete: {res}", show_alert=True)

@Client.on_message(filters.command("app") & filters.private)
async def app_direct_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/app &lt;app_name&gt;</code>")
            )
        )
    app_name = message.command[1].strip()
    text, markup = await build_app_detail(user_id, app_name)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
