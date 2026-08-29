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

from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from mongo.apps import get_active_app
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_features_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, features = await client_api.list_features(app_name)

    lines = []
    buttons = []

    if ok and isinstance(features, list) and features:
        for f in features[:6]:
            f_id = f.get("id", "")
            name = f.get("name", "feature")
            enabled = f.get("enabled", False)
            icon = "🟢" if enabled else "⚪"
            state_str = font("ENABLED") if enabled else font("DISABLED")
            lines.append(f"• {icon} <b>{name}:</b> {state_str}")

            toggle_label = f"Disable {name[:12]}" if enabled else f"Enable {name[:12]}"
            toggle_style = "danger" if enabled else "success"
            buttons.append([
                cbtn(toggle_label, f"feat_toggle:{app_name}:{f_id}:{int(not enabled)}", style=toggle_style, raw_text=True)
            ])
    else:
        lines.append(f"<i>{font('No feature flags available for this application.')}</i>")

    t_title = font(f"App Feature Flags: {app_name}")
    t_acc = font("Account:")
    t_list = font("Platform Features:")

    text = format_multi_bq(
        bq(f"<b>🚩 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_list}</b>\n" + "\n".join(lines)),
        bq(f"💡 <i>{font('Toggle experimental runtime features directly via inline buttons.')}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", f"app_features:{app_name}", style="primary"),
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default")
    ])
    buttons.append([cbtn("⚙️ Settings", "settings_main", style="danger")])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_features:(.+)$"))
async def cb_app_features(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_features_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^feat_toggle:(.+?):(.+?):(\d+)$"))
async def cb_feat_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    feature_id = cq.matches[0].group(2)
    new_state = bool(int(cq.matches[0].group(3)))

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.set_feature(app_name, feature_id, new_state)

    if ok:
        status_txt = "Enabled" if new_state else "Disabled"
        await cq.answer(f"✅ Feature {status_txt}!", show_alert=True)
        text, markup = await build_features_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("features") & filters.private)
async def features_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/features &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_features_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup)
