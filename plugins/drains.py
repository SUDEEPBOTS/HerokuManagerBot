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

async def build_drains_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, drains = await client_api.list_log_drains(app_name)

    lines = []
    buttons = []

    if ok and isinstance(drains, list) and drains:
        for d in drains:
            d_id = d.get("id", "")
            url = d.get("url", "syslog://...")
            token = d.get("token", "")
            lines.append(f"• 📜 <b>URL:</b> <code>{html.escape(url)}</code>\n   Token: <code>{token}</code>")
            buttons.append([
                cbtn(f"🗑️ Delete Drain", f"drain_del_confirm:{app_name}:{d_id}", style="danger")
            ])
    else:
        lines.append(f"<i>{font('No external syslog/HTTPS log drains attached.')}</i>")

    t_title = font(f"External Log Drains: {app_name}")
    t_acc = font("Account:")
    t_list = font("Active Log Drains:")
    t_guide = font("To forward logs to Papertrail or Logtail, use /adddrain <app> <syslog_or_https_url>")

    text = format_multi_bq(
        bq(f"<b>📜 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_list}</b>\n" + "\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", f"app_drains:{app_name}", style="primary"),
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")
    ])
    buttons.append([cbtn("⚙️ Settings", "settings_main", style="danger")])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_drains:(.+)$"))
async def cb_app_drains(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_drains_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^drain_del_confirm:(.+?):(.+)$"))
async def cb_drain_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    drain_id = cq.matches[0].group(2)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_log_drain(app_name, drain_id)

    if ok:
        await cq.answer("✅ Log drain deleted!", show_alert=True)
        text, markup = await build_drains_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("adddrain") & filters.private)
async def adddrain_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/adddrain &lt;app_name&gt; &lt;drain_url&gt;</code>")
            )
        )
    app_name = message.command[1].strip()
    drain_url = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.create_log_drain(app_name, drain_url)

    if ok:
        await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Log Drain Added Successfully!')}</b>"),
                bq(f"📱 <b>App:</b> <code>{app_name}</code>\n📜 <b>Drain URL:</b> <code>{drain_url}</code>")
            )
        )
    else:
        await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} Failed:</b> <code>{html.escape(str(res))}</code>")))
