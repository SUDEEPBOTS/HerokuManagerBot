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
from mongo.apps import set_active_app
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_rename_prompt(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    t_title = font(f"Rename Heroku App: {app_name}")
    t_desc = font("Renaming your application will instantly update its domain URL (https://new-name.herokuapp.com) and git remote repository while keeping all dynos, config variables, and add-ons completely intact.")

    text = format_multi_bq(
        bq(f"<b>🏷️ {t_title}</b>"),
        bq(f"💡 <i>{t_desc}</i>"),
        bq(
            f"👉 <b>{font('Send command to rename:')}</b>\n"
            f"<code>/renameapp {app_name} &lt;new_app_name&gt;</code>\n\n"
            f"<i>Example:</i> <code>/renameapp {app_name} my-new-bot-2026</code>"
        )
    )
    buttons = [
        [cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")],
        [cbtn("⚙️ Settings", "settings_main", style="danger")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_rename_prompt:(.+)$"))
async def cb_app_rename_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_rename_prompt(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_message(filters.command(["renameapp", "rename"]) & filters.private)
async def renameapp_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/renameapp &lt;old_app_name&gt; &lt;new_app_name&gt;</code>\n<i>Example:</i> <code>/renameapp old-bot my-new-bot</code>")
            )
        )

    old_name = message.command[1].strip().lower()
    new_name = message.command[2].strip().lower()

    api_key, _, _ = await get_active_account(user_id)
    if not api_key:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Heroku account connected!')}</b>")))

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Renaming Heroku app')} <code>{old_name}</code> {font('to')} <code>{new_name}</code>...</i>")))

    client_api = HerokuAPI(api_key)
    ok, res = await client_api._request("PATCH", f"/apps/{old_name}", json_data={"name": new_name})

    if ok:
        await set_active_app(user_id, new_name)
        new_web = f"https://{new_name}.herokuapp.com/"
        new_git = f"https://git.heroku.com/{new_name}.git"

        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('App Renamed Successfully!')}</b>"),
                bq(
                    f"🏷️ <b>{font('Old Name:')}</b> <code>{old_name}</code>\n"
                    f"✨ <b>{font('New Name:')}</b> <code>{new_name}</code>\n"
                    f"🌐 <b>{font('New Web URL:')}</b> <a href='{new_web}'>{new_web}</a>\n"
                    f"📦 <b>{font('New Git URL:')}</b> <code>{new_git}</code>"
                )
            ),
            reply_markup=ikb([
                [cbtn("Open Control Center", f"app_view:{new_name}", style="success")],
                [cbtn("View Apps List", "apps_list:1", style="primary")]
            ]),
            link_preview_options=types.LinkPreviewOptions(is_disabled=True)
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Rename App!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
