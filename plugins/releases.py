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

async def build_releases_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, releases_data = await client_api.list_releases(app_name)

    if not ok or not isinstance(releases_data, list) or not releases_data:
        text = format_multi_bq(
            bq(f"<b>📦 {font(f'Release History: {app_name}')}</b>"),
            bq(f"<i>{font('No releases found for this application.')}</i>")
        )
        return text, ikb([[cbtn("Back to App", f"app_view:{app_name}", style="danger")]])

    recent_releases = list(reversed(releases_data[-6:]))
    current_version = f"v{recent_releases[0].get('version', '?')}" if recent_releases else "v1"

    lines = []
    buttons = []

    for idx, r in enumerate(recent_releases):
        ver = f"v{r.get('version', '?')}"
        desc = r.get("description", "Deploy")
        user = r.get("user", {}).get("email", "user")
        date_str = (r.get("created_at") or "")[:10]
        status = r.get("status", "succeeded")

        is_current = (idx == 0)
        badge = f"🟢 <b>{font('ACTIVE')}</b> ({ver})" if is_current else f"⚪ <b>{ver}</b>"

        lines.append(f"• {badge}: {desc}\n   👤 <code>{user}</code> | 📅 {date_str}")

        if not is_current and status == "succeeded":
            buttons.append([
                cbtn(f"⏪ Rollback to {ver}", f"rel_rollback_confirm:{app_name}:{ver}", style="primary")
            ])

    t_title = font(f"Releases & 1-Click Rollback: {app_name}")
    t_curr = font("Current Running Version:")
    t_history = font("Recent Deployments:")
    t_guide = font("Click any 'Rollback' button below to instantly revert your bot to a previous stable version!")

    text = format_multi_bq(
        bq(f"<b>📦 {t_title}</b>"),
        bq(f"⚡ <b>{t_curr}</b> <code>{current_version}</code>\n\n<b>{t_history}</b>\n" + "\n\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", f"app_releases_pro:{app_name}", style="primary"),
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")
    ])
    buttons.append([cbtn("⚙️ Settings", "settings_main", style="danger")])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^(app_releases|app_releases_pro):(.+)$"))
async def cb_app_releases(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(2)
    text, markup = await build_releases_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^rel_rollback_confirm:(.+?):(.+)$"))
async def cb_rel_rollback_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    target_ver = cq.matches[0].group(2)

    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Release Rollback')}</b>"),
        bq(
            f"⚠️ <b>{font('Are you sure you want to rollback')}</b> <code>{app_name}</code> <b>{font('to')}</b> <code>{target_ver}</code>?\n\n"
            f"<i>{font('Heroku will immediately restart your dynos on the selected past build.')}</i>"
        )
    )
    buttons = [
        [cbtn(f"🔥 Yes, Rollback to {target_ver}", f"rel_rollback_execute:{app_name}:{target_ver}", style="danger")],
        [cbtn("Cancel", f"app_releases_pro:{app_name}", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^rel_rollback_execute:(.+?):(.+)$"))
async def cb_rel_rollback_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    target_ver = cq.matches[0].group(2)

    await cq.answer(f"⏪ Rolling back {app_name} to {target_ver}...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.rollback_release(app_name, target_ver)

    if ok:
        new_ver = f"v{res.get('version', '?')}"
        await cq.answer(f"✅ Rollback successful! New release {new_ver} created.", show_alert=True)
        text, markup = await build_releases_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Rollback failed: {res}", show_alert=True)

@Client.on_message(filters.command("rollback") & filters.private)
async def rollback_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/rollback &lt;app_name&gt; &lt;version_e.g._v45&gt;</code>\n<i>Example:</i> <code>/rollback my-music-bot v42</code>")
            )
        )
    app_name = message.command[1].strip()
    target_ver = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Executing rollback to')} <code>{target_ver}</code> {font('for')} <code>{app_name}</code>...</i>")))
    ok, res = await client_api.rollback_release(app_name, target_ver)

    if ok:
        new_ver = f"v{res.get('version', '?')}"
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Rollback Executed Successfully!')}</b>"),
                bq(
                    f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n"
                    f"⏪ <b>{font('Target Release:')}</b> <code>{target_ver}</code>\n"
                    f"📦 <b>{font('Current Live Version:')}</b> <code>{new_ver}</code>"
                )
            ),
            reply_markup=ikb([[cbtn("View Releases History", f"app_releases_pro:{app_name}", style="primary")]])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Rollback Failed!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
