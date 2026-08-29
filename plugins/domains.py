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

_USER_DOMAIN_STATE = {}

async def build_domains_menu(user_id: int, app_name: str) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client_api = HerokuAPI(api_key)
    ok, domains_data = await client_api.list_domains(app_name)

    lines = []
    buttons = []

    if ok and isinstance(domains_data, list) and domains_data:
        for d in domains_data:
            d_id = d.get("id", "")
            hostname = d.get("hostname", "domain")
            cname = d.get("cname", "cname.herokudns.com")
            status = d.get("status", "succeeded")
            acm_status = d.get("acm_status", "ok")
            lines.append(
                f"• 🌐 <b>{html.escape(hostname)}</b>\n"
                f"   🔗 <b>CNAME:</b> <code>{cname}</code>\n"
                f"   🛡️ <b>SSL:</b> 🟢 <code>{acm_status.upper()}</code>"
            )
            buttons.append([
                cbtn(f"🗑️ Delete {hostname}", f"dom_del_confirm:{app_name}:{d_id}:{hostname}", style="danger", raw_text=True)
            ])
    else:
        lines.append(f"<i>{font('No custom domains configured (Using default herokuapp.com subdomain).')}</i>")

    t_title = font(f"Custom Domains & SSL: {app_name}")
    t_acc = font("Account:")
    t_doms = font("Configured Domains:")
    t_guide = font("To connect your custom domain (e.g. api.mybot.com), point your DNS CNAME to the target above!")

    text = format_multi_bq(
        bq(f"<b>🌐 {t_title}</b>"),
        bq(f"🔑 <b>{t_acc}</b> <code>{acc_name}</code>\n\n<b>{t_doms}</b>\n" + "\n\n".join(lines)),
        bq(f"💡 <i>{t_guide}</i>")
    )

    buttons.append([
        cbtn("➕ Add Custom Domain", f"dom_add_prompt:{app_name}", style="success"),
        cbtn("🔄 Refresh", f"app_domains:{app_name}", style="primary")
    ])
    buttons.append([
        cbtn("🔙 Back to App", f"app_view:{app_name}", style="default"),
        cbtn("⚙️ Settings", "settings_main", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_domains:(.+)$"))
async def cb_app_domains(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    text, markup = await build_domains_menu(user_id, app_name)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^dom_add_prompt:(.+)$"))
async def cb_dom_add_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    _USER_DOMAIN_STATE[user_id] = app_name

    text = format_multi_bq(
        bq(f"<b>➕ {font(f'Add Custom Domain: {app_name}')}</b>"),
        bq(
            f"👉 <b>{font('Send your domain hostname in this format:')}</b>\n"
            f"<code>/adddomain {app_name} mybot.yourdomain.com</code>\n\n"
            f"<i>{font('Or simply send your domain name directly as a message now!')}</i>"
        )
    )
    buttons = [[cbtn("Cancel", f"app_domains:{app_name}", style="danger")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^dom_del_confirm:(.+?):(.+?):(.+)$"))
async def cb_dom_del_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    domain_id = cq.matches[0].group(2)
    hostname = cq.matches[0].group(3)

    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Domain Removal')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to remove domain:')} <code>{hostname}</code>?")
    )
    buttons = [
        [cbtn("Yes, Delete Domain", f"dom_del_execute:{app_name}:{domain_id}", style="danger")],
        [cbtn("Cancel", f"app_domains:{app_name}", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons))

@Client.on_callback_query(filters.regex(r"^dom_del_execute:(.+?):(.+)$"))
async def cb_dom_del_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    domain_id = cq.matches[0].group(2)

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, res = await client_api.delete_domain(app_name, domain_id)

    if ok:
        await cq.answer("✅ Domain removed successfully!", show_alert=True)
        text, markup = await build_domains_menu(user_id, app_name)
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.answer(f"❌ Failed: {res}", show_alert=True)

@Client.on_message(filters.command(["domains", "domain"]) & filters.private)
async def domains_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    app_name = message.command[1].strip() if len(message.command) > 1 else await get_active_app(user_id)
    if not app_name:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Missing App Name!')}</b>"),
                bq("<i>Usage:</i> <code>/domains &lt;app_name&gt;</code>")
            )
        )
    text, markup = await build_domains_menu(user_id, app_name)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("adddomain") & filters.private)
async def adddomain_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/adddomain &lt;app_name&gt; &lt;hostname&gt;</code>\n<i>Example:</i> <code>/adddomain my-bot api.example.com</code>")
            )
        )
    app_name = message.command[1].strip()
    hostname = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Adding domain')} <code>{hostname}</code> {font('to')} <code>{app_name}</code>...</i>")))
    ok, res = await client_api.create_domain(app_name, hostname)

    if ok:
        cname = res.get("cname", "cname.herokudns.com")
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Domain Added Successfully!')}</b>"),
                bq(
                    f"🌐 <b>{font('Domain:')}</b> <code>{hostname}</code>\n"
                    f"🔗 <b>{font('CNAME Target:')}</b> <code>{cname}</code>\n"
                    f"🛡️ <b>{font('SSL ACM:')}</b> 🟢 Auto-Provisioning"
                )
            ),
            reply_markup=ikb([[cbtn("View Domains List", f"app_domains:{app_name}", style="primary")]])
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Add Domain!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
