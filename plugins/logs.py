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
import io
import asyncio
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from mongo.apps import get_active_app
from utils.heroku_api import HerokuAPI
from utils.dumper import dump_to_yukiapi
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_logs_view(
    user_id: int,
    app_name: str,
    lines_count: int = 50,
    error_only: bool = False
) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client = HerokuAPI(api_key)
    if error_only:
        ok, raw_logs = await client.fetch_filtered_logs(app_name, lines=lines_count, error_only=True)
    else:
        ok, raw_logs = await client.fetch_logs(app_name, lines=lines_count)

    if not ok:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Failed to Fetch Logs')}</b>"),
            bq(f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n⚠️ <b>{font('Error:')}</b> <code>{html.escape(str(raw_logs))}</code>")
        )
        buttons = [
            [cbtn("Retry", f"app_logs:{app_name}", style="primary")],
            [cbtn("Back to App", f"app_view:{app_name}", style="danger")]
        ]
        return text, ikb(buttons)

    log_lines = raw_logs.strip().splitlines() if raw_logs else []
    display_chunk = "\n".join(log_lines[-22:]) if len(log_lines) > 22 else (raw_logs.strip() or "No log output recorded yet.")
    safe_log = html.escape(display_chunk)

    last_line = log_lines[-1] if log_lines else "No log line available"
    filter_badge = f"🔴 <b>{font('ERRORS ONLY')}</b>" if error_only else f"🟢 <b>{font('ALL LOGS')}</b>"

    t_title = font(f"Live Logs: {app_name}")
    t_mode = font("Mode:")
    t_show = font("Showing:")
    t_acc = font("Account:")

    text = format_multi_bq(
        bq(f"<b>{config.P_LOG} {t_title}</b>"),
        bq(
            f"📊 <b>{t_mode}</b> {filter_badge} | 📄 <b>{t_show}</b> Last {min(len(log_lines), 22)} lines\n"
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>"
        ),
        f"<pre language='log'>{safe_log}</pre>"
    )

    filter_btn_text = "Show All Logs" if error_only else "Errors Only"
    filter_btn_cb = f"app_logs:{app_name}" if error_only else f"app_logs_err:{app_name}"

    buttons = [
        [
            cbtn("Refresh", f"app_logs:{app_name}", style="primary"),
            cbtn("Live Stream", f"app_log_stream:{app_name}", style="primary")
        ],
        [
            cbtn(filter_btn_text, filter_btn_cb, style="primary"),
            cbtn("Dump Logs", f"app_dump:{app_name}", style="success")
        ],
        [
            cbtn("Send as .LOG File", f"app_log_doc:{app_name}", style="primary"),
            cbtn("Copy Last Line", copy_text=last_line[-250:], raw_text=True)
        ],
        [
            cbtn("Back to App", f"app_view:{app_name}", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_logs_active$"))
async def cb_app_logs_active(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    active_app = await get_active_app(user_id)
    if not active_app:
        return await cq.answer("⚠️ No active app selected! Choose an app first from /apps", show_alert=True)
    text, markup = await build_logs_view(user_id, active_app, error_only=False)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_logs:(.+)$"))
async def cb_app_logs(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("⚡ Refreshing logs...")
    text, markup = await build_logs_view(user_id, app_name, error_only=False)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_logs_err:(.+)$"))
async def cb_app_logs_err(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("🔍 Filtering error logs...")
    text, markup = await build_logs_view(user_id, app_name, error_only=True)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_dump:(.+)$"))
async def cb_app_dump(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("🌐 Uploading 1000 lines to yukiapi.site...")

    api_key, acc_name, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, full_logs = await client_api.fetch_logs(app_name, lines=1000)

    if not ok:
        return await cq.answer(f"❌ Failed to fetch logs: {full_logs}", show_alert=True)

    dump_ok, url = await dump_to_yukiapi(full_logs, filename=f"{app_name}_logs.log")
    if not dump_ok:
        return await cq.answer(f"❌ Upload failed: {url}", show_alert=True)

    text = format_multi_bq(
        bq(f"<b>{config.P_LOG} {font('Full Logs Dumped Successfully!')}</b>"),
        bq(
            f"📱 <b>{font('App Name:')}</b> <code>{app_name}</code>\n"
            f"📊 <b>{font('Total Lines:')}</b> {len(full_logs.splitlines())} lines\n"
            f"🌐 <b>{font('Web Link:')}</b> <a href='{url}'>{url}</a>"
        ),
        bq(f"💡 <i>{font('You can open the web link to search, highlight, and view all 1000 lines of logs with line numbers in dark mode!')}</i>")
    )

    buttons = [
        [cbtn("Open Logs Online", url=url, style="primary")],
        [
            cbtn("Copy Link", copy_text=url, raw_text=True),
            cbtn("Back to App", f"app_view:{app_name}", style="danger")
        ]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^app_log_doc:(.+)$"))
async def cb_app_log_doc(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("📄 Generating .LOG file...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, full_logs = await client_api.fetch_logs(app_name, lines=1500)

    if not ok:
        return await cq.answer(f"❌ Failed: {full_logs}", show_alert=True)

    bio = io.BytesIO(full_logs.encode("utf-8"))
    bio.name = f"{app_name}_full_logs.txt"

    caption = format_multi_bq(
        bq(f"<b>{config.P_LOG} {font('Heroku Log File:')} <code>{app_name}</code></b>"),
        bq(f"📊 <b>Lines:</b> {len(full_logs.splitlines())} | 📅 <b>Generated Now</b>")
    )

    await cq.message.reply_document(document=bio, caption=caption)
    await cq.answer("✅ Log file sent!")

@Client.on_callback_query(filters.regex(r"^app_log_stream:(.+)$"))
async def cb_app_log_stream(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("⚡ Starting 15-second live auto-stream...")

    for i in range(1, 5):
        await asyncio.sleep(3)
        try:
            text, markup = await build_logs_view(user_id, app_name, lines_count=40)
            text += f"\n\n<blockquote>🔴 <b>{font('LIVE STREAMING ACTIVE')}</b> (Cycle {i}/4)</blockquote>"
            await cq.message.edit_text(text, reply_markup=markup)
        except Exception:
            break

@Client.on_message(filters.command("logs") & filters.private)
async def logs_direct_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/logs &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_logs_view(user_id, app_name)
    await message.reply(text, reply_markup=markup)
