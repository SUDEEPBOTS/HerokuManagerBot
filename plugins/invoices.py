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
from utils.heroku_api import HerokuAPI
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

async def build_invoices_view(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "dashboard_main", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, invs = await client_api.get_invoices()

    lines = []
    if ok and isinstance(invs, list) and invs:
        for idx, inv in enumerate(invs[-6:], 1):
            inv_id = inv.get("id", "inv")
            total = inv.get("total", 0) / 100
            period_start = (inv.get("period_start") or "")[:10]
            period_end = (inv.get("period_end") or "")[:10]
            state = inv.get("state", "paid").upper()
            status_icon = "🟢" if state == "PAID" else "🟡"
            lines.append(f"{idx}. {status_icon} <b>${total:.2f} USD</b> ({state})\n   📅 Period: <code>{period_start}</code> to <code>{period_end}</code>")
    else:
        lines.append(f"<i>{font('No billing invoices or charges found (Free / Eco tier).')}</i>")

    t_title = font("Account Invoices & Billing")
    t_acc = font("Active Account:")
    t_hist = font("Billing Records:")

    text = format_multi_bq(
        bq(f"<b>💳 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_hist}</b>\n" + "\n\n".join(lines)),
        bq(f"💡 <i>{font('Heroku charges occur automatically on the 1st of every month.')}</i>")
    )
    buttons = [
        [cbtn("🔄 Refresh", "account_invoices", style="primary")],
        [cbtn("🔙 Back to Settings", "settings_main", style="danger")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^account_invoices$"))
async def cb_account_invoices(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    text, markup = await build_invoices_view(user_id)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_message(filters.command("invoices") & filters.private)
async def invoices_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    text, markup = await build_invoices_view(user_id)
    await message.reply(text, reply_markup=markup)
