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

from pyrogram import types, enums
from utils.fonts import font

STYLE_MAP = {
    'primary': enums.ButtonStyle.PRIMARY,
    'blue': enums.ButtonStyle.PRIMARY,
    'success': enums.ButtonStyle.SUCCESS,
    'green': enums.ButtonStyle.SUCCESS,
    'danger': enums.ButtonStyle.DANGER,
    'red': enums.ButtonStyle.DANGER,
    'default': enums.ButtonStyle.DEFAULT
}

def cbtn(
    text: str,
    callback_data: str = None,
    url: str = None,
    style: str = "default",
    icon: str = None,
    copy_text: str = None,
    raw_text: bool = False
) -> types.InlineKeyboardButton:
    """
    Creates a styled InlineKeyboardButton with Kurigram Color Button,
    Custom Aesthetic Font, Copy, and Custom Emoji support.
    """
    btn_style = STYLE_MAP.get(style.lower(), enums.ButtonStyle.DEFAULT) if style else enums.ButtonStyle.DEFAULT
    label = text if raw_text else font(text)

    kwargs = {
        "text": label,
        "style": btn_style
    }

    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if url is not None:
        kwargs["url"] = url
    if icon is not None:
        kwargs["icon_custom_emoji_id"] = str(icon)
    if copy_text is not None:
        kwargs["copy_text"] = str(copy_text)

    return types.InlineKeyboardButton(**kwargs)

def ikb(rows: list) -> types.InlineKeyboardMarkup:
    """Wraps a matrix of InlineKeyboardButtons into InlineKeyboardMarkup"""
    return types.InlineKeyboardMarkup(rows)
