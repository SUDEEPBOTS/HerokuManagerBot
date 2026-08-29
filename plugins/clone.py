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
from mongo.accounts import get_active_account
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_clone_prompt(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font(f"1-Click Clone App: {app_name}")
    t_desc = font("Cloning creates an exact replica of your Heroku application with all environment variables, buildpacks, and settings pre-configured.")

    text = format_multi_bq(
        bq(f"<b>🧬 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(
            f"👉 <b>{font('Send command to clone:')}</b>\n"
            f"<code>/cloneapp {app_name} &lt;new_app_name&gt;</code>\n\n"
            f"<i>Example:</i> <code>/cloneapp {app_name} my-cloned-bot</code>"
        )
    )
    buttons = [
        [cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")],
        [cbtn("⚙️ Settings", "settings_main", style="danger")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_clone_prompt:(.+)$"))
async def cb_app_clone_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_clone_prompt(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_message(filters.command(["cloneapp", "clone"]) & filters.private)
async def cloneapp_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/cloneapp &lt;source_app&gt; &lt;new_clone_app&gt;</code>\n<i>Example:</i> <code>/cloneapp my-music-bot my-music-clone</code>")
            )
        )

    source_app = message.command[1].strip().lower()
    clone_name = message.command[2].strip().lower()

    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Heroku account connected!')}</b>")))

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Cloning')} <code>{source_app}</code> ➡️ <code>{clone_name}</code>...</i>")))

    client_api = HerokuAPI(api_key)

    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>⚙️ {font(f'Step 1/3: Provisioning Clone Container: {clone_name}...') }</b>"),
            bq(f"<i>{font('Creating application on Heroku stack heroku-24...')}</i>")
        )
    )
    ok_create, res_create = await client_api.create_app(clone_name, region="us", stack="heroku-24")
    if not ok_create:
        return await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Clone Failed at App Creation!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res_create))}</code>")
            )
        )

    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>⚙️ {font('Step 2/3: Copying Environment Variables...') }</b>"),
            bq(f"<i>{font(f'Reading secrets from {source_app} and injecting into {clone_name}...')}</i>")
        )
    )
    ok_vars, source_vars = await client_api.get_config_vars(source_app)
    if ok_vars and isinstance(source_vars, dict) and source_vars:
        await client_api.set_config_vars(clone_name, source_vars)

    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>⚙️ {font('Step 3/3: Copying Buildpack Installations...') }</b>"),
            bq(f"<i>{font('Synchronizing buildpack pipeline...')}</i>")
        )
    )
    ok_bp, source_bps = await client_api._request("GET", f"/apps/{source_app}/buildpack-installations")
    if ok_bp and isinstance(source_bps, list) and source_bps:
        updates = [{"buildpack": bp.get("buildpack", {}).get("url")} for bp in source_bps if bp.get("buildpack", {}).get("url")]
        if updates:
            await client_api._request("PUT", f"/apps/{clone_name}/buildpack-installations", json_data={"updates": updates})

    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('App Cloned Successfully!')}</b>"),
            bq(
                f"📱 <b>{font('Source App:')}</b> <code>{source_app}</code>\n"
                f"🧬 <b>{font('Cloned App:')}</b> <code>{clone_name}</code>\n"
                f"🔑 <b>{font('Account:')}</b> <code>{acc_name}</code>\n"
                f"📊 <b>{font('Variables Synced:')}</b> <code>{len(source_vars) if ok_vars else 0}</code>\n"
                f"📦 <b>{font('Buildpacks Synced:')}</b> <code>{len(source_bps) if ok_bp else 0}</code>"
            ),
            bq(f"💡 <i>{font('Your cloned app is ready! Deploy your source code using /deploy or the App Control Center.')}</i>")
        ),
        reply_markup=ikb([
            [cbtn("Open Cloned App", f"app_view:{clone_name}", style="success")],
            [cbtn("View Apps List", "apps_list:1", style="primary")]
        ])
    )
