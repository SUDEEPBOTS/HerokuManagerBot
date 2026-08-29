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

async def build_sharing_prompt(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font(f"Share Database / Add-on: {app_name}")
    t_desc = font("Attach an existing provisioned Heroku Postgres or Redis database from one app to another without creating a new instance.")

    text = format_multi_bq(
        bq(f"<b>🗄️ {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(
            f"👉 <b>{font('Command Syntax:')}</b>\n"
            f"<code>/shareaddon &lt;target_app&gt; &lt;source_addon_name_or_id&gt;</code>\n\n"
            f"<i>Example:</i> <code>/shareaddon my-new-bot postgresql-flexible-12345</code>"
        )
    )
    buttons = [
        [cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")],
        [cbtn("⚙️ Settings", "settings_main", style="danger")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_sharing:(.+)$"))
async def cb_app_sharing(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_sharing_prompt(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_message(filters.command("shareaddon") & filters.private)
async def shareaddon_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/shareaddon &lt;target_app&gt; &lt;addon_id_or_name&gt;</code>")
            )
        )
    target_app = message.command[1].strip()
    addon_id = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Attaching add-on database to')} <code>{target_app}</code>...</i>")))
    ok, res = await client_api.attach_addon_to_app(target_app, addon_id)

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Database Add-on Attached Successfully!')}</b>"),
                bq(f"📱 <b>Target App:</b> <code>{target_app}</code>\n🗄️ <b>Add-on:</b> <code>{addon_id}</code>")
            )
        )
    else:
        await status_msg.edit_text(format_multi_bq(bq(f"<b>{config.P_CROSS} Failed:</b> <code>{html.escape(str(res))}</code>")))
