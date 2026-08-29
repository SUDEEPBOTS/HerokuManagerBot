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

AESTHETIC_MAP = {

    'a': 'ᴀ', 'b': 'ʙ', 'c': 'ᴄ', 'd': 'ᴅ', 'e': 'є', 'f': 'ғ', 'g': 'ɢ', 'h': 'ʜ', 'i': 'ɪ',
    'j': 'ᴊ', 'k': 'ᴋ', 'l': 'ʟ', 'm': 'ᴍ', 'n': 'ɴ', 'o': 'ᴏ', 'p': 'ᴘ', 'q': 'ǫ', 'r': 'ꝛ',
    's': 's', 't': 'ᴛ', 'u': 'ᴜ', 'v': 'ᴠ', 'w': 'ᴡ', 'x': 'x', 'y': 'ʏ', 'z': 'ᴢ',

    'A': '𝐀', 'B': '𝐁', 'C': '𝐂', 'D': '𝐃', 'E': '𝐄', 'F': '𝐅', 'G': '𝐆', 'H': '𝐇', 'I': '𝐈',
    'J': '𝐉', 'K': '𝐊', 'L': '𝐋', 'M': '𝐌', 'N': '𝐍', 'O': '𝐎', 'P': '𝐏', 'Q': '𝐐', 'R': '𝐑',
    'S': '𝐒', 'T': '𝐓', 'U': '𝐔', 'V': '𝐕', 'W': '𝐖', 'X': '𝐗', 'Y': '𝐘', 'Z': '𝐙'
}

def font(text: str) -> str:
    """
    Converts text, labels, and button titles into aesthetic small-caps typography.
    Leaves raw URLs, code tags, and HTML tags completely intact.
    """
    if not text:
        return ""
    text_str = str(text)

    if text_str.startswith("http://") or text_str.startswith("https://") or text_str.startswith("<code>"):
        return text_str

    out = []
    for ch in text_str:
        if ch in AESTHETIC_MAP:
            out.append(AESTHETIC_MAP[ch])
        else:
            out.append(ch)
    return "".join(out)

def bq(text: str, expandable: bool = False) -> str:
    """Wraps text in a separate Telegram HTML blockquote"""
    if not text or not str(text).strip():
        return ""
    clean = str(text).strip()
    tag = "<blockquote expandable>" if expandable else "<blockquote>"
    return f"{tag}{clean}</blockquote>"

def format_multi_bq(*blocks: str) -> str:
    """
    Combines multiple separate blockquotes with double newlines
    to produce the modern multi-blockquote card design.
    """
    filtered = [b.strip() for b in blocks if b and str(b).strip()]
    return "\n\n".join(filtered)
