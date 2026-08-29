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
import io
import math
from pyrogram import Client, filters, types
from mongo.accounts import get_active_account
from mongo.apps import get_active_app
from utils.heroku_api import HerokuAPI
from utils.dumper import dump_to_yukiapi
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

VARS_PER_PAGE = 8

async def build_vars_view(
    user_id: int,
    app_name: str,
    page: int = 1,
    mask_secrets: bool = True
) -> tuple[str, types.InlineKeyboardMarkup]:
    api_key, acc_name, _ = await get_active_account(user_id)
    if not api_key:
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('No Account Connected!')}</b>"))
        return text, ikb([[cbtn("Back", "apps_list:1", style="danger")]])

    client = HerokuAPI(api_key)
    ok, vars_data = await client.get_config_vars(app_name)

    if not ok:
        text = format_multi_bq(
            bq(f"<b>{config.P_CROSS} {font('Failed to Fetch Config Vars')}</b>"),
            bq(f"⚠️ <b>{font('Error:')}</b> <code>{html.escape(str(vars_data))}</code>")
        )
        return text, ikb([[cbtn("Back to App", f"app_view:{app_name}", style="danger")]])

    if not vars_data:
        text = format_multi_bq(
            bq(f"<b>{config.P_VARS} {font(f'Config Vars: {app_name}')}</b>"),
            bq(f"<i>{font('No environment config variables found for this app.')}</i>"),
            bq(f"💡 <i>{font('Use /setvar <app> <KEY> <VAL> to add your first variable!')}</i>")
        )
        buttons = [
            [cbtn("Back to App", f"app_view:{app_name}", style="default")]
        ]
        return text, ikb(buttons)

    sorted_keys = sorted(vars_data.keys())
    total_vars = len(sorted_keys)
    total_pages = max(1, math.ceil(total_vars / VARS_PER_PAGE))
    current_page = max(1, min(page, total_pages))

    start_idx = (current_page - 1) * VARS_PER_PAGE
    end_idx = start_idx + VARS_PER_PAGE
    page_keys = sorted_keys[start_idx:end_idx]

    var_lines = []
    for k in page_keys:
        val_str = str(vars_data[k])
        if mask_secrets and len(val_str) > 4:
            display_val = val_str[:2] + "•" * min(len(val_str)-4, 8) + val_str[-2:]
        else:
            display_val = val_str
        var_lines.append(f"• <b>{html.escape(k)}:</b> <code>{html.escape(display_val)}</code>")

    formatted_vars = "\n".join(var_lines)
    mask_badge = f"🛡️ <b>{font('MASKED SECRETS')}</b>" if mask_secrets else f"👁️ <b>{font('UNMASKED (RAW)')}</b>"

    t_title = font(f"Config Vars: {app_name} ({total_vars})")
    t_acc = font("Account:")
    t_page = font("Page:")
    t_mode = font("Mode:")

    text = format_multi_bq(
        bq(f"<b>{config.P_VARS} {t_title}</b>"),
        bq(
            f"🔑 <b>{t_acc}</b> <code>{acc_name}</code> | 📄 <b>{t_page}</b> <code>{current_page}/{total_pages}</code>\n"
            f"🔒 <b>{t_mode}</b> {mask_badge}"
        ),
        bq(formatted_vars),
        bq(
            f"💡 <i>{font('To set a variable:')}</i> <code>/setvar {app_name} KEY VALUE</code>\n"
            f"💡 <i>{font('To delete a variable:')}</i> <code>/delvar {app_name} KEY</code>"
        )
    )

    mask_int = 1 if mask_secrets else 0
    toggle_mask_text = "Unmask Vars" if mask_secrets else "Mask Vars"
    toggle_mask_cb = f"app_vars:{app_name}:{current_page}:0" if mask_secrets else f"app_vars:{app_name}:{current_page}:1"

    buttons = []
    if total_pages > 1:
        nav_row = []
        if current_page > 1:
            nav_row.append(cbtn("Prev", f"app_vars:{app_name}:{current_page - 1}:{mask_int}", style="primary"))
        nav_row.append(cbtn(f"📄 {current_page}/{total_pages}", f"app_vars:{app_name}:{current_page}:{mask_int}", style="default", raw_text=True))
        if current_page < total_pages:
            nav_row.append(cbtn("Next", f"app_vars:{app_name}:{current_page + 1}:{mask_int}", style="primary"))
        buttons.append(nav_row)

    buttons.append([
        cbtn("Dump to Yuki", f"app_vars_dump:{app_name}", style="primary"),
        cbtn("Export .ENV", f"app_vars_export:{app_name}", style="primary")
    ])
    buttons.append([
        cbtn(toggle_mask_text, toggle_mask_cb, style="primary"),
        cbtn("Back to App", f"app_view:{app_name}", style="danger")
    ])

    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^app_vars_active$"))
async def cb_app_vars_active(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    active_app = await get_active_app(user_id)
    if not active_app:
        return await cq.answer("⚠️ No active app selected! Choose an app first from /apps", show_alert=True)
    text, markup = await build_vars_view(user_id, active_app, page=1, mask_secrets=True)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_vars:(.+?)(?::(\d+))?(?::(\d+))?$"))
async def cb_app_vars(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    page = int(cq.matches[0].group(2)) if cq.matches[0].group(2) else 1
    mask_secrets = bool(int(cq.matches[0].group(3))) if cq.matches[0].group(3) is not None else True

    text, markup = await build_vars_view(user_id, app_name, page=page, mask_secrets=mask_secrets)
    await cq.message.edit_text(text, reply_markup=markup)

@Client.on_callback_query(filters.regex(r"^app_vars_dump:(.+)$"))
async def cb_app_vars_dump(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("🌐 Generating .env dump on yukiapi.site...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, vars_data = await client_api.get_config_vars(app_name)

    if not ok:
        return await cq.answer(f"❌ Error: {vars_data}", show_alert=True)

    env_content = "\n".join(f"{k}={v}" for k, v in sorted(vars_data.items()))
    dump_ok, url = await dump_to_yukiapi(env_content, filename=f"{app_name}_config.env")

    if not dump_ok:
        return await cq.answer(f"❌ Dump failed: {url}", show_alert=True)

    text = format_multi_bq(
        bq(f"<b>{config.P_VARS} {font('Config Vars Dumped Successfully!')}</b>"),
        bq(
            f"📱 <b>{font('App Name:')}</b> <code>{app_name}</code>\n"
            f"📊 <b>{font('Total Vars:')}</b> {len(vars_data)} variables\n"
            f"🌐 <b>{font('Web Link:')}</b> <a href='{url}'>{url}</a>"
        ),
        bq(f"⚠️ <i>{font('Caution: This paste contains live environment secrets. Keep it secure and do not share publicly.')}</i>")
    )
    buttons = [
        [cbtn("Open Env Online", url=url, style="primary")],
        [
            cbtn("Copy Link", copy_text=url, raw_text=True),
            cbtn("Back to Vars", f"app_vars:{app_name}:1:1", style="danger")
        ]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^app_vars_export:(.+)$"))
async def cb_app_vars_export(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    app_name = cq.matches[0].group(1)
    await cq.answer("📄 Generating .env file...")

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)
    ok, vars_data = await client_api.get_config_vars(app_name)

    if not ok:
        return await cq.answer(f"❌ Error: {vars_data}", show_alert=True)

    env_content = "# Heroku Application Environment Backup\n"
    env_content += f"# App: {app_name}\n\n"
    env_content += "\n".join(f"{k}={v}" for k, v in sorted(vars_data.items()))

    bio = io.BytesIO(env_content.encode("utf-8"))
    bio.name = f"{app_name}.env"

    caption = format_multi_bq(
        bq(f"<b>{config.P_VARS} {font('Heroku Env Backup:')} <code>{app_name}</code></b>"),
        bq(f"📊 <b>Variables:</b> {len(vars_data)} | 🔒 <b>Keep this file private!</b>")
    )
    await cq.message.reply_document(document=bio, caption=caption)
    await cq.answer("✅ .env file sent!")

@Client.on_message(filters.command("setvar") & filters.private)
async def setvar_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 4:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq(
                    "<i>Usage:</i> <code>/setvar &lt;app_name&gt; &lt;KEY&gt; &lt;VALUE&gt;</code>\n"
                    "<i>Example:</i> <code>/setvar my-bot BOT_TOKEN 123456:ABC-DEF</code>"
                )
            )
        )

    app_name = message.command[1].strip()
    var_key = message.command[2].strip()
    var_val = " ".join(message.command[3:]).strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Setting')} <code>{var_key}</code> {font('on')} <code>{app_name}</code>...</i>")))
    ok, res = await client_api.set_config_vars(app_name, {var_key: var_val})

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Config Var Set Successfully!')}</b>"),
                bq(
                    f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n"
                    f"🔑 <b>{font('Key:')}</b> <code>{var_key}</code>\n"
                    f"📝 <b>{font('Value:')}</b> <code>{var_val}</code>"
                )
            )
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Set Var!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )

@Client.on_message(filters.command("delvar") & filters.private)
async def delvar_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if len(message.command) < 3:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq(
                    "<i>Usage:</i> <code>/delvar &lt;app_name&gt; &lt;KEY&gt;</code>\n"
                    "<i>Example:</i> <code>/delvar my-bot OLD_KEY</code>"
                )
            )
        )

    app_name = message.command[1].strip()
    var_key = message.command[2].strip()

    api_key, _, _ = await get_active_account(user_id)
    client_api = HerokuAPI(api_key)

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font('Deleting')} <code>{var_key}</code> {font('from')} <code>{app_name}</code>...</i>")))
    ok, res = await client_api.del_config_var(app_name, var_key)

    if ok:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CHECK} {font('Config Var Deleted Successfully!')}</b>"),
                bq(
                    f"📱 <b>{font('App:')}</b> <code>{app_name}</code>\n"
                    f"🗑️ <b>{font('Deleted Key:')}</b> <code>{var_key}</code>"
                )
            )
        )
    else:
        await status_msg.edit_text(
            format_multi_bq(
                bq(f"<b>{config.P_CROSS} {font('Failed to Delete Var!')}</b>"),
                bq(f"⚠️ <b>Error:</b> <code>{html.escape(str(res))}</code>")
            )
        )
