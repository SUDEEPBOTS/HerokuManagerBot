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

async def build_sshkeys_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "settings_main", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, keys = await client_api.list_ssh_keys()

    lines = []
    buttons = []

    if ok and isinstance(keys, list) and keys:
        for k in keys:
            k_id = k.get("id", "")
            comment = k.get("comment", "SSH Key")
            fingerprint = k.get("fingerprint", "")
            lines.append(f"• 🔑 <b>{html.escape(comment)}</b>\n   <code>{fingerprint}</code>")
            buttons.append([
                cbtn(f"🗑️ Delete {comment[:18]}", f"ssh_del_confirm:{k_id}:{comment[:15]}", style="danger", raw_text=True)
            ])
    else:
        lines.append(f"<i>{font('No public SSH keys attached to this Heroku account.')}</i>")

    t_title = font("Heroku Account SSH Keys")
    t_acc = font("Active Account:")
    t_keys = font("Installed Public Keys:")
    t_guide = font("To add an SSH key for git push, use /addssh <public_key_string>")

    text = format_multi_bq(
        bq(f"<b>🔑 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_keys}</b>\n" + "\n\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", "account_sshkeys", style="primary"),
        cbtn("🔙 Back to Settings", "settings_main", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^account_sshkeys$"))
async def cb_account_sshkeys(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_sshkeys_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^ssh_del_confirm:(.+?):(.+)$"))
async def cb_ssh_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    key_id = cq.matches[0].group(1)
    comment = cq.matches[0].group(2)

    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm SSH Key Removal')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to remove SSH key:')} <code>{comment}</code>?")
    )
    buttons = [
        [cbtn("Yes, Delete SSH Key", f"ssh_del_execute:{key_id}", style="danger")],
        [cbtn("Cancel", "account_sshkeys", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^ssh_del_execute:(.+)$"))
async def cb_ssh_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    key_id = cq.matches[0].group(1)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_ssh_key(key_id)

    if ok:
        await cq.answer("✅ SSH key deleted successfully!", show_alert=True)
        text, markup = await build_sshkeys_menu(user_id)
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("sshkeys") & filters.private)
async def sshkeys_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_sshkeys_menu(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("addssh") & filters.private)
async def addssh_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing SSH Key!')}</b>"),
                bq("<i>Usage:</i> <code>/addssh ssh-rsa AAAAB3NzaC1yc2E... user@host</code>")
            )
        )

    pub_key = " ".join(message.command[1:]).strip()
    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Adding public SSH key to Heroku account...')}</i>")))
    ok, res = await client_api.add_ssh_key(pub_key)

    if ok:
        fingerprint = res.get("fingerprint", "")
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('SSH Key Added Successfully!')}</b>"),
                bq(f"🔑 <b>Fingerprint:</b> <code>{fingerprint}</code>")
            ),
            reply_markup=ikb([[cbtn("View SSH Keys", "account_sshkeys", style="primary")]])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Add SSH Key!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
