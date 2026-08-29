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

async def build_tokens_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "settings_main", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, tokens = await client_api.list_oauth_authorizations()

    lines = []
    buttons = []

    if ok and isinstance(tokens, list) and tokens:
        for t in tokens[:6]:
            t_id = t.get("id", "")
            desc = t.get("description", "API Token") or "CLI Session"
            scope = ", ".join(t.get("scope", ["global"]))
            lines.append(f"• 🛡️ <b>{html.escape(desc)}</b>\n   Scope: <code>{scope}</code>")
            buttons.append([
                cbtn(f"🗑️ Revoke {desc[:14]}", f"token_revoke_confirm:{t_id}:{desc[:12]}", style="danger", raw_text=True)
            ])
    else:
        lines.append(f"<i>{font('No external OAuth authorizations linked.')}</i>")

    t_title = font("Active API Tokens & Authorizations")
    t_acc = font("Active Account:")
    t_list = font("Active Authorization Sessions:")

    text = format_multi_bq(
        bq(f"<b>🛡️ {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_list}</b>\n" + "\n".join(lines)),
        bq(f"🔒 <i>{font('You can revoke stale or unauthorized third-party API sessions here.')}</i>")
    )

    buttons.append([
        cbtn("🔄 Refresh", "account_tokens", style="primary"),
        cbtn("🔙 Back to Settings", "settings_main", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^account_tokens$"))
async def cb_account_tokens(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_tokens_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^token_revoke_confirm:(.+?):(.+)$"))
async def cb_token_revoke_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    token_id = cq.matches[0].group(1)
    desc = cq.matches[0].group(2)

    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Token Revocation')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to revoke session:')} <code>{desc}</code>?")
    )
    buttons = [
        [cbtn("Yes, Revoke Token", f"token_revoke_execute:{token_id}", style="danger")],
        [cbtn("Cancel", "account_tokens", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^token_revoke_execute:(.+)$"))
async def cb_token_revoke_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    token_id = cq.matches[0].group(1)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_oauth_authorization(token_id)

    if ok:
        await cq.answer("✅ API session revoked!", show_alert=True)
        text, markup = await build_tokens_menu(user_id)
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command("tokens") & filters.private)
async def tokens_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_tokens_menu(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
