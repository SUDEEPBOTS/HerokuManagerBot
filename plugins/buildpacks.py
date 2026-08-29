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

POPULAR_BUILDPACKS = [
    ("🐍 Python", "heroku/python"),
    ("🟢 Node.js", "heroku/nodejs"),
    ("📦 Apt (FFmpeg)", "heroku-community/apt"),
    ("🐹 Go (Golang)", "heroku/go"),
    ("💎 Ruby", "heroku/ruby"),
    ("☕ Java", "heroku/java"),
    ("🐘 PHP", "heroku/php")
]

async def build_buildpacks_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, bp_data = await client_api._request("GET", f"/apps/{app_name}/buildpack-installations")

    lines = []
    if ok and isinstance(bp_data, list) and bp_data:
        for idx, bp in enumerate(bp_data, 1):
            bp_url = bp.get("buildpack", {}).get("url", "unknown")
            bp_name = bp.get("buildpack", {}).get("name") or bp_url.split("/")[-1]
            lines.append(f"{idx}. <b>{html.escape(bp_name)}</b>\n   <code>{html.escape(bp_url)}</code>")
    else:
        lines.append(f"<i>{font('No custom buildpacks installed (Using auto-detected stack).')}</i>")

    t_title = font(f"Buildpacks Manager: {app_name}")
    t_acc = font("Account:")
    t_inst = font("Installed Buildpacks:")
    t_click = font("Click any button below to instantly install standard buildpacks to your app:")

    text = format_multi_bq(
        bq(f"<b>📦 {t_title}</b>"),
        bq(
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n"
            f"<b>{t_inst}</b>\n" + "\n".join(lines)
        ),
        bq(f"👇 <i>{t_click}</i>")
    )

    buttons = []
    row = []
    for label, bp_url in POPULAR_BUILDPACKS:
        row.append(cbtn(label, f"bp_add_quick:{app_name}:{bp_url}", style="primary", raw_text=True))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)

    buttons.append([
        cbtn("Clear All Buildpacks", f"bp_clear_confirm:{app_name}", style="danger"),
        cbtn("Refresh", f"app_buildpacks:{app_name}", style="primary")
    ])
    buttons.append([
        cbtn("Back to App", f"app_view:{app_name}", style="default"),
        cbtn("Main Menu", "dashboard_main", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_buildpacks:(.+)$"))
async def cb_app_buildpacks(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_buildpacks_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^bp_add_quick:(.+?):(.+)$"))
async def cb_bp_add_quick(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    bp_url = cq.matches[0].group(2)

    await cq.answer(f"📦 Installing buildpack {bp_url}...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    ok, current_bps = await client_api._request("GET", f"/apps/{app_name}/buildpack-installations")
    updates = []
    if ok and isinstance(current_bps, list):
        for bp in current_bps:
            u = bp.get("buildpack", {}).get("url")
            if u:
                updates.append({"buildpack": u})

    if not any(u.get("buildpack") == bp_url for u in updates):
        updates.append({"buildpack": bp_url})

    ok_put, res_put = await client_api._request(
        "PUT",
        f"/apps/{app_name}/buildpack-installations",
        json_data={"updates": updates}
    )

    if ok_put:
        await cq.answer("✅ Buildpack added successfully!", show_alert=True)
        text, markup = await build_buildpacks_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res_put}", show_alert=True)

@Client.on_callback_query(filters.regex(r"^bp_clear_confirm:(.+)$"))
async def cb_bp_clear_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Clear Buildpacks')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to remove all custom buildpacks from')} <code>{app_name}</code>?")
    )
    buttons = [
        [cbtn("Yes, Clear All", f"bp_clear_execute:{app_name}", style="danger")],
        [cbtn("Cancel", f"app_buildpacks:{app_name}", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^bp_clear_execute:(.+)$"))
async def cb_bp_clear_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    ok, res = await client_api._request(
        "PUT",
        f"/apps/{app_name}/buildpack-installations",
        json_data={"updates": []}
    )

    if ok:
        await cq.answer("✅ All buildpacks cleared!", show_alert=True)
        text, markup = await build_buildpacks_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("buildpacks") & filters.private)
async def buildpacks_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/buildpacks &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_buildpacks_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup)
