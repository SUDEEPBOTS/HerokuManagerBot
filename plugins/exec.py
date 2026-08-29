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

@Client.on_message(filters.command(["run", "exec"]) & filters.private)
async def exec_one_off_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq(
                    "<i>Usage:</i> <code>/run &lt;app_name&gt; &lt;bash_command&gt;</code>\n\n"
                    "<i>Examples:</i>\n"
                    "• <code>/run my-bot python -V</code>\n"
                    "• <code>/run my-bot pip list</code>\n"
                    "• <code>/run my-bot ls -la</code>"
                )
            )
        )

    app_name = message.command[1].strip()
    cmd_to_run = " ".join(message.command[2:]).strip()

    api_key, _, _ = await get_active_account(user_id)
    if not api_key:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Heroku account connected!')}</b>")))

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Executing one-off dyno on')} <code>{app_name}</code>: <code>{cmd_to_run}</code>...</i>")))

    client_api = HerokuAPI(api_key)
    ok, res = await client_api.run_one_off_dyno(app_name, cmd_to_run)

    if ok:
        dyno_id = res.get("name", "run.1")
        dyno_state = res.get("state", "starting")
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('One-Off Dyno Dispatched!')}</b>"),
                bq(
                    f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n"
                    f"⚡ <b>{font('Process:')}</b> <code>{dyno_id}</code> (Type: run)\n"
                    f"📊 <b>{font('Status:')}</b> 🟢 <code>{dyno_state.upper()}</code>\n"
                    f"💻 <b>{font('Command:')}</b> <code>{cmd_to_run}</code>"
                ),
                bq(f"💡 <i>{font('Command is running in background. View live output using')} <code>/logs {app_name}</code>!</i>")
            ),
            reply_markup=ikb([
                [cbtn("View Live Logs", f"app_logs:{app_name}", style="primary")],
                [cbtn("App Control Center", f"app_view:{app_name}", style="success")]
            ])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Dispatch Dyno!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
