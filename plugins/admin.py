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
import os
import sys
import time
import asyncio
import psutil
from pyrogram import Client, filters, types
from mongo.sudo import is_sudo, get_sudo_list
from mongo.users import get_all_users, get_users_count, ban_user, unban_user, get_banned_users
from mongo.system import is_maintenance_mode, set_maintenance_mode, get_fsub_config, set_fsub_config
from mongo.db import db
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
from utils.dumper import dump_to_yukiapi
import config

_BROADCAST_STATE = {}

async def build_admin_panel(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    if not await is_sudo(user_id):
        text = format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Access Denied: Owner/Sudo Only!')}</b>"))
        return text, ikb([[cbtn("Back to Dashboard", "dashboard_main", style="danger")]])

    total_users = await get_users_count()
    banned_list = await get_banned_users()
    is_maint = await is_maintenance_mode()
    maint_badge = "🔴 <b>MAINTENANCE ACTIVE</b>" if is_maint else "🟢 <b>NORMAL (OPEN)</b>"

    fsub_cfg = await get_fsub_config()
    fsub_badge = "🟢 <b>ACTIVE</b>" if fsub_cfg.get("enabled") else "🔴 <b>DISABLED</b>"

    mem = psutil.virtual_memory()
    cpu = psutil.cpu_percent(interval=None)
    proc = psutil.Process(os.getpid())
    bot_ram = round(proc.memory_info().rss / (1024 * 1024), 1)

    t_title = font("Enterprise Admin & Owner Control Panel")
    t_stat = font("System Status:")
    t_fsub = font("Must Join (F-Sub):")
    t_users = font("Registered Users:")
    t_bans = font("Banned Users:")
    t_sys = font("Server RAM / CPU:")
    t_botram = font("Bot Process RAM:")

    text = format_multi_bq(
        bq(f"<b>👑 {t_title}</b>"),
        bq(
            f"⚡ <b>{t_stat}</b> {maint_badge}\n"
            f"📢 <b>{t_fsub}</b> {fsub_badge}\n"
            f"👤 <b>{t_users}</b> <code>{total_users} Users</code>\n"
            f"🚫 <b>{t_bans}</b> <code>{len(banned_list)} Users</code>\n"
            f"🖥️ <b>{t_sys}</b> <code>{mem.percent}% RAM | {cpu}% CPU</code>\n"
            f"💎 <b>{t_botram}</b> <code>{bot_ram} MB</code>"
        ),
        bq(f"🔒 <i>{font('Super-Admin privileges verified. Select an administrative operation below:')}</i>")
    )

    maint_btn_text = "Disable Maintenance" if is_maint else "Enable Maintenance"
    maint_btn_style = "success" if is_maint else "danger"

    buttons = [
        [
            cbtn("📢 Broadcast Message", "admin_broadcast_prompt", style="primary"),
            cbtn(maint_btn_text, f"admin_maint_toggle:{int(not is_maint)}", style=maint_btn_style)
        ],
        [
            cbtn("📢 Must Join (F-Sub)", "admin_fsub_menu", style="primary"),
            cbtn("📊 Global Bot Stats", "admin_stats_view", style="primary")
        ],
        [
            cbtn("🔨 Ban / Unban User", "admin_ban_menu", style="primary"),
            cbtn("👑 Sudo Admin List", "admin_sudo_list", style="primary")
        ],
        [
            cbtn("📜 Bot Console Logs", "admin_bot_logs", style="primary"),
            cbtn("🔄 Reboot Bot Engine", "admin_reboot_confirm", style="danger")
        ],
        [
            cbtn("🔙 Back to Dashboard", "dashboard_main", style="default")
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["admin", "owner", "panel"]) & filters.private)
async def admin_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Unauthorized Access!')}</b>")))
    text, markup = await build_admin_panel(user_id)
    await message.reply(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_panel_main$"))
async def cb_admin_panel(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)
    text, markup = await build_admin_panel(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_maint_toggle:(\d+)$"))
async def cb_admin_maint_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)
    new_state = bool(int(cq.matches[0].group(1)))
    await set_maintenance_mode(new_state)
    status_txt = "ENABLED (Users Locked Out)" if new_state else "DISABLED (Bot Open)"
    await cq.answer(f"✅ Maintenance Mode {status_txt}!", show_alert=True)
    text, markup = await build_admin_panel(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

# ═════════════════════════════════════════════════════════════════════
# MUST JOIN (F-SUB) ADMIN SUITE
# ═════════════════════════════════════════════════════════════════════
async def build_fsub_menu(user_id: int) -> tuple[str, types.InlineKeyboardMarkup]:
    fsub_cfg = await get_fsub_config()
    is_enabled = fsub_cfg.get("enabled", False)
    target_chat = fsub_cfg.get("chat_id", "") or "Not Set"
    invite_link = fsub_cfg.get("invite_link", "") or "Auto-Generated"

    status_badge = "🟢 <b>ENABLED (Active Protection)</b>" if is_enabled else "🔴 <b>DISABLED (Open Access)</b>"

    t_title = font("Must Join (Force-Subscribe) Settings")
    t_status = font("Current Status:")
    t_chan = font("Target Channel/Group:")
    t_link = font("Invite Link:")
    t_guide = font("To set or update the required channel, use:")

    text = format_multi_bq(
        bq(f"<b>📢 {t_title}</b>"),
        bq(
            f"⚡ <b>{t_status}</b> {status_badge}\n"
            f"📢 <b>{t_chan}</b> <code>{target_chat}</code>\n"
            f"🔗 <b>{t_link}</b> <code>{invite_link}</code>"
        ),
        bq(
            f"👉 <b>{t_guide}</b>\n"
            f"<code>/setfsub @YourChannelUsername [custom_link]</code>\n"
            f"<code>/setfsub -1001234567890 https://t.me/+invite...</code>\n\n"
            f"<i>{font('To disable completely, use /delfsub or click below.')}</i>"
        )
    )

    toggle_txt = "Disable Must Join" if is_enabled else "Enable Must Join"
    toggle_style = "danger" if is_enabled else "success"

    buttons = [
        [
            cbtn(toggle_txt, f"admin_fsub_toggle:{int(not is_enabled)}", style=toggle_style),
            cbtn("🗑️ Clear / Reset", "admin_fsub_reset", style="danger")
        ],
        [cbtn("🔙 Back to Admin Panel", "admin_panel_main", style="primary")]
    ]
    return text, ikb(buttons)

@Client.on_callback_query(filters.regex(r"^admin_fsub_menu$"))
async def cb_admin_fsub_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_fsub_toggle:(\d+)$"))
async def cb_admin_fsub_toggle(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    new_state = bool(int(cq.matches[0].group(1)))
    fsub = await get_fsub_config()
    if new_state and not fsub.get("chat_id"):
        return await cq.answer("⚠️ Please set a channel first using /setfsub @YourChannel!", show_alert=True)

    await set_fsub_config(new_state)
    await cq.answer(f"✅ Must Join {'Enabled' if new_state else 'Disabled'}!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_fsub_reset$"))
async def cb_admin_fsub_reset(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await set_fsub_config(enabled=False, chat_id="", invite_link="")
    await cq.answer("🗑️ Must Join settings cleared!", show_alert=True)
    text, markup = await build_fsub_menu(user_id)
    await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command(["setfsub", "fsub", "mustjoin"]) & filters.private)
async def setfsub_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Invalid Syntax!')}</b>"),
                bq("<i>Usage:</i> <code>/setfsub &lt;@channel_username_or_chat_id&gt; [invite_link]</code>\n<i>Example:</i> <code>/setfsub @SUDEEPBOTS</code>")
            )
        )
    target_chat = message.command[1].strip()
    invite_link = message.command[2].strip() if len(message.command) > 2 else ""

    # Enable and save
    await set_fsub_config(enabled=True, chat_id=target_chat, invite_link=invite_link)
    await message.reply(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Must Join Channel Configured!')}</b>"),
            bq(
                f"📢 <b>{font('Target Channel:')}</b> <code>{target_chat}</code>\n"
                f"🔗 <b>{font('Invite Link:')}</b> <code>{invite_link if invite_link else 'Auto'}</code>\n"
                f"⚡ <b>{font('Status:')}</b> 🟢 <b>ENABLED</b>"
            )
        ),
        reply_markup=ikb([[cbtn("Open F-Sub Settings", "admin_fsub_menu", style="primary")]])
    )

@Client.on_message(filters.command(["delfsub", "rmfsub"]) & filters.private)
async def delfsub_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    await set_fsub_config(enabled=False, chat_id="", invite_link="")
    await message.reply(format_multi_bq(bq(f"<b>{config.P_CHECK} {font('Must Join Disabled and Cleared!')}</b>")))

# ═════════════════════════════════════════════════════════════════════
# GLOBAL STATS, BROADCAST & BANS
# ═════════════════════════════════════════════════════════════════════
@Client.on_callback_query(filters.regex(r"^admin_stats_view$"))
async def cb_admin_stats(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized Access!", show_alert=True)

    users_count = await get_users_count()
    accs_count = await db.accounts.count_documents({}) if db is not None else 0
    apps_count = await db.active_apps.count_documents({}) if db is not None else 0
    sudo_users = await get_sudo_list()

    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    boot_time = round(time.time() - psutil.boot_time())
    days, rem = divmod(boot_time, 86400)
    hours, rem = divmod(rem, 3600)
    mins, _ = divmod(rem, 60)
    uptime_str = f"{days}d {hours}h {mins}m"

    t_title = font("Global Infrastructure Diagnostics")
    text = format_multi_bq(
        bq(f"<b>📊 {t_title}</b>"),
        bq(
            f"👤 <b>{font('Registered Users:')}</b> <code>{users_count}</code>\n"
            f"🔑 <b>{font('Linked Heroku Keys:')}</b> <code>{accs_count}</code>\n"
            f"📱 <b>{font('Active App Contexts:')}</b> <code>{apps_count}</code>\n"
            f"👑 <b>{font('Sudo Admins:')}</b> <code>{len(sudo_users)}</code>"
        ),
        bq(
            f"🖥️ <b>{font('Server Uptime:')}</b> <code>{uptime_str}</code>\n"
            f"🧠 <b>{font('RAM Usage:')}</b> <code>{mem.used // (1024*1024)}MB / {mem.total // (1024*1024)}MB ({mem.percent}%)</code>\n"
            f"💾 <b>{font('Disk Storage:')}</b> <code>{disk.used // (1024*1024*1024)}GB / {disk.total // (1024*1024*1024)}GB ({disk.percent}%)</code>\n"
            f"💎 <b>{font('Engine:')}</b> <code>Kurigram v2.2.25 (Layer 228)</code>"
        )
    )
    buttons = [[cbtn("🔙 Back to Admin Panel", "admin_panel_main", style="primary")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_sudo_list$"))
async def cb_admin_sudo_list(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)

    sudo_users = await get_sudo_list()
    lines = []
    for uid in sudo_users:
        badge = "👑 <b>SUPER OWNER</b>" if uid == config.OWNER_ID else "🛡️ <b>SUDO ADMIN</b>"
        lines.append(f"• <code>{uid}</code> — {badge}")

    text = format_multi_bq(
        bq(f"<b>👑 {font('Sudo Administrators List')}</b>"),
        bq("\n".join(lines)),
        bq(f"💡 <i>{font('To promote or demote, use /sudo <user_id> or /rmsudo <user_id>')}</i>")
    )
    buttons = [[cbtn("🔙 Back to Admin Panel", "admin_panel_main", style="primary")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_broadcast_prompt$"))
async def cb_broadcast_prompt(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    _BROADCAST_STATE[user_id] = True

    text = format_multi_bq(
        bq(f"<b>📢 {font('Global Broadcast Engine')}</b>"),
        bq(
            f"👉 <b>{font('How to broadcast:')}</b>\n"
            f"Reply to any message (Text, Photo, Document, Video) with:\n"
            f"<code>/broadcast</code> (Sends copy)\n"
            f"<code>/broadcast pin</code> (Sends copy & pins)\n\n"
            f"<i>{font('Or send your broadcast text message directly as a reply to this prompt!')}</i>"
        )
    )
    buttons = [[cbtn("Cancel", "admin_panel_main", style="danger")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command(["broadcast", "gcast"]) & filters.private)
async def broadcast_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_CROSS} {font('Owner/Sudo only command!')}</b>")))

    msg_to_broadcast = message.reply_to_message or (message if len(message.command) > 1 else None)
    if not msg_to_broadcast:
        return await message.reply(
            format_multi_bq(
                bq(f"<b>{config.P_WARN} {font('Broadcast Error')}</b>"),
                bq("<i>Please reply to the message you want to broadcast!</i>\n<code>/broadcast [pin]</code>")
            )
        )

    all_users = await get_all_users()
    if not all_users:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} {font('No registered users found in DB!')}</b>")))

    should_pin = "pin" in message.text.lower()
    total = len(all_users)
    sent, failed, blocked = 0, 0, 0

    status_msg = await message.reply(format_multi_bq(bq(f"⚡ <i>{font(f'Starting Global Broadcast to {total} users...')}</i>")))

    start_time = time.time()
    last_update = time.time()

    for idx, uid in enumerate(all_users, 1):
        try:
            if message.reply_to_message:
                forwarded = await message.reply_to_message.copy(chat_id=uid)
            else:
                broadcast_content = message.text.split(None, 1)[1]
                forwarded = await client.send_message(chat_id=uid, text=broadcast_content)

            if should_pin:
                try:
                    await forwarded.pin(both_sides=True)
                except Exception:
                    pass
            sent += 1
        except Exception as e:
            err_str = str(e).lower()
            if "blocked" in err_str or "user_deactivated" in err_str or "peer_id_invalid" in err_str:
                blocked += 1
            else:
                failed += 1

        if time.time() - last_update > 4 or idx == total:
            last_update = time.time()
            pct = round((idx / total) * 100, 1)
            try:
                await status_msg.edit_text(
                    format_multi_bq(
                        bq(f"<b>📢 {font('Broadcast in Progress...')}</b>"),
                        bq(
                            f"📊 <b>{font('Progress:')}</b> <code>{idx}/{total} ({pct}%)</code>\n"
                            f"✅ <b>{font('Delivered:')}</b> <code>{sent}</code>\n"
                            f"🚫 <b>{font('Blocked:')}</b> <code>{blocked}</code>\n"
                            f"❌ <b>{font('Failed:')}</b> <code>{failed}</code>"
                        )
                    )
                )
            except Exception:
                pass
        await asyncio.sleep(0.05)

    duration = round(time.time() - start_time, 1)
    await status_msg.edit_text(
        format_multi_bq(
            bq(f"<b>{config.P_CHECK} {font('Global Broadcast Completed!')}</b>"),
            bq(
                f"👥 <b>{font('Total Recipients:')}</b> <code>{total}</code>\n"
                f"✅ <b>{font('Successful:')}</b> <code>{sent}</code>\n"
                f"🚫 <b>{font('Blocked/Deleted:')}</b> <code>{blocked}</code>\n"
                f"❌ <b>{font('Failed:')}</b> <code>{failed}</code>\n"
                f"⏱️ <b>{font('Time Taken:')}</b> <code>{duration}s</code>"
            )
        ),
        reply_markup=ikb([[cbtn("Back to Admin Panel", "admin_panel_main", style="primary")]])
    )

@Client.on_callback_query(filters.regex(r"^admin_ban_menu$"))
async def cb_ban_menu(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)

    banned = await get_banned_users()
    lines = []
    if banned:
        for b in banned[:8]:
            uid = b.get("user_id")
            reason = b.get("reason", "Violations")
            lines.append(f"• <code>{uid}</code>: <i>{reason}</i>")
    else:
        lines.append(f"<i>{font('No users are currently banned from this bot.')}</i>")

    text = format_multi_bq(
        bq(f"<b>🔨 {font('User Blacklist & Bans')}</b>"),
        bq(
            f"👉 <b>{font('Commands:')}</b>\n"
            f"• <code>/ban &lt;user_id&gt; [reason]</code>\n"
            f"• <code>/unban &lt;user_id&gt;</code>\n\n"
            f"<b>{font('Currently Banned:')}</b>\n" + "\n".join(lines)
        )
    )
    buttons = [[cbtn("🔙 Back to Admin Panel", "admin_panel_main", style="primary")]]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_message(filters.command("ban") & filters.private)
async def ban_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} Usage:</b> <code>/ban &lt;user_id&gt; [reason]</code>")))
    try:
        target_uid = int(message.command[1].strip())
    except ValueError:
        return await message.reply("Invalid user ID.")
    reason = " ".join(message.command[2:]).strip() or "Banned by administrator"
    await ban_user(target_uid, reason)
    await message.reply(
        format_multi_bq(
            bq(f"<b>🔨 {font('User Banned Successfully!')}</b>"),
            bq(f"👤 <b>User ID:</b> <code>{target_uid}</code>\n📝 <b>Reason:</b> <code>{reason}</code>")
        )
    )

@Client.on_message(filters.command("unban") & filters.private)
async def unban_cmd(client: Client, message: types.Message):
    user_id = message.from_user.id
    if not await is_sudo(user_id):
        return
    if len(message.command) < 2:
        return await message.reply(format_multi_bq(bq(f"<b>{config.P_WARN} Usage:</b> <code>/unban &lt;user_id&gt;</code>")))
    try:
        target_uid = int(message.command[1].strip())
    except ValueError:
        return await message.reply("Invalid user ID.")
    ok = await unban_user(target_uid)
    if ok:
        await message.reply(format_multi_bq(bq(f"<b>🔓 {font('User Unbanned Successfully!')}</b>"), bq(f"<code>{target_uid}</code> is now permitted to use the bot.")))
    else:
        await message.reply(f"User {target_uid} was not found in banned list.")

@Client.on_callback_query(filters.regex(r"^admin_bot_logs$"))
async def cb_bot_logs(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await cq.answer("📜 Exporting system logs...")

    proc = await asyncio.create_subprocess_shell(
        "tmux capture-pane -pt heroku_bot_run | tail -n 250",
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )
    stdout, _ = await proc.communicate()
    log_text = stdout.decode("utf-8") if stdout else "No recent console logs recorded."

    ok_dump, d_res = await dump_to_yukiapi(f"Herk0bot Console Logs\n{'='*40}\n\n" + log_text)
    if ok_dump and "url" in d_res:
        text = format_multi_bq(
            bq(f"<b>📜 {font('Bot System Console Logs')}</b>"),
            bq(f"🌐 <b>{font('Live Log URL:')}</b> <a href='{d_res['url']}'>{d_res['url']}</a>"),
            bq(f"🔒 <i>{font('Logs dumped securely via YukiAPI.')}</i>")
        )
        buttons = [
            [cbtn("Open Web Logs", url=d_res["url"], raw_text=True)],
            [cbtn("🔙 Back to Admin Panel", "admin_panel_main", style="primary")]
        ]
        await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    else:
        await cq.message.reply_text(f"<pre>{html.escape(log_text[-3000:])}</pre>")

@Client.on_callback_query(filters.regex(r"^admin_reboot_confirm$"))
async def cb_reboot_confirm(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    text = format_multi_bq(
        bq(f"<b>{config.P_WARN} {font('Confirm Bot Reboot')}</b>"),
        bq(f"⚠️ {font('Are you sure you want to gracefully reboot the bot engine?')}\n\n<i>{font('The bot will restart in 3 seconds.')}</i>")
    )
    buttons = [
        [cbtn("🔥 Yes, Reboot Bot", "admin_reboot_execute", style="danger")],
        [cbtn("Cancel", "admin_panel_main", style="success")]
    ]
    await cq.message.edit_text(text, reply_markup=ikb(buttons), link_preview_options=types.LinkPreviewOptions(is_disabled=True))

@Client.on_callback_query(filters.regex(r"^admin_reboot_execute$"))
async def cb_reboot_execute(client: Client, cq: types.CallbackQuery):
    user_id = cq.from_user.id
    if not await is_sudo(user_id):
        return await cq.answer("❌ Unauthorized!", show_alert=True)
    await cq.answer("🔄 Rebooting Heroku Manager Bot...")
    await cq.message.edit_text(format_multi_bq(bq(f"⚡ <i>{font('Rebooting bot process... Bot will be back online in 3 seconds!')}</i>")))
    os.execv(sys.executable, [sys.executable] + sys.argv)
