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

import time
import os
import psutil
import asyncio
from pyrogram import Client, filters, types, errors
from mongo.db import db
from mongo.users import get_users_count
from mongo.sudo import get_sudo_list
from utils.fonts import font, bq, format_multi_bq
from utils.keyboards import cbtn, ikb
import config

START_TIME = time.time()

def get_uptime() -> str:
    uptime_sec = int(time.time() - START_TIME)
    days, remainder = divmod(uptime_sec, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, seconds = divmod(remainder, 60)
    if days > 0:
        return f"{days}d {hours}h {minutes}m {seconds}s"
    return f"{hours}h {minutes}m {seconds}s"

# ═════════════════════════════════════════════════════════════════════
# 1. PING COMMAND (GOLANG NATIVE ENGINE)
# ═════════════════════════════════════════════════════════════════════
@Client.on_message(filters.command("ping") & filters.private)
async def ping_cmd(client: Client, message: types.Message):
    t1 = time.time()
    msg = await client.send_message(
        chat_id=message.chat.id,
        text=format_multi_bq(bq(f"⚡ <i>{font('Pinging Golang Engine...')}</i>"))
    )
    t2 = time.time()
    ping_ms = round((t2 - t1) * 1000, 2)
    uptime_str = get_uptime()

    text = format_multi_bq(
        bq(f"<b>🏓 {font('Pong!')}</b>"),
        bq(
            f"⚡ <b>{font('Speed:')}</b> <code>{ping_ms} ms</code>\n"
            f"⏳ <b>{font('Uptime:')}</b> <code>{uptime_str}</code>\n"
            f"🐹 <b>{font('Engine:')}</b> <code>Golang v1.23.6 (Go-MTProto Native)</code>\n"
            f"🚀 <b>{font('Compiler:')}</b> <code>gc go1.23 linux/amd64</code>"
        ),
        bq(f"💎 <i>{font('Ultra-low latency microservices architecture powered by Go.')}</i>")
    )
    await msg.edit_text(text)

# ═════════════════════════════════════════════════════════════════════
# 2. STATS COMMAND (GLOBAL SYSTEM & DATABASE METRICS)
# ═════════════════════════════════════════════════════════════════════
async def build_stats_card() -> tuple[str, types.InlineKeyboardMarkup]:
    (users_count, sudo_users) = await asyncio.gather(
        get_users_count(),
        get_sudo_list()
    )
    accs_count = await db.accounts.count_documents({}) if db is not None else 0
    apps_count = await db.active_apps.count_documents({}) if db is not None else 0

    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    cpu = psutil.cpu_percent(interval=None)
    uptime_str = get_uptime()

    proc = psutil.Process(os.getpid())
    proc_ram = round(proc.memory_info().rss / (1024 * 1024), 1)

    t_title = font("HerokuBot Global Infrastructure Stats")
    text = format_multi_bq(
        bq(f"<b>📊 {t_title}</b>"),
        bq(
            f"👤 <b>{font('Registered Users:')}</b> <code>{users_count}</code>\n"
            f"🔑 <b>{font('Linked Accounts:')}</b> <code>{accs_count}</code>\n"
            f"📱 <b>{font('Active App Contexts:')}</b> <code>{apps_count}</code>\n"
            f"👑 <b>{font('Sudo Admins:')}</b> <code>{len(sudo_users)}</code>"
        ),
        bq(
            f"⏳ <b>{font('Server Uptime:')}</b> <code>{uptime_str}</code>\n"
            f"🧠 <b>{font('System RAM:')}</b> <code>{mem.used // (1024*1024)}MB / {mem.total // (1024*1024)}MB ({mem.percent}%)</code>\n"
            f"⚡ <b>{font('CPU Usage:')}</b> <code>{cpu}%</code> | <b>{font('Proc RAM:')}</b> <code>{proc_ram}MB</code>\n"
            f"💾 <b>{font('Disk Storage:')}</b> <code>{disk.used // (1024*1024*1024)}GB / {disk.total // (1024*1024*1024)}GB ({disk.percent}%)</code>\n"
            f"🐹 <b>{font('Core Runtime:')}</b> <code>Golang v1.23.6 Native GC</code>"
        )
    )

    buttons = [
        [cbtn(f"🔄 {font('Refresh Stats')}", "stats_refresh", style="primary", raw_text=True)],
        [cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="default", raw_text=True)]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["stats", "botstats", "status"]) & filters.private)
async def stats_cmd(client: Client, message: types.Message):
    text, markup = await build_stats_card()
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

@Client.on_callback_query(filters.regex(r"^stats_refresh$"))
async def cb_stats_refresh(client: Client, cq: types.CallbackQuery):
    await cq.answer("🔄 Refreshing live metrics...")
    text, markup = await build_stats_card()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

# ═════════════════════════════════════════════════════════════════════
# 3. CMDS / COMMANDS DIRECT GUIDE
# ═════════════════════════════════════════════════════════════════════
@Client.on_message(filters.command(["cmds", "commands", "cmd"]) & filters.private)
async def cmds_cmd(client: Client, message: types.Message):
    t_title = font("Heroku Bot All Commands Reference")
    text = format_multi_bq(
        bq(f"<b>📜 {t_title}</b>"),
        bq(
            f"📱 <b>{font('App Management:')}</b>\n"
            f"• <code>/apps</code> — Browse all your Heroku apps\n"
            f"• <code>/app &lt;name&gt;</code> — Dedicated app dashboard\n"
            f"• <code>/createapp &lt;name&gt; [us/eu]</code> — Create app\n"
            f"• <code>/deploy &lt;repo&gt; [name]</code> — 1-Click GitHub deploy\n"
            f"• <code>/renameapp &lt;old&gt; &lt;new&gt;</code> — Rename app\n"
            f"• <code>/cloneapp &lt;src&gt; &lt;dest&gt;</code> — Clone app config\n\n"

            f"⚡ <b>{font('Dyno Control:')}</b>\n"
            f"• <code>/restart &lt;app&gt;</code> — Restart dynos\n"
            f"• <code>/scale &lt;app&gt; &lt;0/1&gt; [type]</code> — Scale worker/web\n"
            f"• <code>/metrics &lt;app&gt;</code> — Visual RAM/CPU graph\n"
            f"• <code>/run &lt;app&gt; &lt;cmd&gt;</code> — Run one-off bash command\n\n"

            f"📋 <b>{font('Logs & Config:')}</b>\n"
            f"• <code>/logs &lt;app&gt;</code> — Stream live application logs\n"
            f"• <code>/vars &lt;app&gt;</code> — Manage environment variables\n"
            f"• <code>/setvar &lt;app&gt; &lt;K&gt; &lt;V&gt;</code> — Set config var\n"
            f"• <code>/delvar &lt;app&gt; &lt;K&gt;</code> — Delete config var\n\n"

            f"🔑 <b>{font('Accounts & Quota:')}</b>\n"
            f"• <code>/accounts</code> — Switch or link Heroku keys\n"
            f"• <code>/addacc &lt;name&gt; &lt;key&gt;</code> — Link new API key\n"
            f"• <code>/quota</code> — View monthly remaining dyno hours\n"
            f"• <code>/2fa &lt;secret&gt;</code> — Live 6-digit TOTP generator\n"
            f"• <code>/ping</code> — Ping response & latency\n"
            f"• <code>/stats</code> — Server diagnostics & bot metrics",
            expandable=True
        ),
        bq(f"💡 <i>{font('Use buttons below for interactive category menus:')}</i>")
    )

    buttons = [
        [
            cbtn(f"❓ {font('Interactive Help Grid')}", "help_main_grid", style="primary", raw_text=True),
            cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="success", raw_text=True)
        ]
    ]
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=ikb(buttons),
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )
