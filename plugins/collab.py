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

async def build_collab_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, collabs = await client_api.list_collaborators(app_name)

    lines = []
    buttons = []

    if ok and isinstance(collabs, list) and collabs:
        for c in collabs:
            email = c.get("user", {}).get("email", "unknown")
            role = c.get("role", "collaborator")
            c_id = c.get("id", email)
            lines.append(f"• 👤 <b>{html.escape(email)}</b> (<code>{role.upper()}</code>)")
            buttons.append([
                cbtn(f"🗑️ Remove {email}", f"collab_del_confirm:{app_name}:{c_id}:{email}", style="danger", raw_text=True)
            ])
    else:
        lines.append(f"<i>{font('No team collaborators added yet.')}</i>")

    t_title = font(f"App Collaborators: {app_name}")
    t_acc = font("Account:")
    t_team = font("Team Members:")
    t_guide = font("To invite a collaborator, use /addcollab <app> <email> or click the button below:")

    text = format_multi_bq(
        bq(f"<b>👥 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_team}</b>\n" + "\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("➕ Add Collaborator", f"collab_add_prompt:{app_name}", style="success"),
        cbtn("🔄 Refresh", f"app_collab:{app_name}", style="primary")
    ])
    buttons.append([
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default"),
        cbtn("⚙️ Settings", "settings_main", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_collab:(.+)$"))
async def cb_app_collab(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_collab_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^collab_add_prompt:(.+)$"))
async def cb_collab_add_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text = format_multi_bq(
        bq(f"<b>➕ {font(f'Add Collaborator: {app_name}')}</b>"),
        bq(
            f"👉 <b>{font('Send command to invite collaborator:')}</b>\n"
            f"<code>/addcollab {app_name} developer@gmail.com</code>"
        )
    )
    buttons = [[cbtn("Cancel", f"app_collab:{app_name}", style="danger")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^collab_del_confirm:(.+?):(.+?):(.+)$"))
async def cb_collab_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    collab_id = cq.matches[0].group(2)
    email = cq.matches[0].group(3)

    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Collaborator Removal')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to remove')} <code>{email}</code> {font('from')} <code>{app_name}</code>?")
    )
    buttons = [
        [cbtn("Yes, Remove Collaborator", f"collab_del_execute:{app_name}:{collab_id}", style="danger")],
        [cbtn("Cancel", f"app_collab:{app_name}", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^collab_del_execute:(.+?):(.+)$"))
async def cb_collab_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    collab_id = cq.matches[0].group(2)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_collaborator(app_name, collab_id)

    if ok:
        await cq.answer("✅ Collaborator removed successfully!", show_alert=True)
        text, markup = await build_collab_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup)
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("addcollab") & filters.private)
async def addcollab_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/addcollab &lt;app_name&gt; &lt;email&gt;</code>\n<i>Example:</i> <code>/addcollab my-bot dev@gmail.com</code>")
            )
        )
    app_name = message.command[1].strip()
    email = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Inviting')} <code>{email}</code> {font('to')} <code>{app_name}</code>...</i>")))
    ok, res = await client_api.add_collaborator(app_name, email)

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Collaborator Added Successfully!')}</b>"),
                bq(f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n👤 <b>{font('Collaborator:')}</b> <code>{email}</code>")
            ),
            reply_markup=ikb([[cbtn("View Team List", f"app_collab:{app_name}", style="primary")]])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Add Collaborator!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
