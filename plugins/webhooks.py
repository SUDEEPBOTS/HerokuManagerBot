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

async def build_webhooks_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, webhooks = await client_api.list_webhooks(app_name)

    lines = []
    buttons = []

    if ok and isinstance(webhooks, list) and webhooks:
        for w in webhooks:
            w_id = w.get("id", "")
            target_url = w.get("url", "https://...")
            includes = ", ".join(w.get("include", []))
            lines.append(f"• 🪝 <b>URL:</b> <code>{html.escape(target_url)}</code>\n   Events: <code>{includes}</code>")
            buttons.append([
                cbtn(f"🗑️ Delete Webhook", f"wh_del_confirm:{app_name}:{w_id}", style="danger")
            ])
    else:
        lines.append(f"<i>{font('No app webhooks configured.')}</i>")

    t_title = font(f"App Webhooks: {app_name}")
    t_acc = font("Account:")
    t_hooks = font("Active Webhooks:")
    t_guide = font("To attach a webhook, use /addwebhook <app> <url>")

    text = format_multi_bq(
        bq(f"<b>🪝 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_hooks}</b>\n" + "\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", f"app_webhooks:{app_name}", style="primary"),
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")
    ])
    buttons.append([cbtn("⚙️ Settings", "settings_main", style="danger")])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_webhooks:(.+)$"))
async def cb_app_webhooks(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_webhooks_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^wh_del_confirm:(.+?):(.+)$"))
async def cb_wh_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    webhook_id = cq.matches[0].group(2)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_webhook(app_name, webhook_id)

    if ok:
        await cq.answer("✅ Webhook deleted!", show_alert=True)
        text, markup = await build_webhooks_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("webhooks") & filters.private)
async def webhooks_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/webhooks &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_webhooks_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup)

@Client.on_message(filters.command("addwebhook") & filters.private)
async def addwebhook_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/addwebhook &lt;app_name&gt; &lt;target_url&gt;</code>")
            )
        )
    app_name = message.command[1].strip()
    target_url = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.create_webhook(app_name, target_url)

    if ok:
        await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Webhook Created Successfully!')}</b>"),
                bq(f"📱 <b>App:</b> <code>{app_name}</code>\n🪝 <b>URL:</b> <code>{target_url}</code>")
            )
        )
    else:
        await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} Failed:</b> <code>{html.escape(str(res))}</code>")))
