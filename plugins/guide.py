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

GUIDE_PAGES = [
    {
        "title": "Getting Started: Link Your Heroku Account",
        "icon": "🔑",
        "content": (
            "1️⃣ <b>Get your Heroku API Key:</b>\n"
            "• Open <a href='https://dashboard.heroku.com/account'>https://dashboard.heroku.com/account</a> in your browser.\n"
            "• Scroll down to <b>API Key</b> and click <b>Reveal</b>, then copy the key.\n\n"
            "2️⃣ <b>Link it to HerokuBot:</b>\n"
            "• Send: <code>/addacc MyAccount HRKU-xxxx-xxxx-xxxx</code>\n"
            "• Or click <b>Settings</b> ➡️ <b>Accounts</b> ➡️ <b>➕ Add Heroku Account</b>.\n\n"
            "3️⃣ <b>Multi-Account Support:</b>\n"
            "• You can connect unlimited Heroku accounts and switch between them anytime!"
        )
    },
    {
        "title": "1-Click GitHub Repository Deployments",
        "icon": "🚀",
        "content": (
            "1️⃣ <b>Deploying Popular Bots (Music, Userbot, FileStore):</b>\n"
            "• Click <b>Quick Deploy</b> on the main dashboard.\n"
            "• Select any pre-configured template like YukkiMusic or FileSharingBot.\n\n"
            "2️⃣ <b>Deploying Custom GitHub URLs:</b>\n"
            "• Send: <code>/deploy https://github.com/User/Repo [AppName]</code>\n"
            "• Or tap <b>Deploy Custom GitHub URL</b> and send your repo link.\n\n"
            "3️⃣ <b>Automatic Build & Dyno Startup:</b>\n"
            "• The bot automatically provisions the Heroku container, downloads the code tarball, compiles buildpacks, and spins up dynos!"
        )
    },
    {
        "title": "Dyno Control, Scaling & Metrics",
        "icon": "⚡",
        "content": (
            "1️⃣ <b>Restarting Broken / Stuck Apps:</b>\n"
            "• Send: <code>/restart &lt;app_name&gt;</code> to restart all dynos instantly.\n\n"
            "2️⃣ <b>Turning Dynos ON or OFF (Scaling):</b>\n"
            "• Turn Worker ON: <code>/scale &lt;app&gt; 1 worker</code>\n"
            "• Turn Worker OFF: <code>/scale &lt;app&gt; 0 worker</code>\n"
            "• Web Dyno: <code>/scale &lt;app&gt; 1 web</code>\n\n"
            "3️⃣ <b>Visual CPU & RAM Metrics:</b>\n"
            "• Send: <code>/metrics &lt;app_name&gt;</code> to see live graphical resource utilization!"
        )
    },
    {
        "title": "Real-Time Live Logs & Crash Dumps",
        "icon": "📋",
        "content": (
            "1️⃣ <b>Stream Live Logplex Output:</b>\n"
            "• Send: <code>/logs &lt;app_name&gt;</code> to view real-time terminal output.\n\n"
            "2️⃣ <b>Share Logs with Developers (Web Link):</b>\n"
            "• Click <b>Dump Logs</b> to push 1000 lines to a secure dark-paste link on YukiAPI.\n\n"
            "3️⃣ <b>Download Full .LOG File:</b>\n"
            "• Click <b>Send as .LOG</b> to receive raw log files directly in Telegram.\n\n"
            "4️⃣ <b>Crashes & Errors Filter:</b>\n"
            "• Tap <b>Errors Only</b> to filter out noise and isolate tracebacks."
        )
    },
    {
        "title": "Config Vars (Environment Variables) & Backups",
        "icon": "⚙️",
        "content": (
            "1️⃣ <b>View & Search Variables:</b>\n"
            "• Send: <code>/vars &lt;app_name&gt;</code> to view paginated environment variables.\n\n"
            "2️⃣ <b>Add or Update Variables:</b>\n"
            "• Send: <code>/setvar &lt;app&gt; BOT_TOKEN 123456:ABC...</code>\n\n"
            "3️⃣ <b>Delete Variables:</b>\n"
            "• Send: <code>/delvar &lt;app&gt; OLD_KEY</code>\n\n"
            "4️⃣ <b>1-Click .ENV & JSON Backup:</b>\n"
            "• Export a full encrypted backup of all config variables with 1 click!"
        )
    },
    {
        "title": "2FA Authenticator OTP & QR Scanner",
        "icon": "🔐",
        "content": (
            "1️⃣ <b>Scan QR Codes Automatically:</b>\n"
            "• Screenshot any 2FA QR code from Heroku, Google, or GitHub and send it here.\n"
            "• Bot extracts the secret and generates your 6-digit live OTP instantly!\n\n"
            "2️⃣ <b>Manual Key Generation:</b>\n"
            "• Send: <code>/2fa JBSWY3DPEHPK3PXP</code> for instant live OTP.\n\n"
            "3️⃣ <b>Save to Vault:</b>\n"
            "• Bookmark your 2FA accounts to get 1-click codes without re-scanning!\n\n"
            "4️⃣ <b>1-Tap Copy:</b>\n"
            "• Tap the green copy button to paste the OTP directly into Heroku."
        )
    }
]

def build_guide_card(page_idx: int) -> tuple[str, types.InlineKeyboardMarkup]:
    total_pages = len(GUIDE_PAGES)
    current_page = max(1, min(page_idx, total_pages))
    page_data = GUIDE_PAGES[current_page - 1]

    t_header = font("HerokuBot Complete User Walkthrough")
    t_title = font(page_data["title"])

    text = format_multi_bq(
        bq(f"<b>📖 {t_header}</b>"),
        bq(f"{page_data['icon']} <b>{t_title}</b>\n\n" + page_data["content"], expandable=True),
        bq(f"💡 <i>{font('Use the navigation buttons below to explore all chapters:')}</i>")
    )

    prev_p = current_page - 1
    next_p = current_page + 1

    nav_row = []
    if prev_p >= 1:
        nav_row.append(cbtn(f"⬅️ {font('Prev')}", f"guide_page:{prev_p}", style="primary", raw_text=True))
    else:
        nav_row.append(cbtn("⏹️", "noop", style="default", raw_text=True))

    nav_row.append(cbtn(f"📄 {current_page}/{total_pages}", "noop", style="default", raw_text=True))

    if next_p <= total_pages:
        nav_row.append(cbtn(f"{font('Next')} ➡️", f"guide_page:{next_p}", style="primary", raw_text=True))
    else:
        nav_row.append(cbtn("⏹️", "noop", style="default", raw_text=True))

    buttons = [
        nav_row,
        [
            cbtn(f"📱 {font('Apps')}", "guide_page:1", style="primary", raw_text=True),
            cbtn(f"🚀 {font('Deploy')}", "guide_page:2", style="primary", raw_text=True),
            cbtn(f"⚡ {font('Dynos')}", "guide_page:3", style="primary", raw_text=True)
        ],
        [
            cbtn(f"📋 {font('Logs')}", "guide_page:4", style="primary", raw_text=True),
            cbtn(f"⚙️ {font('Vars')}", "guide_page:5", style="primary", raw_text=True),
            cbtn(f"🔐 {font('2FA')}", "guide_page:6", style="primary", raw_text=True)
        ],
        [
            cbtn(f"🏠 {font('Main Dashboard')}", "dashboard_main", style="danger", raw_text=True)
        ]
    ]
    return text, ikb(buttons)

@Client.on_message(filters.command(["guide", "tutorial", "howtouse"]) & filters.private)
async def guide_cmd(client: Client, message: types.Message):
    text, markup = build_guide_card(1)
    await client.send_message(
        chat_id=message.chat.id,
        text=text,
        reply_markup=markup,
        link_preview_options=types.LinkPreviewOptions(is_disabled=True)
    )

@Client.on_callback_query(filters.regex(r"^guide_page:(\d+)$"))
async def cb_guide_page(client: Client, cq: types.CallbackQuery):
    page_idx = int(cq.matches[0].group(1))
    await cq.answer()
    text, markup = build_guide_card(page_idx)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^guide_main$"))
async def cb_guide_main(client: Client, cq: types.CallbackQuery):
    await cq.answer()
    text, markup = build_guide_card(1)
    try:
        await cq.message.edit_text(text, reply_markup=markup, link_preview_options=types.LinkPreviewOptions(is_disabled=True))
    except errors.MessageNotModified:
        pass

@Client.on_callback_query(filters.regex(r"^noop$"))
async def cb_noop(client: Client, cq: types.CallbackQuery):
    await cq.answer()
