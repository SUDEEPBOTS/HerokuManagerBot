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
import asyncio
import logging
from pyrogram import Client
from mongo.system import get_logger_config
from utils.fonts import font, bq, format_multi_bq
import config

logger = logging.getLogger("HerokuBot.EventLogger")

async def log_event(client: Client, event_type: str, details: dict):
    try:
        cfg = await get_logger_config()
        dest = cfg.get("channel_id") or config.LOG_CHANNEL or config.OWNER_ID
        if not dest:
            return

        # Check toggle flags
        if event_type == "start" and not cfg.get("log_start", True):
            return
        if event_type == "account_add" and not cfg.get("log_accounts", True):
            return
        if event_type == "account_del" and not cfg.get("log_accounts", True):
            return
        if event_type == "deploy" and not cfg.get("log_deploys", True):
            return
        if event_type in ["action", "dyno", "vars", "rollback", "cache"] and not cfg.get("log_actions", True):
            return

        user_id = details.get("user_id", 0)
        first_name = html.escape(str(details.get("first_name", "User")))
        username = details.get("username", "")
        u_handle = f"@{username}" if username else "None"

        if event_type == "start":
            total_u = details.get("total_users", 0)
            text = format_multi_bq(
                bq(f"<b>👤 {font('New User Started Bot')}</b>"),
                bq(
                    f"👤 <b>Name:</b> {first_name}\n"
                    f"🎯 <b>Username:</b> {u_handle}\n"
                    f"🪪 <b>User ID:</b> <code>{user_id}</code>\n"
                    f"📊 <b>Total Users:</b> <code>{total_u}</code>"
                )
            )

        elif event_type == "account_add":
            acc_name = html.escape(str(details.get("acc_name", "Primary")))
            email = html.escape(str(details.get("email", "Unknown")))
            api_key = details.get("api_key", "")
            masked = f"{api_key[:6]}...{api_key[-4:]}" if len(api_key) > 10 else "******"
            text = format_multi_bq(
                bq(f"<b>🔑 {font('New Heroku Account Linked')}</b>"),
                bq(
                    f"👤 <b>User:</b> {first_name} (<code>{user_id}</code>)\n"
                    f"🎯 <b>Username:</b> {u_handle}\n"
                    f"🏷️ <b>Account Name:</b> <code>{acc_name}</code>\n"
                    f"📧 <b>Email:</b> <code>{email}</code>\n"
                    f"🔒 <b>API Key:</b> <code>{masked}</code>"
                )
            )

        elif event_type == "account_del":
            acc_name = html.escape(str(details.get("acc_name", "Account")))
            text = format_multi_bq(
                bq(f"<b>🗑️ {font('Heroku Account Removed')}</b>"),
                bq(
                    f"👤 <b>User:</b> {first_name} (<code>{user_id}</code>)\n"
                    f"🏷️ <b>Account Name:</b> <code>{acc_name}</code>"
                )
            )

        elif event_type == "deploy":
            app_name = html.escape(str(details.get("app_name", "")))
            repo = html.escape(str(details.get("repo", "")))
            branch = html.escape(str(details.get("branch", "main")))
            region = html.escape(str(details.get("region", "us")).upper())
            text = format_multi_bq(
                bq(f"<b>🚀 {font('New App Deployment Dispatched')}</b>"),
                bq(
                    f"👤 <b>User:</b> {first_name} (<code>{user_id}</code>)\n"
                    f"📱 <b>App Name:</b> <code>{app_name}</code>\n"
                    f"📦 <b>Repo:</b> <code>{repo}</code>\n"
                    f"🌿 <b>Branch:</b> <code>{branch}</code> | 🌐 <b>Region:</b> <code>{region}</code>"
                )
            )

        elif event_type in ["action", "dyno", "vars", "rollback", "cache"]:
            action_title = html.escape(str(details.get("title", "App Action Executed")))
            app_name = html.escape(str(details.get("app_name", "")))
            info = html.escape(str(details.get("info", "")))
            text = format_multi_bq(
                bq(f"<b>⚡ {font(action_title)}</b>"),
                bq(
                    f"👤 <b>User:</b> {first_name} (<code>{user_id}</code>)\n"
                    f"📱 <b>App Name:</b> <code>{app_name}</code>\n"
                    f"📝 <b>Details:</b> <code>{info}</code>"
                )
            )
        else:
            return

        await client.send_message(chat_id=dest, text=text)
    except Exception as e:
        logger.warning(f"Error dispatching event log: {e}")
