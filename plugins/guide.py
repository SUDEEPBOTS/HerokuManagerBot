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

from pyrogram import Client, filters, types, errors
from utils.keyboards import cbtn, ikb
from utils.fonts import font, bq, format_multi_bq
import config

GUIDE_CHAPTERS = {
    "account": {
        "title": "Getting Started: Link Heroku Account",
        "icon": "🔑",
        "btn_title": "Account Setup",
        "content": (
            "1️⃣ <b>Get your Heroku API Key:</b>\n"
            "• Open <a href='https://dashboard.heroku.com/account'>https://dashboard.heroku.com/account</a> in your browser.\n"
            "• Scroll down to <b>API Key</b> section ➡️ Click <b>Reveal</b> (or <b>Regenerate API Key</b>).\n"
            "• Copy the revealed key.\n\n"
            "2️⃣ <b>Link Key to HerokuBot:</b>\n"
            "• Send: <code>/addacc &lt;AccountName&gt; &lt;API_KEY&gt;</code>\n"
            "• <i>Example:</i> <code>/addacc MainAccount HRKU-xxxx...</code>\n"
            "• Or simply send your API key directly in this chat!\n\n"
            "3️⃣ <b>Multi-Account Management:</b>\n"
            "• You can connect multiple Heroku accounts and switch between them anytime via <code>/accounts</code>."
        )
    },
    "deploy": {
        "title": "1-Click GitHub & ZIP Deployments",
        "icon": "🚀",
        "btn_title": "Deploy Guide",
        "content": (
            "1️⃣ <b>Pre-Configured GitHub Bots:</b>\n"
            "• Click <b>Quick Deploy</b> on the main dashboard.\n"
            "• Select from 12+ popular bots (Yukki Music, FileSharing, Userbot, Session Gen, AI Bot).\n\n"
            "2️⃣ <b>Deploy Custom GitHub URLs:</b>\n"
            "• Send: <code>/deploy https://github.com/User/Repo [AppName]</code>\n"
            "• Or click <b>Custom Git URL</b> and send the link.\n\n"
            "3️⃣ <b>Deploy Private ZIP Archives:</b>\n"
            "• Send your private bot <code>.zip</code> or <code>.tar.gz</code> code file directly to the bot.\n"
            "• The bot converts it in memory, uploads to S3, and triggers the build engine!"
        )
    },
    "dynos": {
        "title": "Dyno Control, Scaling & Metrics",
        "icon": "⚡",
        "btn_title": "Dyno Control",
        "content": (
            "1️⃣ <b>Restarting Apps:</b>\n"
            "• Send: <code>/restart &lt;app_name&gt;</code> to restart all dynos in 3 seconds.\n\n"
            "2️⃣ <b>Scaling Dynos ON / OFF:</b>\n"
            "• Turn Worker ON: <code>/scale &lt;app&gt; 1 worker</code>\n"
            "• Turn Worker OFF: <code>/scale &lt;app&gt; 0 worker</code>\n"
            "• Web Process: <code>/scale &lt;app&gt; 1 web</code>\n\n"
            "3️⃣ <b>Live Visual Resource Metrics:</b>\n"
            "• Send: <code>/metrics &lt;app_name&gt;</code> to view real-time RAM & CPU load graphs."
        )
    },
    "logs": {
        "title": "Real-Time Live Logs & Crash Dumps",
        "icon": "📋",
        "btn_title": "Logs & Drains",
        "content": (
            "1️⃣ <b>Stream Live Logplex Output:</b>\n"
            "• Send: <code>/logs &lt;app_name&gt;</code> to view real-time terminal runtime logs.\n\n"
            "2️⃣ <b>Share Logs via Web Paste:</b>\n"
            "• Click <b>Dump Logs</b> to push 1000 lines to a secure dark-paste web link on YukiAPI.\n\n"
            "3️⃣ <b>Download Full .LOG File:</b>\n"
            "• Click <b>Send as .LOG</b> to receive raw log files directly in Telegram.\n\n"
            "4️⃣ <b>Crashes & Error Isolation:</b>\n"
            "• Tap <b>Errors Only</b> to filter out system noise and isolate stack tracebacks."
        )
    },
    "vars": {
        "title": "Config Vars (.ENV) & Backups",
        "icon": "⚙️",
        "btn_title": "Config (.ENV)",
        "content": (
            "1️⃣ <b>View & Manage Variables:</b>\n"
            "• Send: <code>/vars &lt;app_name&gt;</code> to browse paginated config variables.\n\n"
            "2️⃣ <b>Set or Update Variable:</b>\n"
            "• Send: <code>/setvar &lt;app&gt; BOT_TOKEN 123456:ABC...</code>\n\n"
            "3️⃣ <b>Delete Variable:</b>\n"
            "• Send: <code>/delvar &lt;app&gt; OLD_KEY</code>\n\n"
            "4️⃣ <b>Encrypted Backup Export:</b>\n"
            "• Send <code>/backup &lt;app&gt;</code> to download a full encrypted JSON & .env backup archive."
        )
    },
    "twofa": {
        "title": "2FA Authenticator & QR Scanner",
        "icon": "🔐",
        "btn_title": "2FA & Tools",
        "content": (
            "1️⃣ <b>Scan QR Code Screenshot:</b>\n"
            "• Screenshot any 2FA QR code from Heroku, Google, or GitHub and send it here.\n"
            "• The bot scans the image and generates your 6-digit live OTP instantly!\n\n"
            "2️⃣ <b>Manual Key OTP Generation:</b>\n"
            "• Send: <code>/2fa JBSWY3DPEHPK3PXP</code> for instant live OTP.\n\n"
            "3️⃣ <b>Multi-Account 2FA Vault:</b>\n"
            "• Save your 2FA accounts to the Secure Vault for 1-click codes without re-scanning!\n\n"
            "4️⃣ <b>1-Tap Copy:</b>\n"
            "• Tap the green copy button to paste the OTP code directly into Heroku."
        )
    }
}

def build_guide_grid_menu() -> tuple[str, types.InlineKeyboardMarkup]:
    t_header = font("HerokuBot Complete User Walkthrough")
    t_desc = font("Welcome to the User Guide! Select any chapter below to learn how to operate your Heroku cloud manager:")

    text = format_multi_bq(
        bq(f"<b>📖 {t_header}</b>"),
        bq(f"💡 <i>{t_desc}</i>")
    )

    buttons = [
        [
            cbtn(f"🔑 {font('Account Setup')}", "guide_ch:account", style="primary", raw_text=True),
            cbtn(f"🚀 {font('Deploy Guide')}", "guide_ch:deploy", style="primary", raw_text=True),
            cbtn(f"⚡ {font('Dyno Control')}", "guide_ch:dynos", style="primary", raw_text=True)
        ],
        [
            cbtn(f"📋 {font('Logs & Drains')}", "guide_ch:logs", style="primary", raw_text=True),
            cbtn(f"⚙️ {font('Config (.ENV)')}", "guide_ch:vars", style="primary", raw_text=True),
            cbtn(f"🔐 {font('2FA & Tools')}", "guide_ch:twofa", style="primary", raw_text=True)
        ],
        [
            cbtn(f"❓ {font('Commands Help')}", "help_main_grid", style="success", raw_text=True),
            cbtn(f"🔙 {font('Back to Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

def build_guide_chapter_card(ch_key: str) -> tuple[str, types.InlineKeyboardMarkup]:
    ch_data = GUIDE_CHAPTERS.get(ch_key, GUIDE_CHAPTERS["account"])
    t_title = font(ch_data["title"])

    text = format_multi_bq(
        bq(f"<b>{ch_data['icon']} {t_title}</b>"),
        bq(ch_data["content"], expandable=True),
        bq(f"💡 <i>{font('Use buttons below to return to the User Guide or Main Dashboard:')}</i>")
    )

    buttons = [
        [
            cbtn(f"🔙 {font('Back to Guide Menu')}", "guide_main_grid", style="primary", raw_text=True),
            cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["guide", "tutorial", "howtouse"]) & filters.private)
async def guide_cmd(client: Client, message: types.Message):
    text, markup = build_guide_grid_menu()
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

@Client.on_callback_query(filters.regex(r"^(guide_main_grid|guide_main|guide_page:1)$"))
async def cb_guide_main_grid(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_guide_grid_menu()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^guide_ch:(.+)$"))
async def cb_guide_chapter(client: Client, cq: types.CallbackQuery):
    ch_key = cq.matches[0].group(1)
    await cq.answer()
    text, markup = build_guide_chapter_card(ch_key)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^guide_page:(\d+)$"))
async def cb_guide_page_fallback(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_guide_grid_menu()
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass
