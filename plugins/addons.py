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

POPULAR_ADDONS = [
    ("🐘 Heroku Postgres (DB)", "heroku-postgresql:essential-0"),
    ("⚡ Heroku Data for Redis", "heroku-redis:mini"),
    ("📜 Papertrail Logging", "papertrail:choklad")
]

async def build_addons_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, addons_data = await client_api.list_addons(app_name)

    lines = []
    installed_plan_names = []
    if ok and isinstance(addons_data, list) and addons_data:
        for idx, addon in enumerate(addons_data, 1):
            a_id = addon.get("id", "id")
            a_name = addon.get("name", "addon")
            plan_name = addon.get("plan", {}).get("name", "plan")
            state = addon.get("state", "provisioned")
            installed_plan_names.append(plan_name)
            lines.append(f"{idx}. 🟢 <b>{html.escape(a_name)}</b> (<code>{html.escape(plan_name)}</code>)\n   Status: <b>{font(state.upper())}</b>")
    else:
        lines.append(f"<i>{font('No add-on services or databases currently attached.')}</i>")

    t_title = font(f"Database & Add-ons Manager: {app_name}")
    t_acc = font("Account:")
    t_att = font("Attached Services:")
    t_prov = font("1-Click provision database services to your application:")

    text = format_multi_bq(
        bq(f"<b>🗄️ {t_title}</b>"),
        bq(
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n"
            f"<b>{t_att}</b>\n" + "\n".join(lines)
        ),
        bq(f"👇 <i>{t_prov}</i>")
    )

    buttons = []
    for label, plan_id in POPULAR_ADDONS:
        if plan_id not in installed_plan_names:
            buttons.append([cbtn(f"Add {label}", f"addon_create:{app_name}:{plan_id}", style="success", raw_text=True)])

    buttons.append([
        cbtn("Refresh", f"app_addons:{app_name}", style="primary"),
        cbtn("Back to App", f"app_view:{app_name}", style="default")
    ])
    buttons.append([cbtn("Main Menu", "dashboard_main", style="danger")])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_addons:(.+)$"))
async def cb_app_addons(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_addons_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^addon_create:(.+?):(.+)$"))
async def cb_addon_create(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    plan_id = cq.matches[0].group(2)

    await cq.answer(f"🗄️ Provisioning {plan_id}...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.create_addon(app_name, plan_name=plan_id)

    if ok:
        await cq.answer("✅ Add-on provisioned successfully!", show_alert=True)
        text, markup = await build_addons_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("addons") & filters.private)
async def addons_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/addons &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_addons_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup)
