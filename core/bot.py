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

import os
import time
import logging
from pyrogram import Client, enums
from utils.fonts import font, bq, format_multi_bq
import config

logger = logging.getLogger("HerokuBot.Core")

class HerokuBot(Client):
    def __init__(self):
        work_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        super().__init__(
            name="HerokuManagerBot",
            api_id=config.API_ID,
            api_hash=config.API_HASH,
            bot_token=config.BOT_TOKEN,
            plugins=dict(root="plugins"),
            parse_mode=enums.ParseMode.HTML,
            workdir=work_dir,
            sleep_threshold=60,
            max_concurrent_transmissions=4
        )
        self.me = None
        self.start_time = time.time()

    async def start(self):
        await super().start()
        if not self.me:
            self.me = await self.get_me()

        logger.info(f"Client started successfully: @{self.me.username} [ID: {self.me.id}]")

        log_target = config.LOG_CHANNEL or config.OWNER_ID
        if log_target:
            try:
                startup_card = format_multi_bq(
                    bq(f"<b>⚡ {font('Heroku Manager Bot Online')}</b>"),
                    bq(
                        f"🤖 <b>Bot:</b> @{self.me.username} (<code>{self.me.id}</code>)\n"
                        f"👑 <b>Owner:</b> <code>{config.OWNER_ID}</code>\n"
                        f"⚡ <b>Status:</b> 🟢 <code>OPERATIONAL</code>"
                    )
                )
                await self.send_message(chat_id=log_target, text=startup_card)
            except Exception:
                pass

    async def stop(self, *args):
        await super().stop()
        logger.info("HerokuBot engine stopped.")

app = HerokuBot()
