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

async def build_dyno_scale_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client = HerokuAPI(api_key)
    ok, formation = await client.get_formation(app_name)

    lines = []
    has_worker = False
    has_web = False
    worker_qty = 0
    web_qty = 0
    worker_size = "Eco"
    web_size = "Eco"

    if ok and isinstance(formation, list) and formation:
        for f in formation:
            f_type = f.get("type", "dyno")
            f_qty = f.get("quantity", 0)
            f_size = f.get("size", "Eco")
            status_icon = "🟢" if f_qty > 0 else "🔴"
            status_txt = font("RUNNING") if f_qty > 0 else font("OFF (0)")
            lines.append(f"{status_icon} <b>{f_type.upper()}:</b> <code>{f_qty}</code> ({f_size}) — <b>{status_txt}</b>")
            if f_type == "worker":
                has_worker = True
                worker_qty = f_qty
                worker_size = f_size
            elif f_type == "web":
                has_web = True
                web_qty = f_qty
                web_size = f_size
    else:
        lines.append(f"🔴 <i>{font('No formation processes detected (Scaled to 0)')}</i>")

    t_title = font(f"Dyno Scaling & Control: {app_name}")
    t_acc = font("Account:")
    t_form = font("Current Formation:")
    t_toggle = font("Use the one-click toggle buttons below to Start (1) or Stop (0) your dynos:")

    text = format_multi_bq(
        bq(f"<b>{config.P_DYNO} {t_title}</b>"),
        bq(
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n"
            f"📊 <b>{t_form}</b>\n" + "\n".join(lines)
        ),
        bq(f"⚡ <i>{t_toggle}</i>")
    )

    buttons = []
    w_btn = cbtn("Stop Worker (0)", f"scale_act:{app_name}:worker:0:{worker_size}", style="danger") if worker_qty > 0 else cbtn("Start Worker (1)", f"scale_act:{app_name}:worker:1:{worker_size}", style="success")
    buttons.append([w_btn])

    if has_web or not has_worker:
        web_btn = cbtn("Stop Web (0)", f"scale_act:{app_name}:web:0:{web_size}", style="danger") if web_qty > 0 else cbtn("Start Web (1)", f"scale_act:{app_name}:web:1:{web_size}", style="success")
        buttons.append([web_btn])

    buttons.append([
        cbtn("Change Dyno Tier", f"dyno_tier_menu:{app_name}", style="primary")
    ])

    buttons.append([
        cbtn("Restart All Dynos", f"app_restart:{app_name}", style="danger"),
        cbtn("Back to App", f"app_view:{app_name}", style="default")
    ])

    return text, ikb(buttons)

async def build_dyno_tier_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    text = format_multi_bq(
        bq(f"<b>⚙️ {font(f'Change Dyno Tier / Size: {app_name}')}</b>"),
        bq(
            f"👇 <i>{font('Select a plan tier below to update your dyno size:')}</i>\n\n"
            "• <b>Eco:</b> 512MB RAM | Sleep when idle (Free tier quota)\n"
            "• <b>Basic:</b> 512MB RAM | Never sleeps | $7/mo\n"
            "• <b>Standard-1X:</b> 512MB RAM | Metrics & Autoscaling | $25/mo\n"
            "• <b>Standard-2X:</b> 1024MB RAM | 2x Compute power | $50/mo\n"
            "• <b>Performance-M:</b> 2.5GB RAM | Dedicated core"
        )
    )
    buttons = [
        [
            cbtn("Eco", f"dyno_set_tier:{app_name}:Eco", style="primary"),
            cbtn("Basic", f"dyno_set_tier:{app_name}:Basic", style="primary")
        ],
        [
            cbtn("Standard-1X", f"dyno_set_tier:{app_name}:Standard-1X", style="primary"),
            cbtn("Standard-2X", f"dyno_set_tier:{app_name}:Standard-2X", style="primary")
        ],
        [
            cbtn("Back to Scaling", f"app_scale_menu:{app_name}", style="danger")
        ]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_scale_menu:(.+)$"))
async def cb_dyno_scale_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_dyno_scale_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^dyno_scale_active$"))
async def cb_dyno_scale_active(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    active_app = await get_active_app(user_id)
    if not active_app:
        return await cq.answer("⚠️ No active app selected! Choose an app first from /apps", show_alert=True)
    text, markup = await build_dyno_scale_menu(user_id, active_app)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^scale_act:(.+?):(.+?):(\d+):(.+)$"))
async def cb_scale_act(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    dyno_type = cq.matches[0].group(2)
    quantity = int(cq.matches[0].group(3))
    dyno_size = cq.matches[0].group(4)

    await cq.answer(f"⚡ Scaling {dyno_type} to {quantity} ({dyno_size})...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.scale_dyno(app_name, dyno_type=dyno_type, quantity=quantity, size=dyno_size)

    if not ok:
        return await cq.answer(f"❌ Scale failed: {res}", show_alert=True)

    await cq.answer(f"✅ Scaled {dyno_type} to {quantity} successfully!", show_alert=True)
    text, markup = await build_dyno_scale_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^dyno_tier_menu:(.+)$"))
async def cb_dyno_tier_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_dyno_tier_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^dyno_set_tier:(.+?):(.+)$"))
async def cb_dyno_set_tier(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    new_tier = cq.matches[0].group(2)

    await cq.answer(f"⚙️ Updating dyno tier to {new_tier}...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.scale_dyno(app_name, dyno_type="worker", size=new_tier)

    if ok:
        await cq.answer(f"✅ Dyno size changed to {new_tier}!", show_alert=True)
        text, markup = await build_dyno_scale_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Error: {res}", show_alert=True)

@Client.on_callback_query(filters.regex(r"^app_restart:(.+)$"))
async def cb_app_restart(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("🔄 Sending restart signal to Heroku...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.restart_app(app_name)

    if not ok:
        return await cq.answer(f"❌ Restart failed: {res}", show_alert=True)

    await cq.answer(f"✅ Dynos for {app_name} restarted successfully!", show_alert=True)

@Client.on_callback_query(filters.regex(r"^dyno_restart_active$"))
async def cb_dyno_restart_active(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    active_app = await get_active_app(user_id)
    if not active_app:
        return await cq.answer("⚠️ No active app selected! Choose an app first from /apps", show_alert=True)

    await cq.answer(f"🔄 Restarting dynos for {active_app}...")
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.restart_app(active_app)
    if not ok:
        return await cq.answer(f"❌ Restart failed: {res}", show_alert=True)
    await cq.answer(f"✅ Dynos for {active_app} restarted successfully!", show_alert=True)

@Client.on_message(filters.command("restart") & filters.private)
async def restart_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/restart &lt;app_name&gt;</code>")
            )
        )

    status_msg = await message.reply(format_multi_bq(bq(f"🔄 <i>{font('Restarting all dynos for')} <code>{app_name}</code>...</i>")))
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.restart_app(app_name)

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Dynos Restarted Successfully!')}</b>"),
                bq(f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n⚡ <b>Status:</b> Initializing new dyno instances...")
            )
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Restart!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
