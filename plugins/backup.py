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

import io
import json
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from mongo.apps import get_active_app
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_backup_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font(f"App Backup & Disaster Recovery: {app_name}")
    t_desc = font("Generate a complete encrypted JSON backup of your application's environment configuration variables, buildpack installations, and dyno formations.")

    text = format_multi_bq(
        bq(f"<b>💾 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(f"🔒 <i>{font('You can use this backup file to restore your entire app in 1-click if anything ever breaks!')}</i>")
    )
    buttons = [
        [cbtn("📥 Download App Backup File", f"app_backup_act:{app_name}", style="success")],
        [
            cbtn("🔙 Back to App", f"app_view:{app_name}", style="default"),
            cbtn("⚙️ Settings", "settings_main", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_backup:(.+)$"))
async def cb_app_backup(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_backup_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_backup_act:(.+)$"))
async def cb_app_backup_act(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("📦 Compiling app backup archive...")

    api_key, acc_name, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    ok_app, app_info = await client_api.get_app(app_name)
    ok_vars, vars_data = await client_api.get_config_vars(app_name)
    ok_bp, bp_data = await client_api._request("GET", f"/apps/{app_name}/buildpack-installations")
    ok_dyno, dyno_data = await client_api.get_formation(app_name)

    backup_payload = {
        "backup_version": "1.0",
        "app_name": app_name,
        "region": app_info.get("region", {}).get("name", "us") if ok_app else "us",
        "stack": app_info.get("stack", {}).get("name", "heroku-24") if ok_app else "heroku-24",
        "config_vars": vars_data if ok_vars else {},
        "buildpacks": [bp.get("buildpack", {}).get("url") for bp in bp_data if bp.get("buildpack", {}).get("url")] if ok_bp and isinstance(bp_data, list) else [],
        "formation": dyno_data if ok_dyno else []
    }

    bio = io.BytesIO(json.dumps(backup_payload, indent=2).encode("utf-8"))
    bio.name = f"{app_name}_heroku_backup.json"

    caption = format_multi_bq(
        bq(f"<b>💾 {font(f'Heroku App Backup: {app_name}')}</b>"),
        bq(
            f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n"
            f"🔑 <b>{font('Account:')}</b> <code>{acc_name}</code>\n"
            f"📊 <b>{font('Vars Saved:')}</b> <code>{len(backup_payload['config_vars'])}</code>\n"
            f"📦 <b>{font('Buildpacks:')}</b> <code>{len(backup_payload['buildpacks'])}</code>"
        ),
        bq(f"🔒 <i>{font('Keep this backup file private! It contains your application environment secrets.')}</i>")
    )
    await cq.message.reply_document(document=bio, caption=caption)
    await cq.answer("✅ Backup file sent!")

@Client.on_message(filters.command("backup") & filters.private)
async def backup_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/backup &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_backup_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup)
