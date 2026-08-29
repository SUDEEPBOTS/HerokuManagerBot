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
from mongo.apps import get_active_app
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_cache_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font(f"Build Cache Purger: {app_name}")
    t_desc = font("Purging the build cache will delete all cached pip, npm, and compiler packages from your Heroku build repository. Your next deployment will build from a completely fresh environment.")

    text = format_multi_bq(
        bq(f"<b>🧹 {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(f"⚠️ <b>{font('Recommended when facing broken dependencies or stale packages during git deploy.')}</b>")
    )
    buttons = [
        [cbtn("🔥 Purge Build Cache Now", f"cache_purge_act:{app_name}", style="danger")],
        [
            cbtn("🔙 Back to App", f"app_view:{app_name}", style="default"),
            cbtn("⚙️ Settings", "settings_main", style="primary")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_cache:(.+)$"))
async def cb_app_cache(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_cache_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^cache_purge_act:(.+)$"))
async def cb_cache_purge_act(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.purge_build_cache(app_name)

    if ok:
        await cq.answer("✅ Build cache purged successfully! Next deploy will be 100% fresh.", show_alert=True)
        text, markup = await build_cache_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("clearcache") & filters.private)
async def clearcache_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/clearcache &lt;app_name&gt;</code>")
            )
        )
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.purge_build_cache(app_name)
    if ok:
        await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Build Cache Purged Successfully!')}</b>"),
                bq(f"📱 <b>App:</b> <code>{app_name}</code>\n🧹 <b>Status:</b> All cached packages wiped.")
            )
        )
    else:
        await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} Failed:</b> <code>{html.escape(str(res))}</code>")))
