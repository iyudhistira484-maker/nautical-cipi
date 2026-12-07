"""Full Unicode small-caps converter matching CipiSMP v3.8 TAB/scoreboard typography.

Protects legacy/MiniMessage color/formatting codes (&#RRGGBB, &x..., &[0-9a-fk-or],
<tag ...>) and PlaceholderAPI tokens (%like_this%) so colors and live values never break.
"""
from __future__ import annotations

import re

# Lowercase s -> 'ѕ' (U+0455) and uppercase S -> 'ꜱ' (U+A731), identical to v3.8 scoreboards.
_LOWER_MAP = {
    "a": "ᴀ", "b": "ʙ", "c": "ᴄ", "d": "ᴅ", "e": "ᴇ", "f": "ꜰ", "g": "ɢ",
    "h": "ʜ", "i": "ɪ", "j": "ᴊ", "k": "ᴋ", "l": "ʟ", "m": "ᴍ", "n": "ɴ",
    "o": "ᴏ", "p": "ᴘ", "q": "ǫ", "r": "ʀ", "s": "ѕ", "t": "ᴛ", "u": "ᴜ",
    "v": "ᴠ", "w": "ᴡ", "x": "x", "y": "ʏ", "z": "ᴢ",
}
SMALL_CAPS_MAP: dict[str, str] = {**_LOWER_MAP, **{k.upper(): v for k, v in _LOWER_MAP.items()}, "S": "ꜱ"}

# Tokens that must be copied verbatim without letter conversion.
_PROTECTED_RE = re.compile(
    r"(?:"
    r"%[^%\s]+%"                       # PlaceholderAPI: %vault_eco_balance_formatted%
    r"|&#[0-9A-Fa-f]{6}"               # Legacy hex: &#F472B6
    r"|&x(?:&[0-9A-Fa-f]){6}"          # Legacy &x&F&4... hex
    r"|&[0-9A-Fa-fKkLlMmNnOoRrXx]"     # Legacy color/format: &7 &l &o &r
    r"|<#[0-9A-Fa-f]{6}>"              # MiniMessage hex
    r"|</?[A-Za-z0-9_:#\-!.]+>"        # MiniMessage tags
    r"|\{[A-Za-z0-9_]+\}"              # Simple {ONLINE} / {MAXPLAYERS} tokens
    r")"
)

SMALL_CAPS_CHARS = frozenset(SMALL_CAPS_MAP.values())


def to_small_caps(text: str) -> str:
    """Convert every plain ASCII letter in `text` to small caps; keep codes & PAPI intact."""
    if not text:
        return text
    out: list[str] = []
    pos = 0
    for m in _PROTECTED_RE.finditer(text):
        out.append("".join(SMALL_CAPS_MAP.get(ch, ch) for ch in text[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append("".join(SMALL_CAPS_MAP.get(ch, ch) for ch in text[pos:]))
    return "".join(out)


def has_plain_ascii_letters(text: str) -> bool:
    """True if any unconverted ASCII letter remains outside color codes & placeholders.

    Lowercase 'x' is excluded because Unicode has no small-capital X (SMALL_CAPS_MAP['x']=='x').
    """
    return any(
        "A" <= ch <= "Z" or ("a" <= ch <= "z" and ch != "x")
        for ch in _PROTECTED_RE.sub("", text)
    )
