#!/usr/bin/env python3
"""Generate CipiSMP Nautical-style rank badges + ItemsAdder / Vanilla Java / Geyser Bedrock packs.

Usage:
    python3 generate.py                  # build dengan style default di ranks.json
    python3 generate.py --style compact  # paksa semua badge 9px (aman untuk chat/TAB 9px)
    python3 generate.py --style chunky   # paksa semua badge 11px (double-rim ala referensi, untuk GUI/menu)

Dependency: Pillow (pip install pillow)
"""
from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import io
import json
import re
import shutil
import sys
import uuid
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

from tools.badge import (
    BLACK,
    ICONS,
    ICON_THEMES,
    STYLE_ASCENT,
    STYLE_HEIGHTS,
    WHITE,
    BadgeSpec,
    hex_rgba,
    mix,
    render_badge,
    render_badge_logical,
)
from tools.font_5x5 import FONT_5X5, char_width_5x5
from tools.font_5x7 import FONT_5X7, char_width
from tools.logo_hd import export_logo_4k, render_logo_glyph
from tools.nautical_ui import NAUTICAL, build_ping_sprites, hex_rgb, multi_stop_rgb
from tools.voxel_logo import export_voxel_4k, render_voxel_stacked, render_voxel_wordmark

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"
DIST = ROOT / "dist"

VANILLA_FONT_REFS = [
    {"type": "reference", "id": "minecraft:include/space"},
    {"type": "reference", "id": "minecraft:include/default", "filter": {"uniform": False}},
    {"type": "reference", "id": "minecraft:include/unifont"},
]

CATEGORY_TITLES = {
    "staff": "RANK STAFF",
    "donasi": "RANK DONASI  (Season 1)",
    "free": "RANK GRATIS  (Freerank)",
    "member": "RANK DEFAULT",
    "extra": "RANK TAMBAHAN / KONTEN KREATOR",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--style",
        choices=sorted(STYLE_HEIGHTS),
        default=None,
        help="Override badge style (compact=9px chat/TAB, chunky=11px GUI/menu).",
    )
    return parser.parse_args()


def load_config(style_override: str | None) -> dict:
    cfg = json.loads((ROOT / "ranks.json").read_text(encoding="utf-8"))
    style = style_override or cfg.get("default_style", "chunky")
    if style not in STYLE_HEIGHTS:
        raise ValueError(f"Style tidak dikenal: {style}")
    cfg["style"] = style

    page = int(cfg["unicode_page"], 16)
    if not (0xE0 <= page <= 0xF8):
        raise ValueError("unicode_page harus di area PUA Bedrock yang kosong (E0..F8).")

    bm = cfg["bedrock_manifest"]
    uuid.UUID(bm["header_uuid"])
    uuid.UUID(bm["module_uuid"])

    ranks = cfg["ranks"]
    if len(ranks) > 256:
        raise ValueError("Maksimal 256 rank per halaman glyph.")

    seen_ids: set[str] = set()
    seen_groups: set[str] = set()
    for idx, rank in enumerate(ranks):
        if rank["id"] in seen_ids:
            raise ValueError(f"Duplikat id rank: {rank['id']}")
        if rank["group"] in seen_groups:
            raise ValueError(f"Duplikat grup LuckPerms: {rank['group']}")
        seen_ids.add(rank["id"])
        seen_groups.add(rank["group"])

        rank["style"] = rank.get("style") or style
        rank["codepoint"] = (page << 8) + idx
        rank["char"] = chr(rank["codepoint"])
        rank["unicode"] = f"U+{rank['codepoint']:04X}"
        rank["ia_name"] = f"rank_{rank['id']}"
        for icon_key in ("icon_left", "icon_right"):
            icon = rank.get(icon_key, "")
            if icon and icon not in ICONS:
                raise ValueError(f"Ikon {icon!r} tidak dikenal pada rank {rank['id']}")
        theme = rank.get("icon_theme", "")
        if theme and theme not in ICON_THEMES:
            raise ValueError(f"icon_theme {theme!r} tidak dikenal pada rank {rank['id']}")
        for color_key in ("color", "color_to", "rim", "rim_to"):
            if rank.get(color_key):
                hex_rgba(rank[color_key])

    extras = cfg.setdefault("extras", [])
    if len(ranks) + len(extras) > 256:
        raise ValueError("Total rank + extras melebihi 256 slot dalam satu halaman glyph.")
    for idx, extra in enumerate(extras):
        if extra["id"] in seen_ids:
            raise ValueError(f"Duplikat id extra: {extra['id']}")
        seen_ids.add(extra["id"])
        extra["codepoint"] = (page << 8) + len(ranks) + idx
        extra["char"] = chr(extra["codepoint"])
        extra["unicode"] = f"U+{extra['codepoint']:04X}"
        extra["ia_name"] = extra["id"]
        if extra.get("icon") and extra["icon"] not in ICONS:
            raise ValueError(f"Ikon {extra['icon']!r} tidak dikenal pada extra {extra['id']}")
        if extra.get("icon_theme") and extra["icon_theme"] not in ICON_THEMES:
            raise ValueError(f"icon_theme {extra['icon_theme']!r} tidak dikenal pada extra {extra['id']}")

    return cfg


def sorted_tab_ranks(cfg: dict) -> list[dict]:
    """Primary-group & TAB team order: highest prefix weight first (matches live LP hierarchy)."""
    return sorted(
        (r for r in cfg["ranks"] if r.get("tab_sort")),
        key=lambda r: -int(r["weight"]),
    )


def render_extras(cfg: dict, upscale: int) -> tuple[dict[str, Image.Image], dict[str, Image.Image]]:
    logicals: dict[str, Image.Image] = {}
    rendered: dict[str, Image.Image] = {}
    for extra in cfg.get("extras", []):
        w, h = int(extra["width"]), int(extra["height"])
        if extra["kind"] == "logo":
            src = Image.open(ROOT / extra["source"]).convert("RGBA")
            logo_up = int(extra.get("upscale", upscale))
            pad = int(extra.get("pad", 1))
            # v3.7 HD: resample DIRECTLY from the 1158x582 RGBA master in premultiplied space
            # to 1x logical (Bedrock/preview) and 8x HD (768x384 Java texture, siap layar 4K).
            # v3.6 downscaled to 96x48 then re-upscaled with LANCZOS -> detail destroyed ("burem").
            lg = render_logo_glyph(src, w, h, upscale=1, pad_logical=pad)
            up = render_logo_glyph(src, w, h, upscale=logo_up, pad_logical=pad)
        elif extra["kind"] in ("voxel_stacked", "voxel_wordmark"):
            logo_up = int(extra.get("upscale", upscale))
            if extra["kind"] == "voxel_stacked":
                lg = render_voxel_stacked(scale=1, ratio=(2, 1))
            else:
                lg = render_voxel_wordmark(scale=1, canvas_w=w)
            if lg.size != (w, h):
                raise ValueError(
                    f"Extra {extra['id']}: ranks.json {w}x{h} != hasil voxel {lg.width}x{lg.height}"
                )
            up = lg.resize((w * logo_up, h * logo_up), Image.NEAREST)
        elif extra["kind"] == "icon":
            rows = ICONS[extra["icon"]]
            iw, ih = len(rows[0]), len(rows)
            if iw + 2 > w or ih + 2 > h:
                raise ValueError(f"Extra {extra['id']}: kanvas {w}x{h} terlalu kecil untuk ikon {iw}x{ih}")
            lg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            px = lg.load()
            ox, oy = (w - iw) // 2, (h - ih) // 2
            theme = {k: hex_rgba(v) for k, v in ICON_THEMES[extra.get("icon_theme") or "ice"].items()}
            shadow = mix(theme["D"], BLACK, 0.78)
            for ry, row in enumerate(rows):
                for rx, ch in enumerate(row):
                    if ch in theme:
                        if ox + rx + 1 < w and oy + ry + 1 < h:
                            px[ox + rx + 1, oy + ry + 1] = shadow
            for ry, row in enumerate(rows):
                for rx, ch in enumerate(row):
                    if ch in theme:
                        px[ox + rx, oy + ry] = theme[ch]
            up = lg.resize((w * upscale, h * upscale), Image.NEAREST)
        else:
            raise ValueError(f"Jenis extra tidak dikenal: {extra['kind']!r}")
        logicals[extra["id"]] = lg
        rendered[extra["id"]] = up
    return logicals, rendered


def spec_for(rank: dict) -> BadgeSpec:
    return BadgeSpec(
        text=rank["label"],
        color=rank["color"],
        color_to=rank.get("color_to", ""),
        rim=rank.get("rim", ""),
        rim_to=rank.get("rim_to", ""),
        icon_left=rank.get("icon_left", ""),
        icon_right=rank.get("icon_right", ""),
        icon_theme=rank.get("icon_theme", ""),
        style=rank["style"],
        bold=bool(rank.get("bold", False)),
    )


def draw_mc_text(
    img: Image.Image,
    x: int,
    y: int,
    text: str,
    color=(255, 255, 255, 255),
    shadow: bool = True,
) -> int:
    """Draw 5x7 Minecraft bitmap text on a 1x RGBA image; returns advance width."""
    px = img.load()
    w, h = img.size
    sh_col = (color[0] // 4, color[1] // 4, color[2] // 4, color[3])
    passes = [(sh_col, 1, 1), (color, 0, 0)] if shadow else [(color, 0, 0)]
    for col, dx, dy in passes:
        cx = x + dx
        for ch in text.upper():
            rows = FONT_5X7.get(ch)
            if rows:
                for ry, row in enumerate(rows):
                    for rx, bit in enumerate(row):
                        if bit == "1" and 0 <= cx + rx < w and 0 <= y + ry + dy < h:
                            px[cx + rx, y + ry + dy] = col
            cx += char_width(ch)
    return sum(char_width(c) for c in text)


def build_pack_icon(cfg: dict) -> Image.Image:
    size = 256
    icon = Image.new("RGBA", (size, size), (16, 18, 28, 255))
    draw = ImageDraw.Draw(icon)
    # CipiSMP pink -> sky blue diagonal gradient backdrop
    c1 = hex_rgba("#FF5CB3")
    c2 = hex_rgba("#2EC4FF")
    for y in range(size):
        for x in range(0, size, 4):
            t = (x + y) / (2 * size)
            col = mix((18, 20, 32, 255), mix(c1, c2, t), 0.35)
            draw.rectangle((x, y, x + 3, y), fill=col)

    # Rounded dark card + accent border
    draw.rounded_rectangle((8, 8, size - 9, size - 9), radius=24, fill=(15, 17, 26, 242), outline=(125, 211, 252, 255), width=3)
    title = _mc_label("CIPI RANKS", (255, 255, 255, 255), scale=2, shadow=True)
    icon.alpha_composite(title, ((size - title.width) // 2, 22))

    by_id = {r["id"]: r for r in cfg["ranks"]}
    for rank_id, cy in [("star_cipi", 68), ("cute_cipi", 110), ("member", 152)]:
        badge = render_badge(spec_for(by_id[rank_id]), upscale=2)
        icon.alpha_composite(badge, ((size - badge.width) // 2, cy))

    sub = _mc_label("JAVA + GEYSER", (255, 182, 225, 255), scale=2)
    icon.alpha_composite(sub, ((size - sub.width) // 2, 210))
    return icon


def make_pack_mcmeta() -> dict:
    # MC 26.3 resource pack format = 97.1. Since 25w31a (1.21.9+), clients read min_format/max_format.
    # A bare integer max_format (97) covers every minor of 97 (97.0, 97.1, ...). Because min_format
    # reaches back to 46 (<65, for ViaBackwards 1.21.4+), pack_format & supported_formats are REQUIRED
    # and their major range (46..97) must match min_format/max_format exactly.
    return {
        "pack": {
            "pack_format": 97,
            "min_format": 46,
            "max_format": 97,
            "supported_formats": {"min_inclusive": 46, "max_inclusive": 97},
            "description": "CipiSMP Nautical Ranks - Java 1.21.4 s/d 26.3+ & Geyser",
        }
    }


def write_ping_sprites(resourcepack_root: Path) -> None:
    """Ship Nautical ping bars (gui/sprites/icon/ping_*.png, MC 1.20.2+ / 26.x).

    ping_1 (>=1000ms, used by TAB layout empty/fixed slots) is fully transparent,
    so dummy slots have ZERO green bars; real player bars use pink/lilac/sky/gold.
    """
    icon_dir = resourcepack_root / "assets" / "minecraft" / "textures" / "gui" / "sprites" / "icon"
    icon_dir.mkdir(parents=True, exist_ok=True)
    for name, img in build_ping_sprites().items():
        img.save(icon_dir / name, optimize=True)


def write_itemsadder(cfg: dict, rendered: dict[str, Image.Image], extras_rendered: dict[str, Image.Image]) -> Path:
    ns = cfg["namespace"]
    base = BUILD / "itemsadder" / "contents" / ns
    tex_dir = base / "resourcepack" / "assets" / ns / "textures" / "font" / "rank"
    cfg_dir = base / "configs"
    tex_dir.mkdir(parents=True, exist_ok=True)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    write_ping_sprites(base / "resourcepack")

    lines = [
        "# Generated by generate.py - CipiSMP Nautical Ranks",
        "# Taruh folder 'cipi_ranks' ke plugins/ItemsAdder/contents/ lalu jalankan /iazip",
        "# 'symbol' dikunci supaya karakter yang sama dipakai oleh pack Geyser/Bedrock.",
        "info:",
        f"  namespace: {ns}",
        "font_images:",
    ]
    for rank in cfg["ranks"]:
        rendered[rank["id"]].save(tex_dir / f"{rank['id']}.png", optimize=True)
        ascent = STYLE_ASCENT[rank["style"]]
        height = STYLE_HEIGHTS[rank["style"]]
        lines += [
            f"  {rank['ia_name']}:",
            "    show_in_gui: true",
            "    suggest_in_command: false",
            f"    path: font/rank/{rank['id']}.png",
            f'    symbol: "\\u{rank["codepoint"]:04X}"',
            f"    scale_ratio: {height}",
            f"    y_position: {ascent}",
            "    shadow:",
            "      enabled: false",
            "",
        ]

    for extra in cfg.get("extras", []):
        extras_rendered[extra["id"]].save(tex_dir / f"{extra['id']}.png", optimize=True)
        lines += [
            f"  {extra['ia_name']}:",
            "    show_in_gui: true",
            "    suggest_in_command: false",
            f"    path: font/rank/{extra['id']}.png",
            f'    symbol: "\\u{extra["codepoint"]:04X}"',
            f"    scale_ratio: {int(extra['height'])}",
            f"    y_position: {int(extra['ascent'])}",
            "    shadow:",
            "      enabled: false",
            "",
        ]

    yml_path = cfg_dir / f"{ns}.yml"
    yml_path.write_text("\n".join(lines), encoding="utf-8")
    return BUILD / "itemsadder"


def write_vanilla_java(
    cfg: dict,
    rendered: dict[str, Image.Image],
    extras_rendered: dict[str, Image.Image],
    pack_icon: Image.Image,
) -> Path:
    ns = cfg["namespace"]
    base = BUILD / "vanilla"
    tex_dir = base / "assets" / ns / "textures" / "font" / "rank"
    font_dir = base / "assets" / "minecraft" / "font"
    tex_dir.mkdir(parents=True, exist_ok=True)
    font_dir.mkdir(parents=True, exist_ok=True)
    write_ping_sprites(base)

    providers = list(VANILLA_FONT_REFS)
    for rank in cfg["ranks"]:
        rendered[rank["id"]].save(tex_dir / f"{rank['id']}.png", optimize=True)
        providers.append(
            {
                "type": "bitmap",
                "file": f"{ns}:font/rank/{rank['id']}.png",
                "ascent": STYLE_ASCENT[rank["style"]],
                "height": STYLE_HEIGHTS[rank["style"]],
                "chars": [rank["char"]],
            }
        )
    for extra in cfg.get("extras", []):
        extras_rendered[extra["id"]].save(tex_dir / f"{extra['id']}.png", optimize=True)
        providers.append(
            {
                "type": "bitmap",
                "file": f"{ns}:font/rank/{extra['id']}.png",
                "ascent": int(extra["ascent"]),
                "height": int(extra["height"]),
                "chars": [extra["char"]],
            }
        )

    (font_dir / "default.json").write_text(
        json.dumps({"providers": providers}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (base / "pack.mcmeta").write_text(
        json.dumps(make_pack_mcmeta(), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    pack_icon.save(base / "pack.png", optimize=True)
    return base


def write_bedrock(
    cfg: dict,
    logicals: dict[str, Image.Image],
    extras_logical: dict[str, Image.Image],
    pack_icon: Image.Image,
) -> tuple[Path, list[str]]:
    base = BUILD / "bedrock"
    font_dir = base / "font"
    font_dir.mkdir(parents=True, exist_ok=True)

    page = cfg["unicode_page"].upper()
    sheet = Image.new("RGBA", (2048, 2048), (0, 0, 0, 0))
    cell = 128
    notes: list[str] = []

    # Bedrock renders 1 texture px = 1 logical GUI px in HD sheets (same as Nautical glyph_E5.png),
    # so badges are placed at exact 1x logical resolution centered in each 128x128 cell.
    for idx, rank in enumerate(cfg["ranks"]):
        row, col = divmod(idx, 16)
        logical = logicals[rank["id"]]
        if logical.width > cell - 4 or logical.height > cell - 4:
            notes.append(
                f"PERINGATAN: {rank['label']} terlalu besar ({logical.width}x{logical.height}px logis) "
                f"untuk sel Bedrock {cell}x{cell}. Persingkat teks agar lebar <= {cell - 4}px."
            )
            continue
        ox = col * cell + (cell - logical.width) // 2
        oy = row * cell + (cell - logical.height) // 2
        sheet.alpha_composite(logical, (ox, oy))

    offset = len(cfg["ranks"])
    for idx, extra in enumerate(cfg.get("extras", [])):
        row, col = divmod(offset + idx, 16)
        logical = extras_logical[extra["id"]]
        if logical.width > cell - 4 or logical.height > cell - 4:
            notes.append(
                f"PERINGATAN: extra {extra['id']} ({logical.width}x{logical.height}px) "
                f"terlalu besar untuk sel Bedrock {cell}x{cell}."
            )
            continue
        ox = col * cell + (cell - logical.width) // 2
        oy = row * cell + (cell - logical.height) // 2
        sheet.alpha_composite(logical, (ox, oy))

    sheet.save(font_dir / f"glyph_{page}.png", optimize=True)
    pack_icon.save(base / "pack_icon.png", optimize=True)

    bm = cfg["bedrock_manifest"]
    manifest = {
        "format_version": 2,
        "header": {
            "name": bm["name"],
            "description": bm["description"],
            "uuid": bm["header_uuid"],
            "version": [1, 0, 0],
            "min_engine_version": [1, 20, 0],
        },
        "modules": [
            {
                "type": "resources",
                "description": bm["description"],
                "uuid": bm["module_uuid"],
                "version": [1, 0, 0],
            }
        ],
    }
    (base / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return base, notes


def write_plugin_configs(cfg: dict) -> None:
    out = DIST / "configs"
    out.mkdir(parents=True, exist_ok=True)

    ranks = cfg["ranks"]
    tab_ranks = sorted_tab_ranks(cfg)
    group_order = ",".join(r["group"] for r in tab_ranks)

    # 1) LuckPerms console commands
    lp_lines = [
        "# CipiSMP Nautical Ranks - LuckPerms (jalankan dari KONSOL server tanpa '/')",
        "# Prefix berisi karakter Unicode asli + &r agar badge tidak ketint warna chat lain.",
        "# Jika grup belum dibuat, hapus tanda '#' pada baris 'lp creategroup' yang diperlukan.",
        "# Berlaku untuk Java DAN Bedrock/Geyser tanpa placeholder tambahan.",
        "# PENTING (server live CipiSMP): gunakan CipiSMP-Server-Pack.zip ->",
        "# LuckPerms/live-update-commands.txt, yang sekaligus membersihkan prefix",
        "# teks lama pada bobot 1, 101, 99, 97, 93, 92, dan 67.",
        "",
    ]
    for r in ranks:
        prefix = f"&r{r['char']} &r"
        lp_lines.append(f"# [{r['category'].upper()}] {r['label']} -> grup '{r['group']}' ({r['unicode']})")
        if r["group"] != "default":
            lp_lines.append(f"# lp creategroup {r['group']}")
        lp_lines.append(f'lp group {r["group"]} meta setprefix {r["weight"]} "{prefix}"')
        lp_lines.append("")
    lp_lines.append("lp sync")
    (out / "luckperms-commands.txt").write_text("\n".join(lp_lines) + "\n", encoding="utf-8")

    # 2) TAB config.yml snippet (fix sorting + primary group list)
    tab_cfg = "\n".join(
        [
            "# ============================================================",
            "# Edit di plugins/TAB/config.yml",
            "# Menggantikan daftar lama (owner,admin,mod,helper,builder,vip,default)",
            "# ============================================================",
            "scoreboard-teams:",
            "  sorting-types:",
            f"    - \"GROUPS:{group_order}\"",
            "    - \"PLACEHOLDER_A_TO_Z:%player%\"",
            "",
            "primary-group-finding-list:",
        ]
        + [f"  - {r['group']}" for r in tab_ranks]
        + ["", "# Setelah disimpan: /tab reload", ""]
    )
    (out / "TAB-config-snippet.yml").write_text(tab_cfg, encoding="utf-8")

    # 3) TAB groups.yml (full drop-in)
    tg_lines = [
        "# ============================================================",
        "# Drop-in: plugins/TAB/groups.yml (TAB v4/v5/v6)",
        "# Backup groups.yml lama dulu sebelum menimpa.",
        "# tabprefix/tagprefix memakai karakter Unicode langsung -> cocok Java + Geyser.",
        "# Jika ingin teks berwarna di atas kepala (nametag) alih-alih gambar,",
        "# ganti baris tagprefix dengan baris komentar MiniMessage di bawahnya.",
        "# ============================================================",
        "",
    ]
    for r in ranks:
        prefix = f"&r{r['char']} &r"
        c_from = r["color"].upper().lstrip("#")
        c_to = r.get("color_to", r["color"]).upper().lstrip("#")
        if c_from != c_to:
            mm_name = f"<gradient:#{c_from}:#{c_to}><b>{r['label']}</b></gradient>"
        else:
            mm_name = f"<#{c_from}><b>{r['label']}</b>"
        tg_lines += [
            f'"{r["group"]}":',
            f'  tabprefix: "{prefix}"',
            f'  tagprefix: "{prefix}"',
            f'  # tagprefix: "{mm_name} <r>"',
            "",
        ]
    tg_lines += [
        "_DEFAULT_:",
        '  tabprefix: "%luckperms-prefix%"',
        '  tagprefix: "%luckperms-prefix%"',
        '  customtabname: "%player%"',
        '  tabsuffix: "%luckperms-suffix%"',
        '  tagsuffix: "%luckperms-suffix%"',
        "",
    ]
    (out / "TAB-groups.yml").write_text("\n".join(tg_lines), encoding="utf-8")

    # 4) Ready-to-use TAB config.yml patched surgically from the live TAB config (main archive)
    live_base = ROOT / "templates" / "live" / "TAB-config.base.yml"
    if live_base.is_file():
        (out / "TAB-config-ready.yml").write_text(patch_live_tab_config(cfg, with_logo=False), encoding="utf-8")

    # 5) EssentialsX chat snippet
    ess = "\n".join(
        [
            "# plugins/Essentials/config.yml -> bagian chat:",
            "# EssentialsX + Vault + LuckPerms otomatis memasukkan prefix ke {DISPLAYNAME}",
            "# selama 'add-prefix-suffix: true' (default) dan plugin Vault terpasang.",
            "chat:",
            "  radius: 0",
            "  add-prefix-suffix: true",
            "  format: '&r{DISPLAYNAME} &7&o» &r{MESSAGE}'",
            "",
            "# Kalau {DISPLAYNAME} tidak menampilkan badge, pakai placeholder eksplisit (butuh EssentialsXChat + Vault):",
            "#   format: '&r%luckperms_prefix% &r{USERNAME} &7&o» &r{MESSAGE}'",
            "",
        ]
    )
    (out / "EssentialsX-chat-snippet.yml").write_text(ess, encoding="utf-8")

    # 6) EssentialsX welcome MOTD with CIPI SMP logo (private to the joining player, Java + Bedrock)
    (out / "EssentialsX-motd-logo.txt").write_text(build_welcome_motd(cfg), encoding="utf-8")


def build_welcome_motd(cfg: dict) -> str:
    """EssentialsX motd.txt content: 3D voxel CIPI/SMP emblem (80x52) + 5 '&r' spacers + rank badge + info.

    Spacers use '&r' (NOT truly empty lines) because EssentialsX strips empty motd lines.
    v3.8 stacked voxel logo is 52px tall (ascent 8 -> bottom 51px < 54px at line 6): 3px clearance.
    Slash commands stay plain ASCII so players can type them directly.
    """
    logo = _extra_char(cfg, "cipi_logo")
    paw = _extra_char(cfg, "cipi_paw")
    pad = " " * 8  # ~32px left nudge so the large 80px voxel emblem sits balanced on Java & mobile chat
    lines = [
        f"&r{pad}{logo}&r",
        "&r",
        "&r",
        "&r",
        "&r",
        "&r",
        f"{pad}&b&lSelamat datang di &f&lCIPI SMP&r&b&l!&r",
        f"{pad}&7Halo, &r{{DISPLAYNAME}}&r",
        f"{pad}&7Online: &f{{ONLINE}}&7/&f{{MAXPLAYERS}} &8• &bᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ&r",
        f"{pad}&dѕᴛᴏʀᴇ.ᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ &8• &9/discord&r",
        f"{pad}&r{paw}&r &8Ketik &f/menu &8untuk mulai!&r",
    ]
    header = (
        "# ========================================================================\n"
        "# EssentialsX Welcome MOTD berlogo CIPI SMP v3.8 (Java + Bedrock/Geyser)\n"
        "# CARA PASANG:\n"
        "#   1. Backup plugins/Essentials/motd.txt lama.\n"
        "#   2. Salin SELURUH baris TANPA tanda '#' di bawah ini ke plugins/Essentials/motd.txt.\n"
        "#      (Hapus semua baris ber-# ini, sisakan 11 baris murni: 1 logo + 5 '&r' + 5 teks.)\n"
        "#   3. Jalankan /ess reload.\n"
        "# CATATAN:\n"
        "# - 5 baris '&r' WAJIB ADA sebagai ruang kosong untuk logo voxel 52px agar teks tidak menimpa logo.\n"
        "# - Jangan taruh blok logo ini di 'custom-join-message' Essentials/config.yml karena itu\n"
        "#   di-broadcast ke SEMUA pemain setiap ada yang join (spam chat). motd.txt hanya dilihat\n"
        "#   oleh pemain yang baru masuk.\n"
        "# - {DISPLAYNAME} otomatis membawa badge LuckPerms via Vault (add-prefix-suffix: true).\n"
        "#   Jika badge belum muncul di {DISPLAYNAME}, ganti '&r{DISPLAYNAME}' menjadi\n"
        "#   '%luckperms_prefix% &f{USERNAME}' (butuh PlaceholderAPI + /papi ecloud download LuckPerms).\n"
        "# ========================================================================\n"
    )
    return header + "\n".join(lines) + "\n"


def _extra_char(cfg: dict, extra_id: str) -> str:
    return next(e["char"] for e in cfg.get("extras", []) if e["id"] == extra_id)


NAUTICAL_IP_GRADIENT = "<gradient:#F472B6:#C084FC:#7DD3FC><b>ᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ</b></gradient>"

# Skin hashes below are REUSED from the live TAB config so they are already present in
# plugins/TAB/skincache.yml -> zero new MineSkin downloads / rate-limit errors.
SKIN_PLAYERS = "texture:879e54cbe87867d14b2fbdf3f1870894352048dfecd962846dea893b2154c85"
SKIN_PROFILE = "texture:8a6d2f471b54047148b355255c7f556e2187fd4e8338b111dbf3adcd2850c498"
SKIN_SERVER = "texture:b0f10e85418e334f82673eb4940b208ecaee0c95c287685e9eaf24751a315bfa"
SKIN_STORE = "texture:6d7f5e2e5235b679f8db9c42e859c88aa7827b1fb5182c07703c456e9125cf5f"
SKIN_DISCORD = "texture:3fdfd1d694c2b4368fec021b954f2e899c6c5d308e402a6a197bf4057d6da50"


def build_logo_scoreboard_lines(cfg: dict, bedrock: bool = False) -> list[str]:
    """v3.8 CLEAN 8-line scoreboard: 1-row 3D voxel CIPI SMP wordmark + pixel icons, full small-caps.

    - ZERO lined elements (no ───, ┃, │, ▰▱, underline) & ZERO blank spacer rows.
    - JAVA: cipi_wordmark is 118x9 (48px ink + 35px transparent on EACH side). 118px exceeds every
      other row (clock ~97px, MEMBER CIPI ~116px), locking Java sidebar width to 118px so the
      wordmark is ALWAYS dead-center under the title for every rank/balance, with ZERO spaces.
    - BEDROCK: Bedrock's HD glyph_E7.png renderer centers wide glyphs on the text cursor while only
      advancing ~1 character (it ignores transparent PNG padding). Using 9 spaces left + 9 spaces
      right shifts the cursor so the glyph's visual center lands at the middle of the Bedrock sidebar
      (~50px, matching the clock row) without widening the Bedrock box. Selected automatically via
      TAB's built-in Floodgate placeholder: display-condition "%bedrock%=true".
    - Every row contains a distinct PUA glyph (U+E717..U+E71E) -> guaranteed unique on all clients.
    """
    ch = lambda eid: _extra_char(cfg, eid)  # noqa: E731
    wm_row = (
        f"'&r{' ' * 9}{ch('cipi_wordmark')}{' ' * 9}&r'"
        if bedrock
        else f"'&r{ch('cipi_wordmark')}&r'"
    )
    return [
        wm_row,
        f"'&r{ch('ui_clock')}&r &f%time% &8• &7%date%'",
        f"'&r{ch('ui_star')}&r &7ʀᴀɴᴋ &r%luckperms_prefix%'",
        f"'&r{ch('ui_coin')}&r &7ʙᴀʟᴀɴᴄᴇ &8» &#86EFAC$&f%vault_eco_balance_commas%'",
        f"'&r{ch('ui_shard')}&r &7ѕʜᴀʀᴅѕ &8» &#FDE047%donutshard_balance%'",
        f"'&r{ch('ui_players')}&r &7ᴏɴʟɪɴᴇ &8» &f%online%&7/&f%server_max_players%'",
        f"'&r{ch('ui_signal')}&r &7ᴘɪɴɢ &8» &#7DD3FC%ping%&7ᴍѕ'",
        f"'&r{ch('ui_globe')}&r {NAUTICAL_IP_GRADIENT}'",
    ]


def build_full_scoreboard_lines(cfg: dict) -> list[str]:
    """v3.8 CLEAN 9-line detailed stats scoreboard (tanpa logo): pixel icons + full small-caps, no lines."""
    ch = lambda eid: _extra_char(cfg, eid)  # noqa: E731
    return [
        f"'&r{ch('ui_clock')}&r &f%time% &8• &7%date%'",
        f"'&r{ch('ui_star')}&r &7ʀᴀɴᴋ &r%luckperms_prefix%'",
        f"'&r{ch('ui_coin')}&r &7ʙᴀʟᴀɴᴄᴇ &8» &#86EFAC$&f%vault_eco_balance_commas%'",
        f"'&r{ch('ui_shard')}&r &7ѕʜᴀʀᴅѕ &8» &#FDE047%donutshard_balance%'",
        f"'&r{ch('ui_sword')}&r &7ᴋɪʟʟѕ &8» &#FDA4AF%statistic_player_kills% &8• &7ᴅᴇᴀᴛʜѕ &f%statistic_deaths%'",
        f"'&r{ch('ui_shield')}&r &7ᴄʟᴀɪᴍ &8» &#7DD3FC%griefprevention_remainingclaims_formatted%'",
        f"'&r{ch('ui_players')}&r &7ᴏɴʟɪɴᴇ &8» &f%online%&7/&f%server_max_players%'",
        f"'&r{ch('ui_signal')}&r &7ᴘɪɴɢ &8» &#7DD3FC%ping%&7ᴍѕ'",
        f"'&r{ch('ui_globe')}&r {NAUTICAL_IP_GRADIENT}'",
    ]


def build_nautical_layout_fixed_slots(cfg: dict) -> list[str]:
    """3-column x 20-row Nautical TAB layout (slot-count: 60, direction: COLUMNS).

    Column 1 (1-20)  : header Pemain Online (1-2) + real players w/ rank badges in 3-20.
    Column 2 (21-40) : Profil Kamu (21-24, incl. viewer's own rank badge) + Dompet & Stat (26-31).
    Column 3 (41-60) : Info Server (41-44) + Store Cipi (46-48) + Komunitas (50-52).
    Unassigned slots automatically become clean blank spacers (transparent ping_1 @ 1000ms).
    NOTE: never use ASCII '|' inside slot text — TAB uses '|' as SLOT|TEXT|SKIN delimiter!
    Also keep slash commands in plain ASCII lowercase so players can type them verbatim.
    """
    entries = [
        # Column 1 — header above the 18 real-player slots (3-20)
        (1, "<gradient:#F472B6:#C084FC:#7DD3FC><b>✦ ᴘᴇᴍᴀɪɴ ᴏɴʟɪɴᴇ</b></gradient>", SKIN_PLAYERS),
        (2, "&7%online%&8/&7%server_max_players% &8• &#C084FCᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ", None),
        # Column 2 — viewer profile + wallet/stats
        (21, "<gradient:#F472B6:#C084FC><b>✦ ᴘʀᴏꜰɪʟ ᴋᴀᴍᴜ</b></gradient>", SKIN_PROFILE),
        (22, "&f%player%", None),
        (23, "&7ʀᴀɴᴋ &8» &r%luckperms_prefix%", None),
        (24, "&7ᴘɪɴɢ &8» &#7DD3FC%ping%&7ᴍѕ &8• &7ᴅᴜɴɪᴀ &f%world%", None),
        (26, "<gradient:#C084FC:#7DD3FC><b>✦ ᴅᴏᴍᴘᴇᴛ & ꜱᴛᴀᴛ</b></gradient>", None),
        (27, "&7ʙᴀʟᴀɴᴄᴇ &8» &#86EFAC$&f%vault_eco_balance_commas%", None),
        (28, "&7ѕʜᴀʀᴅѕ &8» &#FDE047✦ &f%donutshard_balance%", None),
        (29, "&7ᴋɪʟʟѕ &8» &#FDA4AF%statistic_player_kills% &8• &7ᴅᴇᴀᴛʜѕ &f%statistic_deaths%", None),
        (30, "&7ᴄʟᴀɪᴍ &8» &#7DD3FC%griefprevention_remainingclaims_formatted% &7ʙʟᴏᴋ", None),
        (31, "&7ᴘʟᴀʏᴛɪᴍᴇ &8» &#DDD6FE%statistic_time_played%", None),
        # Column 3 — server info + store + community
        (41, "<gradient:#7DD3FC:#C084FC:#F472B6><b>✦ ɪɴꜰᴏ ꜱᴇʀᴠᴇʀ</b></gradient>", SKIN_SERVER),
        (42, "&7ɪᴘ &8» <gradient:#7DD3FC:#F472B6><b>ᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ</b></gradient>", None),
        (43, "&7ᴊᴀᴍ &8» &f%time% &8• &7%date%", None),
        (44, "&7ᴛᴘѕ &8» %server_tps_1_colored%", None),
        (46, "<gradient:#FDE047:#F472B6><b>★ ꜱᴛᴏʀᴇ ᴄɪᴘɪ</b></gradient>", SKIN_STORE),
        (47, "&7ᴅɪѕᴋᴏɴ &f&l30%% &7ꜱᴇᴍᴜᴀ ʀᴀɴᴋ & ɪᴛᴇᴍ", None),
        (48, "<gradient:#FDE047:#F59E0B>ѕᴛᴏʀᴇ.ᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ</gradient>", None),
        (50, "<gradient:#C084FC:#7DD3FC><b>✦ ᴋᴏᴍᴜɴɪᴛᴀѕ</b></gradient>", SKIN_DISCORD),
        (51, "&7ᴇᴠᴇɴᴛ, ɢɪᴠᴇᴀᴡᴀʏ & ʙᴇʀɪᴛᴀ ᴛᴇʀʙᴀʀᴜ", None),
        (52, "<gradient:#C084FC:#7DD3FC>/discord</gradient> &8• <gradient:#FCD34D:#FEF08A>/freerank</gradient>", None),
    ]
    slots = [s for s, _, _ in entries]
    if len(slots) != len(set(slots)):
        raise ValueError("Duplikat nomor fixed-slot pada Nautical layout!")
    if any(s < 1 or s > 60 or 3 <= s <= 20 for s in slots):
        raise ValueError("Fixed-slot Nautical harus di 1..60 dan tidak menimpa slot pemain 3..20!")
    lines = []
    for slot, text, skin in entries:
        if "|" in text or "'" in text:
            raise ValueError(f"Teks fixed-slot {slot} mengandung '|' atau kutip tunggal: {text}")
        entry = f"{slot}|{text}" + (f"|{skin}" if skin else "")
        lines.append(f"      - '{entry}'")
    return lines


def patch_live_tab_config(
    cfg: dict,
    with_logo: bool,
    with_health: bool = False,
    with_layout: bool = True,
) -> str:
    """Surgically patch the live TAB config.yml (config-version 7 from main archive).

    v3.8 Clean Nautical UI kit (rebuilt scoreboard + 3D voxel CIPI SMP logo):
    - right scoreboard: 8 clean rows (118x9 symmetric wordmark on Java + cursor-centered Bedrock variant
      chained via display-condition '%bedrock%=true' / '%bedrock%=false'), full small-caps,
      ZERO horizontal/vertical lines, ZERO empty spacer rows -> half the height of v3.7, unobtrusive
      on both Java & Bedrock/Geyser
    - time-format 'HH:mm' & date-format 'dd/MM/yy' (pure digits, matches small-caps aesthetic)
    - TAB header: 80x52 stacked 3D voxel emblem (3 rows below bossbar + 5 rows hang clearance),
      NO Separator_Long rules in header or footer
    - layout ON by default (60-slot 3-col Nautical, players 3-20, cached live skins,
      empty-slot-ping-value 1000 + transparent ping_1.png -> no green dummy bars)
    - playerlist-objective kept off (incompatible with Layout fake entries -> anti-warning)
    """
    base = ROOT / "templates" / "live" / "TAB-config.base.yml"
    raw_lines = base.read_text(encoding="utf-8").replace("\r\n", "\n").splitlines()
    tab_ranks = sorted_tab_ranks(cfg)
    group_order = ",".join(r["group"] for r in tab_ranks)
    paw = _extra_char(cfg, "cipi_paw")
    logo = _extra_char(cfg, "cipi_logo")
    sb_lines = build_logo_scoreboard_lines(cfg) if with_logo else build_full_scoreboard_lines(cfg)
    sb_lines_bedrock = build_logo_scoreboard_lines(cfg, bedrock=True) if with_logo else sb_lines
    sb_title = "'%animation:SB_Kicker%'" if with_logo else f"'&r{paw}&r %animation:SB_Title%'"
    fixed_slot_lines = build_nautical_layout_fixed_slots(cfg)

    out: list[str] = [
        "# [CIPI RANKS v3.8] Clean Nautical UI Kit — Scoreboard ramping TANPA GARIS + Logo Voxel 3D.",
        "# [CIPI RANKS] Disesuaikan dari TAB/config.yml asli (main archive, config-version 7).",
        "# [CIPI RANKS] Palet: Pink #F472B6 -> Lilac #C084FC -> Sky #7DD3FC + Gold #FDE047; full small-caps.",
        "# [CIPI RANKS] WAJIB pasang juga TAB/animations.yml v3.8 & resource pack v3.8 (logo voxel + ikon UI + ping).",
        "# [CIPI RANKS] Urutan grup & primary-group-finding-list diselaraskan dgn 21 rank CipiSMP,",
        "# [CIPI RANKS] playerlist-objective off (tidak kompatibel dgn Layout), time 'HH:mm', date 'dd/MM/yy',",
        "# [CIPI RANKS] layout: " + (
            "AKTIF — Nautical 3 kolom x 20 baris (slot-count 60, pemain di kolom 1 slot 3-20, ping dummy transparan @1000)."
            if with_layout
            else "NONAKTIF — mode ringkas (hanya pemain asli, tanpa kolom info)."
        ),
        "# [CIPI RANKS] " + (
            "Scoreboard 8 baris bersih (wordmark voxel 1 baris + 7 ikon piksel, tanpa garis & tanpa baris kosong)."
            if with_logo
            else "Scoreboard statistik lengkap 9 baris bersih (tanpa logo, ikon piksel, tanpa garis)."
        ),
    ]
    if with_health:
        out.append("# [CIPI RANKS] Varian DARAH: belowname-objective aktif ('20 ❤' di bawah nametag, Java + Bedrock).")
    in_primary = False
    primary_done = False
    in_header_footer = False
    in_default_design = False
    in_plo = False
    in_belowname = False
    in_layout = False
    skipping_header = False
    skipping_sb = False
    skipping_layout_body = False

    for line in raw_lines:
        if skipping_header:
            if re.match(r"^      -\s", line):
                continue
            skipping_header = False

        if skipping_sb:
            if line.startswith("      ") or not line.strip():
                continue
            skipping_sb = False

        if skipping_layout_body:
            if line.startswith("    ") or not line.strip():
                continue
            skipping_layout_body = False

        m_groups = re.match(r"^(\s*)-\s*GROUPS:.*$", line)
        if m_groups:
            out.append(f"{m_groups.group(1)}- GROUPS:{group_order}")
            continue

        if re.match(r"^primary-group-finding-list:\s*$", line):
            in_primary = True
            out.append(line)
            continue
        if in_primary:
            if re.match(r"^\s*-\s+.*$", line):
                if not primary_done:
                    out.extend(f"- {r['group']}" for r in tab_ranks)
                    primary_done = True
                continue
            in_primary = False

        if re.match(r"^[A-Za-z0-9_-]+:\s*", line) and not line.startswith(" "):
            in_header_footer = bool(re.match(r"^header-footer:\s*$", line))
            in_default_design = False
            in_belowname = bool(re.match(r"^belowname-objective:\s*$", line))
            in_plo = bool(re.match(r"^playerlist-objective:\s*$", line))
            in_layout = bool(re.match(r"^layout:\s*$", line))

        if in_plo and re.match(r"^  enabled:\s*true\s*$", line):
            out.append("  enabled: false")
            continue

        if in_layout:
            if re.match(r"^  enabled:\s*.*$", line):
                out.append("  enabled: true" if with_layout else "  enabled: false")
                continue
            if re.match(r"^  remaining-players-text:\s*.*$", line):
                out.append("  remaining-players-text: '&8+ &f%s &7ʟᴀɪɴɴʏᴀ'")
                continue
            if re.match(r"^  empty-slot-ping-value:\s*.*$", line):
                out.append("  empty-slot-ping-value: 1000")
                continue
            if re.match(r"^  layouts:\s*$", line):
                out.append("  layouts:")
                out.append("    default:")
                out.append("      slot-count: 60")
                out.append("      fixed-slots:")
                out.extend(fixed_slot_lines)
                out.append("      groups:")
                out.append("        players:")
                out.append("          slots:")
                out.append("          - '3-20'")
                skipping_layout_body = True
                continue

        if re.match(r"^  time-format:\s*.*$", line):
            out.append("  time-format: 'HH:mm'")
            continue

        if re.match(r"^  date-format:\s*.*$", line):
            out.append("  date-format: 'dd/MM/yy'")
            continue

        if re.match(r"^    scoreboard-1\.20\.3\+:\s*$", line):
            if with_logo:
                # Bedrock ignores transparent PNG padding (centers wide glyphs on the cursor),
                # so it gets its own cursor-centered wordmark row via TAB's built-in %bedrock%.
                out.append("    scoreboard-bedrock:")
                out.append('      display-condition: "%bedrock%=true"')
                out.append(f"      title: {sb_title}")
                out.append("      lines:")
                out.extend(f"      - {entry}" for entry in sb_lines_bedrock)
                out.append("    scoreboard-1.20.3+:")
                out.append('      display-condition: "%bedrock%=false"')
            else:
                out.append(line)
            out.append(f"      title: {sb_title}")
            out.append("      lines:")
            out.extend(f"      - {entry}" for entry in sb_lines)
            skipping_sb = True
            continue

        if with_health and in_belowname:
            if re.match(r"^  enabled:\s*false\s*$", line):
                out.append("  enabled: true")
                continue
            if re.match(r"^  title:\s*.*$", line):
                out.append("  title: '&c❤'")
                continue

        if in_header_footer:
            if re.match(r"^    default:\s*$", line):
                in_default_design = True
            elif re.match(r"^    \S+:\s*$", line) and not line.startswith("      "):
                in_default_design = False
            if in_default_design and re.match(r"^      header:\s*$", line):
                out.append(line)
                if with_logo:
                    out.extend(
                        ["      - ''"] * 3  # 27px aman di bawah 2 bossbar bertumpuk
                        + [f"      - '&r{logo}&r'"]
                        + ["      - ''"] * 5  # emblem voxel 52px (ascent 8) -> bottom 51px < 54px (5 baris)
                    )
                else:
                    out.extend(["      - ''"] * 2)  # tetap beri ruang di bawah bossbar
                if not with_logo:
                    out.append("      - '                    %animation:Brand_Title%&r                    '")
                out.extend(
                    [
                        f"      - '&7ʏᴏᴜ ᴀʀᴇ ᴘʟᴀʏɪɴɢ ᴏɴ {NAUTICAL_IP_GRADIENT}'",
                        "      - '&r'",
                    ]
                )
                skipping_header = True
                continue
            if in_default_design and "Separator" in line:
                continue  # buang sisa garis Separator_Long di footer default

        out.append(line)

    return "\n".join(out) + "\n"


def build_live_luckperms(cfg: dict, lp_out: Path) -> None:
    """Patch the real LuckPerms export from main: swap ONLY prefix nodes, keep every user & permission."""
    lp_out.mkdir(parents=True, exist_ok=True)
    base_path = ROOT / "templates" / "live" / "LuckPerms-export.base.json.gz"
    original = json.loads(gzip.open(base_path, "rt", encoding="utf-8").read())
    patched = copy.deepcopy(original)
    groups = patched["groups"]
    by_group = {r["group"]: r for r in cfg["ranks"]}

    cmds: list[str] = [
        "# ========================================================================",
        "# CipiSMP Live LuckPerms Update — JALANKAN DARI KONSOL TANPA '/'",
        "# Aman untuk database live: HANYA mengganti prefix grup, TIDAK menghapus",
        "# permission, parent/weight grup, maupun data pemain.",
        "# Jauh lebih aman daripada '/lp import' (import menimpa seluruh data LP lama).",
        "# ========================================================================",
        "",
    ]

    for group_name, gdata in groups.items():
        nodes = gdata.get("nodes", [])
        old_prefixes = [n for n in nodes if n.get("type") == "prefix" or str(n.get("key", "")).startswith("prefix.")]
        if group_name not in by_group:
            # Unknown legacy group in live export: keep its permissions, just report it.
            cmds.append(f"# [LEWATI] Grup '{group_name}' tidak ada di ranks.json (tidak diubah).")
            continue
        r = by_group[group_name]
        new_prefix = f"&r{r['char']} &r"
        cmds.append(f"# {r['label']} -> grup '{group_name}' ({r['unicode']})")
        for n in old_prefixes:
            parts = str(n.get("key", "")).split(".", 2)
            if len(parts) >= 2 and parts[1].isdigit():
                old_w = int(parts[1])
                if old_w != int(r["weight"]):
                    cmds.append(f"lp group {group_name} meta unsetprefix {old_w}")
        cmds.append(f'lp group {group_name} meta setprefix {r["weight"]} "{new_prefix}"')
        cmds.append("")
        kept = [n for n in nodes if n not in old_prefixes]
        kept.append({"type": "prefix", "key": f"prefix.{r['weight']}.{new_prefix}", "value": True})
        gdata["nodes"] = kept

    for r in cfg["ranks"]:
        if r["group"] in groups:
            continue
        new_prefix = f"&r{r['char']} &r"
        groups[r["group"]] = {
            "nodes": [
                {"type": "inheritance", "key": "group.default", "value": True},
                {"type": "prefix", "key": f"prefix.{r['weight']}.{new_prefix}", "value": True},
            ]
        }
        cmds += [
            f"# [GRUP BARU] {r['label']} -> '{r['group']}' ({r['unicode']})",
            f"lp creategroup {r['group']}",
            f"lp group {r['group']} parent add default",
            f'lp group {r["group"]} meta setprefix {r["weight"]} "{new_prefix}"',
            "",
        ]

    cmds.append("lp sync")
    (lp_out / "live-update-commands.txt").write_text("\n".join(cmds) + "\n", encoding="utf-8")

    patched["metadata"] = dict(patched.get("metadata") or {})
    patched["metadata"]["patchedBy"] = "nautical-cipi generate.py (prefix-only swap)"
    payload = (json.dumps(patched, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    (lp_out / "cipismp-badges-export.json").write_bytes(payload)
    with open(lp_out / "cipismp-badges-export.json.gz", "wb") as raw_gz:
        with gzip.GzipFile(filename="cipismp-badges-export.json", mode="wb", fileobj=raw_gz, mtime=0) as gz:
            gz.write(payload)


def build_server_pack(cfg: dict, ia_root: Path, mcpack_path: Path) -> Path:
    """Assemble a plugins/-relative drop-in matching CipiSMP's real LuckPerms/TAB/ItemsAdder/Geyser folders."""
    sp = BUILD / "server-pack"
    if sp.exists():
        shutil.rmtree(sp)
    sp.mkdir(parents=True)

    ns = cfg["namespace"]
    shutil.copytree(ia_root / "contents" / ns, sp / "ItemsAdder" / "contents" / ns)
    geyser_packs = sp / "Geyser-Spigot" / "packs"
    geyser_packs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(mcpack_path, geyser_packs / mcpack_path.name)

    tab_out = sp / "TAB"
    tab_out.mkdir(parents=True, exist_ok=True)
    (tab_out / "config.yml").write_text(
        patch_live_tab_config(cfg, with_logo=True, with_layout=True), encoding="utf-8"
    )
    (tab_out / "config-no-logo.yml").write_text(
        patch_live_tab_config(cfg, with_logo=False, with_layout=False), encoding="utf-8"
    )
    (tab_out / "config-with-health.yml").write_text(
        patch_live_tab_config(cfg, with_logo=True, with_health=True, with_layout=True), encoding="utf-8"
    )
    (tab_out / "config-compact.yml").write_text(
        patch_live_tab_config(cfg, with_logo=True, with_layout=False), encoding="utf-8"
    )
    for stale in (
        "TAB-config-v3.6-SIAP-PAKAI.yml",
        "TAB-config-with-health-v3.6.yml",
        "TAB-config-v3.7-SIAP-PAKAI.yml",
        "TAB-config-compact-v3.7.yml",
        "TAB-config-with-health-v3.7.yml",
        "TAB-animations-v3.7-SIAP-PAKAI.yml",
        "TAB-config-with-layout-v3.5.1.yml",
        "TAB-config-SIAP-PAKAI-v3.5.1.yml",
    ):
        stale_path = DIST / stale
        if stale_path.exists():
            stale_path.unlink()
    shutil.copyfile(tab_out / "config.yml", DIST / "TAB-config-v3.8-SIAP-PAKAI.yml")
    shutil.copyfile(tab_out / "config-compact.yml", DIST / "TAB-config-compact-v3.8.yml")
    shutil.copyfile(tab_out / "config-with-health.yml", DIST / "TAB-config-with-health-v3.8.yml")
    ess_out = sp / "Essentials"
    ess_out.mkdir(parents=True, exist_ok=True)
    # Intentionally NOT named motd.txt so extracting the ZIP never overwrites the live motd.txt.
    shutil.copyfile(DIST / "configs" / "EssentialsX-motd-logo.txt", ess_out / "motd-cipi-logo.txt")
    shutil.copyfile(DIST / "configs" / "TAB-groups.yml", tab_out / "groups.yml")
    anim_src = ROOT / "templates" / "live" / "TAB-animations.base.yml"
    if anim_src.is_file():
        shutil.copyfile(anim_src, tab_out / "animations.yml")
        shutil.copyfile(anim_src, DIST / "TAB-animations-v3.8-SIAP-PAKAI.yml")

    paw = _extra_char(cfg, "cipi_paw")
    alt_sb = "\n".join(
        [
            "# OPSIONAL: Scoreboard statistik lengkap TANPA logo (9 baris bersih, tema Nautical v3.8).",
            "# Default config.yml sudah memakai scoreboard ber-wordmark voxel 1 baris (8 baris total).",
            "# Ganti blok 'scoreboard-1.20.3+:' di TAB/config.yml dengan blok ini jika ingin statistik lengkap.",
            "scoreboard-1.20.3+:",
            f"  title: '&r{paw}&r %animation:SB_Title%'",
            "  lines:",
            *[f"  - {entry}" for entry in build_full_scoreboard_lines(cfg)],
            "",
        ]
    )
    (tab_out / "scoreboard-full-no-logo.yml").write_text(alt_sb, encoding="utf-8")

    build_live_luckperms(cfg, sp / "LuckPerms")

    readme = """================================================================
 CipiSMP Server Pack — Drop-in ke folder plugins/ (v3.8 Clean Nautical UI Kit)
 Logo CIPI SMP Voxel 3D (senada referensi CLEAN SCOREBOARD, warna Nautical)
 + Scoreboard 8 baris TANPA GARIS + ikon piksel mini + full small-caps.
================================================================

ISI PAKET (relatif terhadap folder plugins/)
--------------------------------------------
ItemsAdder/contents/cipi_ranks/...          -> 21 badge rank + logo voxel 3D + 11 glyph UI + ping Nautical
Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack
TAB/config.yml                              -> DEFAULT: Layout Nautical 3 kolom + emblem voxel + scoreboard 8 baris
TAB/config-compact.yml                      -> OPSI: tanpa layout (hanya pemain asli) + scoreboard 8 baris
TAB/config-no-logo.yml                      -> OPSI: tanpa logo & tanpa layout (scoreboard statistik 9 baris)
TAB/config-with-health.yml                  -> OPSI: default + darah '20 ❤' di bawah nametag
TAB/groups.yml                              -> 21 grup LP -> badge di TAB & nametag atas kepala
TAB/animations.yml                          -> WAJIB TIMPA: SB_Kicker + UI tanpa garis/bar (bossbar live utuh)
TAB/scoreboard-full-no-logo.yml             -> OPSI: blok scoreboard statistik lengkap tanpa logo (9 baris)
Essentials/motd-cipi-logo.txt               -> OPSIONAL: welcome chat berlogo saat join (Java+HP)
LuckPerms/live-update-commands.txt          -> PERINTAH AMAN untuk server live (pakai ini!)
LuckPerms/cipismp-badges-export.json(.gz)   -> Hasil patch export 22 Nov (hanya untuk fresh install)

CARA PASANG (BACKUP plugins/TAB & plugins/LuckPerms DULU!)
---------------------------------------------------------
1. Upload & ekstrak ZIP ini di dalam folder plugins/.
   - Paket TIDAK berisi .mv.db, users.yml, playerdata.yml, skincache.yml, maupun
     Essentials/motd.txt asli -> data live tidak tertimpa.
   - WAJIB timpa TAB/config.yml DAN TAB/animations.yml bersamaan (config v3.8 memakai
     animasi 'SB_Kicker' & glyph U+E717..U+E720 dari resource pack v3.8).
   - PILIHAN TAB/config.yml:
     * Default (Layout Nautical 3 kolom + scoreboard 8 baris): biarkan config.yml apa adanya.
     * Ringkas tanpa kolom info: rename config-compact.yml -> config.yml.
     * Tambah '20 ❤' di bawah nama: rename config-with-health.yml -> config.yml.

2. ITEMSADDER (PENTING UNTUK MINECRAFT 26.3!)
   - ItemsAdder 4.0.18 stabil HANYA support s/d MC 26.2 (error di 26.3).
   - Pastikan JAR ItemsAdder di servermu adalah rilis resmi yang support 26.3
     (seri 4.1.0/5.0.0 + NativePackets & LoneLibs terbaru). Jika ItemsAdder
     sudah aktif normal di /plugins, JAR tidak perlu diganti.
   - Jalankan /iazip, lalu upload generated.zip baru ke Dropbox & perbarui URL
     external-host di ItemsAdder/config.yml seperti biasa.
   - Tanpa ItemsAdder: bisa pakai CipiSMP-Ranks-Java-Vanilla.zip di server.properties.

3. LUCKPERMS (PILIH SALAH SATU — REKOMENDASI: A)
   A) Server LIVE (aman untuk pemain baru): jalankan isi
      LuckPerms/live-update-commands.txt dari KONSOL TANPA '/'.
      Prefix teks lama (bobot 1/101/99/97/93/92/67) dibersihkan, lalu diganti badge.
   B) Fresh install SAJA: /lp import cipismp-badges-export.json.gz
      PERINGATAN: import menimpa SELURUH data LP dengan snapshot 22 Nov 2026!
   - LuckPerms/config.yml tidak perlu diubah (meta-formatting sudah 'highest').

4. ESSENTIALSX — WELCOME LOGO DI CHAT (OPSIONAL, tampil di Java & HP)
   - Buka Essentials/motd-cipi-logo.txt, salin 11 baris yang TIDAK diawali '#'
     ke dalam plugins/Essentials/motd.txt (backup motd.txt lama dulu).
   - 5 baris '&r' di bawah logo WAJIB dipertahankan agar teks tidak menimpa logo.
   - Jalankan /ess reload.
   - JANGAN taruh logo di custom-join-message karena akan spam ke semua pemain.

5. TAB & RESTART
   - Jalankan /tab reload.
   - RESTART SERVER PENUH agar Geyser memuat .mcpack baru & semua klien unduh pack.

CATATAN BEDROCK / HP
--------------------
- CHAT (termasuk welcome motd), SCOREBOARD kanan, dan NAMETAG atas kepala menampilkan
  badge lewat glyph_E7.png. Awalan '.' / '_' pada nama pemain HP berasal dari Floodgate.
- Di Bedrock nametag atas kepala hilang saat pemain jongkok (sneak) & hanya terlihat
  dari jarak dekat — itu aturan bawaan klien Bedrock.
- Menu Pause / player list Bedrock (Ore UI) TETAP menampilkan gamertag Xbox asli tanpa
  badge & tanpa header TAB Java — batasan protokol/UI Bedrock, tidak bisa diubah plugin.
"""
    (sp / "README-DEPLOY.txt").write_text(readme, encoding="utf-8")
    zip_dir(sp, DIST / "CipiSMP-Server-Pack.zip")
    return sp


def build_vanilla_server_pack(cfg: dict, vanilla_zip_path: Path, mcpack_path: Path) -> Path:
    """Assemble the FREE no-ItemsAdder drop-in (Paper 26.3 + ViaBackwards + Geyser).

    Layout matches plugins/ so it can be unarchived in plugins/, except _UPLOAD-KE-HOSTING/
    which holds the Java resource pack ZIP + its SHA1 to upload to a direct-link host.
    """
    vp = BUILD / "vanilla-server-pack"
    if vp.exists():
        shutil.rmtree(vp)
    vp.mkdir(parents=True)

    sp = BUILD / "server-pack"
    for folder in ("TAB", "LuckPerms", "Essentials"):
        shutil.copytree(sp / folder, vp / folder)
    geyser_packs = vp / "Geyser-Spigot" / "packs"
    geyser_packs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(mcpack_path, geyser_packs / mcpack_path.name)

    hosting = vp / "_UPLOAD-KE-HOSTING"
    hosting.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(vanilla_zip_path, hosting / vanilla_zip_path.name)
    sha1 = hashlib.sha1(vanilla_zip_path.read_bytes()).hexdigest()
    (hosting / "SHA1.txt").write_text(f"{sha1}\n", encoding="utf-8")
    (hosting / "contoh-server.properties.txt").write_text(
        "# Salin 3 baris ini ke server.properties (ganti URL dengan direct-link hasil upload):\n"
        "resource-pack=https://GANTI-DENGAN-DIRECT-URL-ZIP-KAMU\n"
        f"resource-pack-sha1={sha1}\n"
        "require-resource-pack=false\n",
        encoding="utf-8",
    )

    readme = f"""================================================================
 CipiSMP VANILLA Server Pack — TANPA ItemsAdder (100% GRATIS)
 Untuk Paper 26.3 + ViaVersion/ViaBackwards + Geyser/Floodgate.
 Semua badge (21 rank), logo CIPI SMP, paw, '20 ❤', welcome chat,
 dan Bedrock .mcpack tetap jalan tanpa plugin berbayar!
================================================================

ISI PAKET (relatif terhadap folder plugins/, KECUALI _UPLOAD-KE-HOSTING)
-----------------------------------------------------------------------
TAB/config.yml                              -> DEFAULT v3.8: Layout Nautical 3 kolom + scoreboard 8 baris bersih
TAB/config-compact.yml                      -> OPSI: tanpa layout (hanya pemain asli) + scoreboard 8 baris bersih
TAB/config-no-logo.yml                      -> OPSI: header teks Nautical + scoreboard 9 baris (tanpa logo)
TAB/config-with-health.yml                  -> OPSI: default + '20 ❤' di bawah nametag
TAB/groups.yml                              -> 21 grup LP -> badge di TAB & nametag
TAB/animations.yml                          -> WAJIB TIMPA: UI v3.8 tanpa garis + SB_Kicker (bossbar utuh)
TAB/scoreboard-full-no-logo.yml             -> OPSI: scoreboard statistik lengkap 9 baris (default sudah 8 baris berlogo)
Essentials/motd-cipi-logo.txt               -> OPSI: welcome logo di chat saat join (Java + HP)
LuckPerms/live-update-commands.txt          -> 49 perintah aman untuk server live (tanpa '/')
Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack
_UPLOAD-KE-HOSTING/CipiSMP-Ranks-Java-Vanilla.zip  -> Resource pack Java (format MC 26.3 = 97.1)
_UPLOAD-KE-HOSTING/SHA1.txt                 -> SHA1 wajib untuk server.properties:
                                               {sha1}

LANGKAH 0 — BERESKAN 2 ERROR STARTUP DI LOG-MU DULU (SERVER STOP)
----------------------------------------------------------------
1. Di log-mu ada 'zip END header not found' -> ada 1 file .jar di plugins/ yang
   CORRUPT (terpotong saat upload/download). Urutkan folder plugins/ berdasarkan
   ukuran; cek JAR yang 0 KB atau ukurannya jauh lebih kecil dari aslinya. Coba buka
   JAR mencurigakan dengan 7-Zip/WinRAR — yang gagal dibuka itulah yang rusak.
   Pindahkan JAR rusak itu keluar dari plugins/ (upload ulang dari sumber resmi jika
   masih dibutuhkan, mis. ProtocolLib yang hilang di daftar plugin-mu).
2. Karena kita TIDAK memakai ItemsAdder: buat folder '/backup-jar/' DI LUAR plugins/,
   lalu PINDAHKAN 'ItemsAdder-4.0.18 (1).jar' ke sana. Jangan hanya rename di dalam
   plugins/ kecuali ekstensinya bukan .jar (Paper tetap memindai isi folder plugins/).
   -> Error merah ItemsAdder & ProtocolLib akan hilang total.

LANGKAH 1 — BACKUP & EKSTRAK
----------------------------
1. Di konsol jalankan sebelum stop: lp export sebelum-badge
2. Backup TAB/config.yml, TAB/groups.yml, Essentials/motd.txt, server.properties.
3. STOP server -> upload ZIP ini ke dalam plugins/ -> Unarchive (Yes/Overwrite).
   Hanya TAB/config.yml & TAB/groups.yml lama yang tertimpa; database LP (.mv.db),
   users.yml, skincache.yml, dan Essentials/motd.txt asli TIDAK tersentuh.
4. Pindahkan folder 'plugins/_UPLOAD-KE-HOSTING/' ke PC-mu (atau hapus dari plugins/
   setelah disalin) supaya file .zip di dalamnya tidak ikut terbaca Paper.

LANGKAH 2 — HOSTING RESOURCE PACK JAVA (GRATIS, TANPA AKUN)
----------------------------------------------------------
1. Cek dulu server.properties lamamu: jika 'resource-pack=' sudah terisi URL pack lain
   (mis. pack bawaan ItemsAdder lama), kosongkan/ganti dengan pack kita. Jika ada pack
   lain yang masih dipakai pemain, pack harus digabung, bukan ditumpuk dua.
2. Buka https://mc-packs.net (gratis, tanpa login) -> upload file
   '_UPLOAD-KE-HOSTING/CipiSMP-Ranks-Java-Vanilla.zip'.
   (Alternatif: hosting direct-link lain yang mengembalikan file .zip murni.)
3. Setelah upload, situs memberi 'Download URL' dan 'SHA-1'. Pastikan SHA-1 di situs
   SAMA PERSIS dengan isi SHA1.txt di atas.
4. Buka 'server.properties' di root server, ubah/isi 3 baris ini:
     resource-pack=<Download URL dari mc-packs.net>
     resource-pack-sha1={sha1}
     require-resource-pack=false
   ('false' dulu supaya pemain tidak ter-kick jika gagal unduh; bisa diganti 'true'
    setelah kamu tes sendiri berhasil.)
5. Cek juga folder 'plugins/Geyser-Spigot/packs/': di log-mu Geyser mendaftarkan
   custom blocks/items. Jika ada .mcpack LAMA (mis. pack ItemsAdder/Nautical lama)
   yang tidak dipakai lagi, backup & keluarkan agar tidak bentrok font/UUID.

LANGKAH 3 — START SERVER, LUCKPERMS, TAB & WELCOME
--------------------------------------------------
1. START server, tunggu 'Done'.
2. Buka LuckPerms/live-update-commands.txt -> salin HANYA 49 baris yang diawali 'lp '
   (JANGAN baris '#') ke KONSOL Pterodactyl TANPA '/'. Terakhir harus jalan: lp sync
   JANGAN pakai '/lp import' di server live.
3. Pilih varian TAB (jika belum): untuk '20 ❤' di bawah nama seperti fotomu, ganti
   TAB/config.yml dengan TAB/config-with-health.yml.
4. Welcome chat berlogo (OPSIONAL): kamu sudah punya plugin 'WelcomeText 2.7.1'.
   Pilih SALAH SATU agar tidak dobel: pakai Essentials motd.txt (salin 11 baris
   tanpa '#' dari Essentials/motd-cipi-logo.txt, pertahankan 5 baris '&r') ATAU
   tetap pakai WelcomeText lama. Lalu jalankan di konsol: ess reload
5. Jalankan di konsol: tab reload
6. RESTART penuh server, lalu tes masuk dari Java 26.3 dan HP Bedrock.

CATATAN VIA-VERSION / KLIEN LAMA
--------------------------------
- pack.mcmeta sudah diset untuk Java 1.21.4 s/d 26.3+ (format 46 s/d 97.1+), jadi
  klien 26.3 maupun klien 1.21.x lewat ViaBackwards tidak melihat warning pack usang.
- Klien di bawah 1.21 (mis. 1.20.4) tidak mengenali font 'reference' vanilla modern;
  jika kamu punya pemain <=1.20.6, batasi ViaVersion minimal 1.21+ atau beri tahu kami.
"""
    (vp / "README-DEPLOY.txt").write_text(readme, encoding="utf-8")
    zip_dir(vp, DIST / "CipiSMP-Vanilla-Server-Pack.zip")
    (DIST / "CipiSMP-Ranks-Java-Vanilla.sha1").write_text(f"{sha1}  {vanilla_zip_path.name}\n", encoding="utf-8")
    return vp


def build_craftengine_server_pack(cfg: dict, mcpack_path: Path) -> Path:
    """Assemble native CraftEngine pack (fixed U+E700..E720) + TAB/LP/Geyser configs.

    CRITICAL: AbstractPackManager.generateFonts() appends bitmap providers to any existing
    assets/<ns>/font/<font>.json, or creates one with ONLY those bitmaps. Because we bind
    to minecraft:default (so TAB/Essentials/LuckPerms need no custom font tag), we MUST ship
    assets/minecraft/font/default.json containing VANILLA_FONT_REFS, otherwise vanilla text
    would disappear from the client.
    """
    ns = cfg["namespace"]
    cp = BUILD / "craftengine-server-pack"
    if cp.exists():
        shutil.rmtree(cp)
    cp.mkdir(parents=True)

    vp = BUILD / "vanilla-server-pack"
    for folder in ("TAB", "LuckPerms", "Essentials"):
        shutil.copytree(vp / folder, cp / folder)
    geyser_packs = cp / "Geyser-Spigot" / "packs"
    geyser_packs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(mcpack_path, geyser_packs / mcpack_path.name)

    # Versioned texture path: bypasses CraftEngine's cache-resource-files (and any stale overlay)
    # even if the admin extracts over an existing cipi_ranks folder with preserved ZIP mtimes.
    ce_tex_rel = "font/v38_big"
    pack_root = cp / "CraftEngine" / "resources" / "cipi_ranks"
    cfg_dir = pack_root / "configuration"
    font_dir = pack_root / "resourcepack" / "assets" / "minecraft" / "font"
    tex_dir = pack_root / "resourcepack" / "assets" / ns / "textures" / ce_tex_rel
    cfg_dir.mkdir(parents=True, exist_ok=True)
    font_dir.mkdir(parents=True, exist_ok=True)
    tex_dir.mkdir(parents=True, exist_ok=True)
    write_ping_sprites(pack_root / "resourcepack")

    # Preserve vanilla glyphs (space + default + unifont) so CraftEngine appends, never wipes text.
    (font_dir / "default.json").write_text(
        json.dumps({"providers": list(VANILLA_FONT_REFS)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    last_cp = f"U+{(int(cfg['unicode_page'], 16) << 8) + len(cfg['ranks']) + len(cfg.get('extras', [])) - 1:04X}"
    lines = [
        "# CipiSMP Nautical Ranks — native CraftEngine images",
        f"# Kode Unicode DIPATENKAN U+{cfg['unicode_page']}00..{last_cp} agar 100% cocok dengan TAB, LuckPerms,",
        "# Essentials motd-cipi-logo.txt, dan Geyser CipiSMP-Ranks-Bedrock.mcpack.",
        "# Bisa juga dipanggil di GUI/item CraftEngine: <image:cipi_ranks:owner>, <image:cipi_ranks:cipi_logo>",
        "images:",
    ]
    vanilla_tex = BUILD / "vanilla" / "assets" / ns / "textures" / "font" / "rank"
    entries = [
        (r["id"], r["char"], STYLE_HEIGHTS[r["style"]], STYLE_ASCENT[r["style"]], r["label"])
        for r in cfg["ranks"]
    ] + [
        (e["id"], e["char"], int(e["height"]), int(e["ascent"]), e["id"])
        for e in cfg.get("extras", [])
    ]
    for img_id, char, height, ascent, label in entries:
        if height < ascent:
            raise ValueError(f"CraftEngine mewajibkan height >= ascent pada {img_id}")
        shutil.copyfile(vanilla_tex / f"{img_id}.png", tex_dir / f"{img_id}.png")
        lines += [
            f"  {ns}:{img_id}:",
            f"    file: {ns}:{ce_tex_rel}/{img_id}.png",
            f"    height: {height}",
            f"    ascent: {ascent}",
            "    font: minecraft:default",
            f"    char: '{char}'  # U+{ord(char):04X} {label}",
        ]
    (cfg_dir / "images.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    fix_guide = """================================================================
 CIPI SMP v3.8 — FIX CEPAT LOGO LAMA / IKON KOTAK (□)
================================================================
PENTING (terbukti dari source code CraftEngine 26.11):
  RESTART SERVER SAJA **TIDAK** MEMBUAT/MENG-UPLOAD RESOURCE PACK BARU!
  Saat startup, CraftEngine hanya membaca URL LAMA dari:
      plugins/CraftEngine/cache/mcpacks_default.json
  Satu-satunya pemicu generate + zip + upload ke mcpacks.dev adalah perintah
  di KONSOL (tanpa '/'):  ce reload all   (atau: ce reload pack)

LAKUKAN URUTAN INI (2 MENIT):
1. Buka 'server.properties' di root server -> pastikan KOSONG:
     resource-pack=
     resource-pack-sha1=
2. Pastikan 'plugins/CraftEngine/resources/cipi_ranks/configuration/images.yml'
   sudah versi baru (ada baris 'file: cipi_ranks:font/v38_big/cipi_logo.png').
3. Di 'plugins/CraftEngine/config.yml', pastikan:
     resource-pack.cache-resource-files: false
4. Hapus file cache URL lama 'plugins/CraftEngine/cache/mcpacks_default.json'
   (aman — dibuat ulang otomatis saat upload berikutnya; mencegah pemain yang
   login duluan mendapat URL pack lama).
5. START server, tunggu muncul 'Done (...s)!', LALU di KONSOL jalankan:
     ce reload all
   WAJIB TUNGGU sampai muncul pesan upload selesai & reload pack sukses di konsol
   (biasanya 15-90 detik). Jika gagal upload ke mcpacks.dev, baca error-nya.
6. SETELAH reload pack sukses -> Keluar (disconnect) -> MASUK LAGI -> ACCEPT pack.
   Di dalam game bisa juga tekan F3+T (Java).

DIAGNOSA OTOMATIS (OPSIONAL):
  Salin 'diagnosa-pack.py' ke root server (sejajar server.properties), lalu di
  terminal panel jalankan: python3 diagnosa-pack.py
  Script ini read-only: menunjuk JAR korup ('zip END header not found'), mengecek
  apakah cache mcpacks_default.json lebih tua dari images.yml, dan cek .mcpack Geyser.
"""
    (pack_root / "CE-FIX-CEPAT.txt").write_text(fix_guide, encoding="utf-8")
    diag_src = ROOT / "tools" / "diagnosa_pack.py"
    if diag_src.is_file():
        shutil.copyfile(diag_src, cp / "diagnosa-pack.py")
    zip_dir(
        pack_root.parent,
        DIST / "CipiSMP-CE-ResourcePack-v3.8.zip",
        strip_prefix=pack_root.parent,
    )

    patch_snippet = """# REFERENSI SAJA — JANGAN timpa CraftEngine/config.yml dengan file ini!
# (___version___ di config.yml harus tetap milik versi JAR CraftEngine kamu.)
# Edit 5 bagian ini di plugins/CraftEngine/config.yml lalu restart server:

resource-pack:
  packs:
    default:
      type: mcpacks          # semula: self (TCPShield tidak meneruskan port HTTP self-host)
  supported-version:
    min: 1.21.4              # semula: server (agar klien ViaBackwards 1.21.4+ tetap kompatibel)
    max: latest
  override-uniform-font: true  # badge tetap tampil walau pemain menyalakan Force Unicode Font
  delivery:
    send-on-join: true
    kick-if-declined: false      # semula: true (jangan tendang pemain saat masa tes)
    strict-player-uuid-validation: false  # WAJIB false untuk offline-mode + LoginSecurity

# Biarkan protection / obfuscation tetap nonaktif (fitur Premium dapat merusak pack Geyser/Bedrock).
# Kosongkan resource-pack= & resource-pack-sha1= di server.properties agar prompt pack tidak dobel.
"""
    (cp / "CraftEngine" / "config-cipi-patch.yml").write_text(patch_snippet, encoding="utf-8")
    ready_cfg = ROOT / "templates" / "CraftEngine-config.v148.ready.yml"
    if ready_cfg.is_file():
        shutil.copyfile(ready_cfg, cp / "CraftEngine" / "config.v148.ready.yml")
        shutil.copyfile(ready_cfg, DIST / "CraftEngine-config-v148-SIAP-PAKAI.yml")

    readme = """================================================================
 CipiSMP CRAFTENGINE Server Pack — 100% GRATIS (Community Edition)
 Untuk Paper 26.3 + ViaBackwards + Geyser/Floodgate (offline-mode)
================================================================

LANGKAH 0 — BERSIHKAN PLUGINS LAMA (SERVER STOP)
------------------------------------------------
1. Pindahkan 'ItemsAdder-4.0.18 (1).jar' ke '/backup-jar/' DI LUAR plugins/.
   Jangan pasang ItemsAdder & CraftEngine bersamaan.
2. Bereskan JAR corrupt di log ('zip END header not found'): urutkan plugins/
   berdasarkan ukuran & tes buka dengan 7-Zip; keluarkan JAR yang rusak/0 KB.
3. Sebelum stop jalankan di konsol: lp export sebelum-badge
   Backup juga: TAB/config.yml, TAB/groups.yml, Essentials/motd.txt.

LANGKAH 1 — PASANG CRAFTENGINE COMMUNITY EDITION (GRATIS)
---------------------------------------------------------
1. Download CraftEngine (Community Edition, gratis) untuk Paper 26.3 dari:
   https://modrinth.com/plugin/craftengine  atau  GitHub Xiao-MoMi/craft-engine
   -> taruh JAR-nya di plugins/.
2. START server sekali sampai 'Done', lalu STOP lagi.
   Folder 'plugins/CraftEngine/' akan terbuat otomatis.

LANGKAH 2 — EKSTRAK PAKET INI & ATUR 5 BARIS CONFIG
---------------------------------------------------
1. Upload ZIP ini ke dalam 'plugins/' -> Unarchive (Yes/Overwrite).
   Isi penting:
     CraftEngine/resources/cipi_ranks/configuration/images.yml  (33 gambar: 21 rank + emblem + paw + wordmark + 9 ikon UI)
     CraftEngine/resources/cipi_ranks/resourcepack/...          (PNG + default.json pelindung font)
     Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack           (untuk pemain HP)
     TAB/..., LuckPerms/live-update-commands.txt, Essentials/motd-cipi-logo.txt
2. Jika CraftEngine kamu versi 26.11 (___version___: '148'), kamu bisa langsung rename
   'CraftEngine/config.v148.ready.yml' menjadi 'config.yml' (timpa yang lama) — sudah
   diset lengkap untuk CipiSMP! Untuk versi lain, edit manual 'plugins/CraftEngine/config.yml'
   mengikuti 'CraftEngine/config-cipi-patch.yml':
   - resource-pack.packs.default.type: mcpacks      (hosting gratis otomatis, aman TCPShield)
   - resource-pack.supported-version.min: 1.21.4    (bukan 'server', untuk ViaBackwards)
   - resource-pack.delivery.kick-if-declined: false (selama tes)
   - resource-pack.delivery.strict-player-uuid-validation: false  (wajib utk offline-mode)
   - Pastikan resource-pack.override-uniform-font: true
3. Buka 'server.properties' di root server -> KOSONGKAN 'resource-pack=' dan
   'resource-pack-sha1=' karena CraftEngine yang mengirim pack otomatis.
4. Opsional: folder 'CraftEngine/resources/default/' berisi contoh item/blok bawaan
   CraftEngine (topaz, sofa, dll). Boleh dibiarkan dulu untuk tes /ce.

LANGKAH 3 — START, LUCKPERMS & RELOAD
-------------------------------------
1. START server -> CraftEngine otomatis generate, upload ke mcpacks.dev, & kirim pack.
   Cek konsol: pastikan tidak ada error saat 'upload' / 'resource pack'.
2. Salin HANYA 49 baris berawalan 'lp ' dari LuckPerms/live-update-commands.txt
   ke KONSOL TANPA '/' (terakhir 'lp sync'). Jangan pakai '/lp import' di live.
3. PENTING (v3.8): timpa TAB/config.yml DAN TAB/animations.yml bersamaan.
   - Default config.yml = Layout Nautical 3 kolom (60 slot: pemain kolom 1, profil+badge kamu
     kolom 2, info/store/discord kolom 3) + emblem voxel 3D + clean scoreboard 8 baris berikon.
   - Ingin tanpa kolom info? Pakai TAB/config-compact.yml sebagai config.yml.
   - Ingin '20 ❤' di bawah nametag? Pakai TAB/config-with-health.yml sebagai config.yml.
4. Pilih SATU welcome: Essentials motd.txt (salin 11 baris non-'#' dari
   Essentials/motd-cipi-logo.txt, pertahankan 5 baris '&r') ATAU WelcomeText lama.
5. Pastikan 'resource-pack=' & 'resource-pack-sha1=' di server.properties KOSONG,
   dan 'resource-pack.cache-resource-files: false' di CraftEngine/config.yml.
6. Di konsol jalankan:
     ce reload all
     ess reload
     tab reload
   CATATAN LOGO VOXEL & PING NAUTICAL: tekstur berubah -> resource pack & SHA1 BARU wajib
   terunduh ke klien (rejoin lalu Accept pack / tekan F3+T). 'tab reload' saja tidak cukup!
   Jika logo lama masih muncul / ikon jadi kotak □, baca cipi_ranks/CE-FIX-CEPAT.txt.
7. PENTING: restart penuh server saja TIDAK meng-upload pack baru (CraftEngine memakai
   cache/mcpacks_default.json lama saat startup). Setelah server 'Done', SELALU jalankan
   'ce reload all' di konsol & tunggu upload selesai -> baru masuk dari Java 26.3 & HP -> Accept.

CATATAN BEDROCK / HP
--------------------
- 'generate_bedrock_pack' CraftEngine tidak mengubah font PUA menjadi glyph_E7.png Bedrock.
  Jadi 'CipiSMP-Ranks-Bedrock.mcpack' di Geyser-Spigot/packs/ WAJIB tetap ada.
- Badge tampil di chat, scoreboard kanan, & nametag HP. Pause/Ore UI list tetap gamertag Xbox.
"""
    (cp / "README-DEPLOY.txt").write_text(readme, encoding="utf-8")
    zip_dir(cp, DIST / "CipiSMP-CraftEngine-Server-Pack.zip")
    return cp


def write_glyph_map(cfg: dict, logicals: dict[str, Image.Image]) -> None:
    badge_dir = DIST / "badges"
    if badge_dir.exists():
        shutil.rmtree(badge_dir)
    badge_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Tabel Glyph Rank CipiSMP (Nautical Style)",
        "",
        f"Style: **{cfg['style']}** ({STYLE_HEIGHTS[cfg['style']]}px tinggi logis, "
        f"ascent {STYLE_ASCENT[cfg['style']]}) · Halaman Unicode: **{cfg['unicode_page']}xx**",
        "",
        "Salin kolom **Karakter** untuk `/lp editor` (web editor LuckPerms): "
        "tambahkan permission `prefix.<berat>.&r<karakter> &r` pada grup terkait.",
        "",
        "| Badge | Rank | Grup LuckPerms | Unicode | Karakter | Chat (ItemsAdder) | PlaceholderAPI | Berat | Lebar logis |",
        "|---|---|---|---|---|---|---|---:|---:|",
    ]
    for r in cfg["ranks"]:
        logical = logicals[r["id"]]
        render_badge(spec_for(r), upscale=3).save(badge_dir / f"{r['id']}.png", optimize=True)
        name = r.get("store_name", r["label"].title())
        lines.append(
            f"| ![{r['label']}](badges/{r['id']}.png) | {name} | `{r['group']}` | `{r['unicode']}` "
            f"| `{r['char']}` | `:{r['ia_name']}:` | `%img_{r['ia_name']}%` | {r['weight']} | {logical.width}px |"
        )
    lines += [
        "",
        "> **Catatan:** Di Discord / aplikasi di luar Minecraft, karakter PUA (`U+E7xx`) akan terlihat "
        "sebagai kotak kosong karena font Discord tidak memiliki tekstur Minecraft. Di dalam game "
        "(Java & Bedrock) karakter ini tampil sebagai gambar badge.",
        "",
    ]
    if cfg.get("extras"):
        lines += [
            "",
            "## Glyph Tambahan (Logo & Ikon Server)",
            "",
            "| Gambar | ID | Unicode | Karakter | Chat (ItemsAdder) | PlaceholderAPI | Ukuran logis |",
            "|---|---|---|---|---|---|---|",
        ]
        extra_dir = DIST / "badges"
        for e in cfg["extras"]:
            ex_up = render_extras({"extras": [e]}, 2)[1][e["id"]]
            ex_up.save(extra_dir / f"{e['id']}.png", optimize=True)
            lines.append(
                f"| ![{e['id']}](badges/{e['id']}.png) | `{e['id']}` | `{e['unicode']}` | `{e['char']}` "
                f"| `:{e['ia_name']}:` | `%img_{e['ia_name']}%` | {e['width']}x{e['height']}px |"
            )
        lines.append("")

    (DIST / "glyph-map.md").write_text("\n".join(lines), encoding="utf-8")


def _mc_label(text: str, color: tuple[int, int, int, int], scale: int = 2, shadow: bool = False) -> Image.Image:
    w = sum(char_width(c) for c in text) + 2
    tmp = Image.new("RGBA", (w, 10), (0, 0, 0, 0))
    draw_mc_text(tmp, 0, 1, text, color, shadow=shadow)
    return tmp.resize((tmp.width * scale, tmp.height * scale), Image.NEAREST)


def render_gallery_preview(cfg: dict, logicals: dict[str, Image.Image]) -> Path:
    scale = 3
    pad = 24
    section_header_h = 34
    badge_gap = 12
    title_text = "CIPISMP  NAUTICAL  RANKS"
    title_img = _mc_label(title_text, (255, 255, 255, 255), scale=3, shadow=True)

    max_badge_w = max(logicals[r["id"]].width for r in cfg["ranks"]) * scale
    meta_texts = {r["id"]: f"{r['group']}  {r['unicode']}" for r in cfg["ranks"]}
    max_meta_w = max(
        sum(char_width(c) for c in txt) * 2 for txt in meta_texts.values()
    )
    col_width = max(520, title_img.width + pad * 2, pad * 3 + max_badge_w + 32 + max_meta_w)

    total_h = 96
    for cat in CATEGORY_TITLES:
        cat_ranks = [r for r in cfg["ranks"] if r["category"] == cat]
        if not cat_ranks:
            continue
        total_h += section_header_h
        for r in cat_ranks:
            total_h += logicals[r["id"]].height * scale + badge_gap
        total_h += 18
    total_h += 16

    img = Image.new("RGBA", (col_width, total_h), (15, 17, 24, 255))
    draw = ImageDraw.Draw(img)

    # Header band (darkened pink -> sky blue gradient so white title stays readable)
    for x in range(col_width):
        t = x / col_width
        bright = mix(hex_rgba("#FF5CB3"), hex_rgba("#2EC4FF"), t)
        draw.line((x, 0, x, 74), fill=mix((14, 16, 24, 255), bright, 0.55))
    draw.rectangle((0, 74, col_width, 78), fill=hex_rgba("#FF5CB3"))
    img.alpha_composite(title_img, (pad, 18))

    meta_x = pad + max_badge_w + 40
    y = 96
    for cat, title in CATEGORY_TITLES.items():
        cat_ranks = [r for r in cfg["ranks"] if r["category"] == cat]
        if not cat_ranks:
            continue
        label_img = _mc_label(title, (255, 182, 225, 255), scale=2)
        img.alpha_composite(label_img, (pad, y))
        y += section_header_h

        for r in cat_ranks:
            b = render_badge(spec_for(r), upscale=scale)
            row_h = b.height + 4
            draw.rounded_rectangle(
                (pad - 8, y - 2, col_width - pad + 8, y + row_h - 2), radius=6, fill=(22, 25, 35, 255)
            )
            img.alpha_composite(b, (pad + 4, y))

            meta_s = _mc_label(meta_texts[r["id"]], (170, 178, 196, 255), scale=2)
            img.alpha_composite(meta_s, (meta_x, y + (b.height - meta_s.height) // 2))
            y += b.height + badge_gap
        y += 18

    out = DIST / f"preview-badges-{cfg['style']}.png"
    img.convert("RGB").save(out, optimize=True)
    if cfg["style"] == cfg.get("default_style", "compact"):
        img.convert("RGB").save(DIST / "preview-badges.png", optimize=True)
    return out


def render_ingame_preview(cfg: dict, logicals: dict[str, Image.Image]) -> Path:
    """Mockup chat + TAB list at 1x logical GUI pixels, upscaled 4x nearest."""
    by_group = {r["group"]: r for r in cfg["ranks"]}

    chat_lines = [
        ("owner", "Yudhistira", "Halo semua! rank baru udah jadi"),
        ("admin", "CipiAdmin", "Event malam ini jam 8 yaa"),
        ("legend", "StarPlayer", "GG bang, badge-nya cakep!"),
        ("elite", "MilkShake", "Di HP/Geyser muncul juga?"),
        ("helper", "CipiHelper", "Muncul kak, Java & Bedrock!"),
        ("mvp", "PopGamer", "Gas mabar survival"),
        ("vip", "CutiePie", "Haii semuanya!"),
        ("default", "NewMember", "Cara klaim tanah gimana?"),
    ]
    line_h = max(9, STYLE_HEIGHTS[cfg["style"]] + 1)
    chat_w = max(
        4 + logicals[by_group[grp]["id"]].width + 3 + sum(char_width(c) for c in f"{name} > {msg}") + 6
        for grp, name, msg in chat_lines
    )
    chat_h = len(chat_lines) * line_h + 8
    chat = Image.new("RGBA", (chat_w, chat_h), (20, 20, 24, 255))

    ascent = STYLE_ASCENT[cfg["style"]]
    for i, (grp, name, msg) in enumerate(chat_lines):
        r = by_group[grp]
        base_y = 4 + i * line_h + 7  # vanilla baseline: text top = base_y - 6, shadow bottom = base_y + 1
        badge = logicals[r["id"]]
        top = base_y - ascent + 1
        chat.alpha_composite(badge, (4, top))
        x = 4 + badge.width + 3
        text_y = base_y - 6
        x += draw_mc_text(chat, x, text_y, name, (255, 255, 255, 255))
        x += draw_mc_text(chat, x, text_y, " > ", (140, 140, 150, 255))
        draw_mc_text(chat, x, text_y, msg, (235, 235, 240, 255))

    # TAB list mockup (sorted by staff -> donasi -> member)
    tab_entries = [
        ("owner", "Yudhistira", 12),
        ("co-owner", "DeputyCipi", 24),
        ("manager", "ManagerCipi", 31),
        ("sr-admin", "SrAdminCipi", 45),
        ("admin", "CipiAdmin", 18),
        ("sr-moderator", "SrModCipi", 52),
        ("moderator", "ModCipi", 66),
        ("helper", "CipiHelper", 40),
        ("trainee", "TraineeCipi", 89),
        ("legend", "StarPlayer", 22),
        ("elite", "MilkShake", 35),
        ("mvp", "PopGamer", 19),
        ("vip", "CutiePie", 28),
        ("default", "NewMember", 74),
    ]
    tab_w = max(
        172,
        max(
            2 + logicals[by_group[grp]["id"]].width + 3 + sum(char_width(c) for c in name) + 18
            for grp, name, _ in tab_entries
        ),
    )
    row_h = line_h
    tab_h = 14 + len(tab_entries) * row_h + 6
    tab = Image.new("RGBA", (tab_w, tab_h), (32, 32, 36, 255))
    # Tab header strip
    ImageDraw.Draw(tab).rectangle((0, 0, tab_w, 12), fill=(22, 24, 32, 255))
    draw_mc_text(tab, 6, 3, "CIPISMP.MY.ID", (125, 211, 252, 255))
    counter_txt = "14/100"
    counter_w = sum(char_width(c) for c in counter_txt) - 1
    draw_mc_text(tab, tab_w - counter_w - 4, 3, counter_txt, (200, 200, 210, 255))

    for i, (grp, name, ping) in enumerate(tab_entries):
        r = by_group[grp]
        y0 = 14 + i * row_h
        if i % 2 == 1:
            ImageDraw.Draw(tab).rectangle((0, y0, tab_w, y0 + row_h - 1), fill=(36, 36, 42, 255))
        badge = logicals[r["id"]]
        base_y = y0 + 7
        top = base_y - ascent + 1
        tab.alpha_composite(badge, (2, top))
        x_name = 2 + badge.width + 3
        draw_mc_text(tab, x_name, base_y - 6, name, (240, 240, 245, 255))
        # Ping bars (5 tiny bars)
        bars = max(1, min(5, 6 - ping // 20))
        for b_idx in range(5):
            bh = 1 + b_idx
            bx = tab_w - 12 + b_idx * 2
            col = (85, 255, 85, 255) if b_idx < bars else (60, 70, 60, 255)
            ImageDraw.Draw(tab).rectangle((bx, base_y - bh, bx, base_y - 1), fill=col)

    gap = 12
    pad = 10
    title_h = 24
    tab_block_w = max(tab_w, _mc_label("PREVIEW TAB LIST", (125, 211, 252, 255), scale=2).width)
    comp_w = pad + chat_w + gap + tab_block_w + pad
    comp_h = pad + title_h + max(chat_h, tab_h) + pad
    comp = Image.new("RGBA", (comp_w, comp_h), (12, 13, 18, 255))

    t1 = _mc_label("PREVIEW CHAT", (255, 182, 225, 255), scale=2)
    comp.alpha_composite(t1, (pad, 2))

    t2 = _mc_label("PREVIEW TAB LIST", (125, 211, 252, 255), scale=2)
    comp.alpha_composite(t2, (pad + chat_w + gap, 2))

    comp.alpha_composite(chat, (pad, pad + title_h - 4))
    comp.alpha_composite(tab, (pad + chat_w + gap, pad + title_h - 4))

    out = DIST / f"preview-ingame-{cfg['style']}.png"
    comp.resize((comp_w * 3, comp_h * 3), Image.NEAREST).convert("RGB").save(out, optimize=True)
    if cfg["style"] == cfg.get("default_style", "compact"):
        comp.resize((comp_w * 3, comp_h * 3), Image.NEAREST).convert("RGB").save(
            DIST / "preview-ingame.png", optimize=True
        )
    return out


def draw_small_text(
    img: Image.Image, x: int, y: int, text: str, color: tuple[int, int, int, int], shadow: bool = True
) -> int:
    """Draw 5x5 text (approximates small-caps UI labels in TAB/scoreboard). Returns advance width."""
    px = img.load()
    w, h = img.size
    sh = (color[0] // 4, color[1] // 4, color[2] // 4, color[3])
    passes = [(sh, 1, 1), (color, 0, 0)] if shadow else [(color, 0, 0)]
    for col, dx, dy in passes:
        cx = x + dx
        for ch in text.upper():
            if ch == " ":
                cx += char_width_5x5(ch)
                continue
            rows = FONT_5X5.get(ch)
            if not rows:
                cx += 6
                continue
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == "#" and 0 <= cx + rx < w and 0 <= y + ry + dy < h:
                        px[cx + rx, y + ry + dy] = col
            cx += char_width_5x5(ch)
    return sum(char_width_5x5(c) if c == " " or c in FONT_5X5 else 6 for c in text.upper())


def small_text_width(text: str) -> int:
    return sum(char_width_5x5(c) if c == " " or c in FONT_5X5 else 6 for c in text.upper()) - 1


NAUTICAL_STOPS = [NAUTICAL["pink"], NAUTICAL["lilac"], NAUTICAL["sky"]]
NAUTICAL_STOPS_REV = list(reversed(NAUTICAL_STOPS))


def draw_gradient_small_text(
    img: Image.Image, x: int, y: int, text: str, stops: list[str], shadow: bool = True
) -> int:
    """Draw 5x5 text with a left->right multi-stop MiniMessage-style gradient."""
    n = max(1, len(text) - 1)
    cx = x
    for i, ch in enumerate(text):
        col = (*multi_stop_rgb(stops, i / n), 255)
        adv = char_width_5x5(ch) if ch == " " or ch in FONT_5X5 else 6
        if ch != " ":
            draw_small_text(img, cx, y, ch, col, shadow=shadow)
        cx += adv
    return cx - x


def draw_nautical_rule(img: Image.Image, x0: int, x1: int, y: int, stops: list[str] | None = None) -> None:
    stops = stops or NAUTICAL_STOPS
    draw = ImageDraw.Draw(img)
    for x in range(x0, x1):
        t = (x - x0) / max(1, x1 - x0 - 1)
        draw.point((x, y), fill=(*multi_stop_rgb(stops, t), 255))


def draw_ui_icon(img: Image.Image, kind: str, x: int, y: int, color: tuple[int, int, int, int]) -> int:
    """Tiny 1x GUI icons used by TAB/scoreboard (star, bullet, arrow, dot, clock). Returns width."""
    draw = ImageDraw.Draw(img)
    if kind == "star":
        for dy, row in enumerate(("..#..", ".###.", "#####", ".###.", "..#..")):
            for dx, bit in enumerate(row):
                if bit == "#":
                    draw.point((x + dx, y + dy), fill=color)
        return 5
    if kind == "rarrow":
        draw.line((x, y + 2, x + 5, y + 2), fill=color)
        for dx, dy in ((3, 0), (4, 1), (5, 2), (4, 3), (3, 4)):
            draw.point((x + dx, y + dy), fill=color)
        return 6
    if kind == "bullet":
        draw.line((x, y, x, y + 5), fill=color)
        return 1
    if kind == "arrow":
        for ox in (0, 2):
            draw.point((x + ox, y), fill=color)
            draw.point((x + ox + 1, y + 1), fill=color)
            draw.point((x + ox + 2, y + 2), fill=color)
            draw.point((x + ox + 1, y + 3), fill=color)
            draw.point((x + ox, y + 4), fill=color)
        return 4
    if kind == "dot":
        draw.point((x + 1, y + 2), fill=color)
        return 3
    if kind == "check":
        for dx, dy in ((0, 2), (1, 3), (2, 4), (3, 2), (4, 1), (5, 0)):
            draw.point((x + dx, y + dy), fill=color)
        return 6
    if kind == "clock":
        for dx, dy in ((1, 0), (2, 0), (3, 0), (0, 1), (4, 1), (0, 2), (4, 2), (0, 3), (4, 3), (1, 4), (2, 4), (3, 4)):
            draw.point((x + dx, y + dy), fill=color)
        draw.point((x + 2, y + 1), fill=color)
        draw.point((x + 2, y + 2), fill=color)
        draw.point((x + 3, y + 2), fill=color)
        return 5
    return 0


def render_live_ui_preview(
    cfg: dict,
    logicals: dict[str, Image.Image],
    extras_logical: dict[str, Image.Image],
    extras_rendered: dict[str, Image.Image] | None = None,
) -> Path:
    """Mockup of v3.8 Clean Nautical UI kit: 3-col TAB + 8-row line-free scoreboard + 3D voxel logos.

    Drawn at 1x logical GUI coordinates using the exact extras_logical pixel art, then zoomed 3x
    NEAREST — 1:1 with how Minecraft renders integer-scaled bitmap glyphs at GUI Scale 3.
    """
    by_group = {r["group"]: r for r in cfg["ranks"]}
    by_id = {r["id"]: r for r in cfg["ranks"]}
    pink = (*hex_rgb(NAUTICAL["pink"]), 255)
    lilac = (*hex_rgb(NAUTICAL["lilac"]), 255)
    sky = (*hex_rgb(NAUTICAL["sky"]), 255)
    gold = (*hex_rgb(NAUTICAL["gold"]), 255)
    mint = (*hex_rgb(NAUTICAL["mint"]), 255)
    muted = (148, 158, 178, 255)
    dim = (100, 110, 130, 255)
    gray = (176, 182, 198, 255)
    white = (245, 245, 252, 255)
    ping_sprites = {k: v.resize((10, 8), Image.Resampling.BILINEAR) for k, v in build_ping_sprites().items()}

    # ================= LEFT: NAUTICAL 3-COLUMN TAB LAYOUT (slot-count 60) =================
    tab_w, tab_h = 570, 388
    tab = Image.new("RGBA", (tab_w, tab_h), (13, 14, 20, 255))
    tdraw = ImageDraw.Draw(tab)
    # Bossbar zone at top of screen (logo must clear this)
    tdraw.rectangle((120, 4, tab_w - 120, 8), fill=(190, 80, 180, 255))
    bb_lbl = "BOSSBAR: WELCOME TO CIPI SMP"
    draw_gradient_small_text(tab, (tab_w - small_text_width(bb_lbl)) // 2, 12, bb_lbl, NAUTICAL_STOPS)

    box_top = 24
    tdraw.rectangle((0, box_top, tab_w - 1, tab_h - 1), fill=(20, 19, 30, 255), outline=(52, 42, 74, 255))
    hdr_y = box_top + 4  # header line 0
    stacked_logo = extras_logical["cipi_logo"]  # 80x52 voxel emblem (2x master)
    logo_x = (tab_w - stacked_logo.width) // 2
    logo_y = hdr_y + 3 * 9 + 7 - 8  # line 3 baseline (ascent 8)
    tab.alpha_composite(stacked_logo, (logo_x, logo_y))

    sub1 = "YOU ARE PLAYING ON "
    sub2 = "CIPISMP.MY.ID"
    tot_sub = small_text_width(sub1) + 1 + small_text_width(sub2)
    sx = (tab_w - tot_sub) // 2
    sy = hdr_y + 9 * 9 + 2  # line 9 (3 blank + logo + 5 blank -> tagline)
    draw_small_text(tab, sx, sy, sub1, gray)
    draw_gradient_small_text(tab, sx + small_text_width(sub1) + 1, sy, sub2, NAUTICAL_STOPS)

    grid_y = hdr_y + 12 * 9  # 20 rows * 9px = 180px
    col_xs = [6, 196, 386]
    col_w = 178
    for i, cx in enumerate(col_xs):
        if i % 2 == 1:
            tdraw.rectangle((cx - 3, grid_y - 2, cx + col_w + 1, grid_y + 179), fill=(24, 23, 36, 255))

    def slot_xy(col: int, slot: int) -> tuple[int, int]:
        row = (slot - 1) % 20
        return col_xs[col], grid_y + row * 9

    # --- Column 1: slots 1-2 header + real players in 3-20 ---
    x, y = slot_xy(0, 1)
    tdraw.rectangle((x, y + 1, x + 7, y + 7), fill=(*hex_rgb("#7C3AED"), 255), outline=lilac)
    draw_ui_icon(tab, "star", x + 10, y + 2, pink)
    draw_gradient_small_text(tab, x + 17, y + 2, "PEMAIN ONLINE", NAUTICAL_STOPS)
    x, y = slot_xy(0, 2)
    w_cnt = draw_small_text(tab, x + 8, y + 2, "8", white)
    w_cnt += draw_small_text(tab, x + 8 + w_cnt, y + 2, "/100", dim)
    cx2 = x + 8 + w_cnt + 4
    draw_ui_icon(tab, "dot", cx2, y + 2, dim)
    draw_small_text(tab, cx2 + 5, y + 2, "CIPISMP.MY.ID", lilac)

    sample_players = [
        ("owner", "CellCrist", 5),
        ("co-owner", "mysteriox", 5),
        ("legend", "StarGamer", 5),
        ("elite", "MilkKitten", 4),
        ("mvp", "PopSailor", 4),
        ("vip", "CuteNeko", 3),
        ("freerank", "FreePlayer", 5),
        ("default", "misterambasing", 5),
    ]
    for i, (grp, name, bars) in enumerate(sample_players):
        px_x, py = slot_xy(0, 3 + i)
        badge = logicals[by_group[grp]["id"]]
        tab.alpha_composite(badge, (px_x + 8, py))
        draw_mc_text(tab, px_x + 8 + badge.width + 3, py + 1, name, white)
        tab.alpha_composite(ping_sprites[f"ping_{bars}.png"], (col_xs[0] + col_w - 10, py))

    # --- Column 2: Profil Kamu (21-24) + Dompet & Stat (26-31) ---
    x, y = slot_xy(1, 21)
    tdraw.rectangle((x, y + 1, x + 7, y + 7), fill=(*hex_rgb("#EC4899"), 255), outline=pink)
    draw_ui_icon(tab, "star", x + 10, y + 2, pink)
    draw_gradient_small_text(tab, x + 17, y + 2, "PROFIL KAMU", [NAUTICAL["pink"], NAUTICAL["lilac"]])
    x, y = slot_xy(1, 22)
    draw_mc_text(tab, x + 8, y + 1, "CellCrist", white)
    x, y = slot_xy(1, 23)
    w_lbl = draw_small_text(tab, x + 8, y + 2, "RANK", gray)
    draw_ui_icon(tab, "arrow", x + 8 + w_lbl + 3, y + 2, dim)
    owner_badge = logicals[by_group["owner"]["id"]]
    tab.alpha_composite(owner_badge, (x + 8 + w_lbl + 10, y))
    x, y = slot_xy(1, 24)
    wx = x + 8 + draw_small_text(tab, x + 8, y + 2, "PING", gray) + 3
    wx += draw_ui_icon(tab, "arrow", wx, y + 2, dim) + 3
    wx += draw_small_text(tab, wx, y + 2, "24MS", sky) + 4
    wx += draw_ui_icon(tab, "dot", wx, y + 2, dim) + 3
    wx += draw_small_text(tab, wx, y + 2, "DUNIA", gray) + 3
    draw_small_text(tab, wx, y + 2, "WORLD", white)

    x, y = slot_xy(1, 26)
    draw_ui_icon(tab, "star", x + 8, y + 2, lilac)
    draw_gradient_small_text(tab, x + 15, y + 2, "DOMPET & STAT", [NAUTICAL["lilac"], NAUTICAL["sky"]])
    stat_rows = [
        (27, "BALANCE", "$", mint, "1,250,000", white),
        (28, "SHARDS", "*", gold, "320", white),
        (29, "KILLS", "", pink, "15", white),
        (30, "CLAIM", "", sky, "1,000 BLOK", white),
        (31, "PLAYTIME", "", lilac, "2D 4H", white),
    ]
    for slot, label, sym, sym_col, val, val_col in stat_rows:
        x, y = slot_xy(1, slot)
        wx = x + 8 + draw_small_text(tab, x + 8, y + 2, label, gray) + 3
        wx += draw_ui_icon(tab, "arrow", wx, y + 2, dim) + 3
        if sym:
            wx += draw_small_text(tab, wx, y + 2, sym, sym_col)
        draw_small_text(tab, wx, y + 2, val, val_col)
        if slot == 29:
            wx2 = wx + small_text_width(val) + 4
            wx2 += draw_ui_icon(tab, "dot", wx2, y + 2, dim) + 3
            wx2 += draw_small_text(tab, wx2, y + 2, "DEATHS", gray) + 3
            draw_small_text(tab, wx2, y + 2, "2", white)

    # --- Column 3: Info Server (41-44) + Store (46-48) + Komunitas (50-52) ---
    x, y = slot_xy(2, 41)
    tdraw.rectangle((x, y + 1, x + 7, y + 7), fill=(*hex_rgb("#0284C7"), 255), outline=sky)
    draw_ui_icon(tab, "star", x + 10, y + 2, sky)
    draw_gradient_small_text(tab, x + 17, y + 2, "INFO SERVER", NAUTICAL_STOPS_REV)
    info_rows = [
        (42, "IP", None, NAUTICAL_STOPS_REV, "CIPISMP.MY.ID"),
        (43, "JAM", white, None, "12:23"),
        (44, "TPS", mint, None, "20.0"),
    ]
    for slot, label, vcol, vstops, val in info_rows:
        x, y = slot_xy(2, slot)
        wx = x + 8 + draw_small_text(tab, x + 8, y + 2, label, gray) + 3
        wx += draw_ui_icon(tab, "arrow", wx, y + 2, dim) + 3
        if vstops:
            draw_gradient_small_text(tab, wx, y + 2, val, vstops)
        else:
            draw_small_text(tab, wx, y + 2, val, vcol or white)

    x, y = slot_xy(2, 46)
    tdraw.rectangle((x, y + 1, x + 7, y + 7), fill=(*hex_rgb("#CA8A04"), 255), outline=gold)
    draw_ui_icon(tab, "star", x + 10, y + 2, gold)
    draw_gradient_small_text(tab, x + 17, y + 2, "STORE CIPI", [NAUTICAL["gold"], NAUTICAL["pink"]])
    x, y = slot_xy(2, 47)
    wx = x + 8 + draw_small_text(tab, x + 8, y + 2, "DISKON", gray) + 3
    wx += draw_small_text(tab, wx, y + 2, "30%", white) + 3
    draw_small_text(tab, wx, y + 2, "SEMUA RANK & ITEM", gray)
    x, y = slot_xy(2, 48)
    draw_gradient_small_text(tab, x + 8, y + 2, "STORE.CIPISMP.MY.ID", [NAUTICAL["gold"], NAUTICAL["amber"]])

    x, y = slot_xy(2, 50)
    tdraw.rectangle((x, y + 1, x + 7, y + 7), fill=(*hex_rgb("#4F46E5"), 255), outline=lilac)
    draw_ui_icon(tab, "star", x + 10, y + 2, lilac)
    draw_gradient_small_text(tab, x + 17, y + 2, "KOMUNITAS", [NAUTICAL["lilac"], NAUTICAL["sky"]])
    x, y = slot_xy(2, 51)
    draw_small_text(tab, x + 8, y + 2, "EVENT & BERITA TERBARU", gray)
    x, y = slot_xy(2, 52)
    wx = x + 8 + draw_gradient_small_text(tab, x + 8, y + 2, "/DISCORD", [NAUTICAL["lilac"], NAUTICAL["sky"]]) + 4
    wx += draw_ui_icon(tab, "dot", wx, y + 2, dim) + 4
    draw_gradient_small_text(tab, wx, y + 2, "/FREERANK", [NAUTICAL["gold"], NAUTICAL["ice"]])

    # --- Footer (v3.8: tanpa garis / tanpa progress bar) ---
    foot_y = grid_y + 180 + 6
    cats = ["DISCORD", "STORE", "FREERANK", "HELP"]
    cat_widths = [small_text_width(c) for c in cats]
    f_tot = sum(cat_widths) + 3 * 8
    fx0 = (tab_w - f_tot) // 2
    for i, (cname, cw) in enumerate(zip(cats, cat_widths)):
        if cname == "FREERANK":
            draw_gradient_small_text(tab, fx0, foot_y + 2, cname, [NAUTICAL["gold"], NAUTICAL["ice"]])
        else:
            draw_small_text(tab, fx0, foot_y + 2, cname, gray)
        fx0 += cw
        if i < 3:
            draw_ui_icon(tab, "dot", fx0 + 2, foot_y + 2, dim)
            fx0 += 8
    f2 = "KLAIM RANK GRATIS GE CIPI SEKARANG!"
    draw_small_text(tab, (tab_w - small_text_width(f2)) // 2, foot_y + 12, f2, white)
    f3a, f3b = "/FREERANK", "GRATIS UNTUK SEMUA!"
    f3_tot = small_text_width(f3a) + 9 + small_text_width(f3b)
    fx = (tab_w - f3_tot) // 2
    draw_gradient_small_text(tab, fx, foot_y + 22, f3a, [NAUTICAL["gold"], NAUTICAL["ice"]])
    draw_ui_icon(tab, "dot", fx + small_text_width(f3a) + 3, foot_y + 22, dim)
    draw_small_text(tab, fx + small_text_width(f3a) + 9, foot_y + 22, f3b, gray)
    f4 = "TERIMA KASIH SUDAH BERMAIN DI CIPI SMP"
    f4_w = small_text_width(f4)
    fx4 = (tab_w - (f4_w + 16)) // 2
    draw_ui_icon(tab, "star", fx4, foot_y + 32, pink)
    draw_gradient_small_text(tab, fx4 + 8, foot_y + 32, f4, NAUTICAL_STOPS)
    draw_ui_icon(tab, "star", fx4 + 8 + f4_w + 3, foot_y + 32, sky)

    # ================= RIGHT TOP: 8-LINE CLEAN NAUTICAL SCOREBOARD (NO LINES!) =================
    sb_w = 130  # 118px symmetric wordmark + 6px inner margin on each side
    sb_lines_n = 8
    sb_h = 17 + sb_lines_n * 9 + 5  # 94px (vs 150px di v3.7!)
    sb = Image.new("RGBA", (sb_w, sb_h), (22, 21, 32, 255))
    sdraw = ImageDraw.Draw(sb)
    sdraw.rectangle((0, 0, sb_w - 1, sb_h - 1), outline=(52, 42, 74, 255))
    sdraw.rectangle((0, 0, sb_w - 1, 13), fill=(32, 28, 46, 255))
    kick = "STATISTIK"
    kick_w = small_text_width(kick)
    kx = (sb_w - (kick_w + 16)) // 2
    draw_ui_icon(sb, "star", kx, 4, pink)
    draw_gradient_small_text(sb, kx + 8, 4, kick, NAUTICAL_STOPS)
    draw_ui_icon(sb, "star", kx + 8 + kick_w + 3, 4, sky)

    body_top = 15
    # Line 0: 1-row 3D voxel CIPI SMP wordmark (118x9, baked 35px left = 35px right -> exact center)
    wm = extras_logical["cipi_wordmark"]
    sb.alpha_composite(wm, ((sb_w - wm.width) // 2, body_top))
    # Line 1: clock + pure-digit time & date
    y1 = body_top + 9
    sb.alpha_composite(extras_logical["ui_clock"], (4, y1))
    wx = 16 + draw_small_text(sb, 16, y1 + 2, "12:23", white) + 4
    wx += draw_ui_icon(sb, "dot", wx, y1 + 2, dim) + 3
    draw_small_text(sb, wx, y1 + 2, "06/12/26", gray)
    # Line 2: star + rank + worst-case widest MEMBER CIPI badge (73px)
    y2 = body_top + 18
    sb.alpha_composite(extras_logical["ui_star"], (4, y2))
    wx = 16 + draw_small_text(sb, 16, y2 + 2, "RANK", gray) + 3
    member_badge = logicals[by_group["default"]["id"]]
    sb.alpha_composite(member_badge, (wx, y2))
    # Lines 3..6: coin balance, shard shards, players online, signal ping
    sb_rows = [
        (3, "ui_coin", "BALANCE", "$", mint, "1,250,000", white),
        (4, "ui_shard", "SHARDS", "", gold, "320", gold),
        (5, "ui_players", "ONLINE", "", sky, "8/100", white),
        (6, "ui_signal", "PING", "", mint, "24MS", sky),
    ]
    for ln, ic_id, label, prefix, pcol, val, vcol in sb_rows:
        yy = body_top + ln * 9
        sb.alpha_composite(extras_logical[ic_id], (4, yy))
        wx = 16 + draw_small_text(sb, 16, yy + 2, label, gray) + 3
        wx += draw_ui_icon(sb, "arrow", wx, yy + 2, dim) + 4
        if prefix:
            wx += draw_small_text(sb, wx, yy + 2, prefix, pcol)
        draw_small_text(sb, wx, yy + 2, val, vcol)
    # Line 7: globe + Nautical gradient IP
    y7 = body_top + 7 * 9
    sb.alpha_composite(extras_logical["ui_globe"], (4, y7))
    draw_gradient_small_text(sb, 16, y7 + 2, "CIPISMP.MY.ID", NAUTICAL_STOPS)

    # ================= RIGHT BOTTOM: VOXEL LOGO + UI ICONS + RANK PALETTE CARD =================
    right_w = 188
    card_h = tab_h - sb_h - 22
    card = Image.new("RGBA", (right_w, card_h), (20, 19, 30, 255))
    cdraw = ImageDraw.Draw(card)
    cdraw.rectangle((0, 0, right_w - 1, card_h - 1), outline=(52, 42, 74, 255))
    # 1) Stacked voxel emblem (80x52 native 2x) + caption
    ex0 = 8
    card.alpha_composite(stacked_logo, (ex0, 8))
    tx0 = ex0 + stacked_logo.width + 8
    draw_small_text(card, tx0, 8, "VOXEL 2X BESAR", pink)
    draw_small_text(card, tx0, 17, "80x52 @8X", gray)
    for j, hx_v in enumerate((NAUTICAL["sky"], NAUTICAL["lilac"], NAUTICAL["pink"], NAUTICAL["gold"])):
        cdraw.rectangle((tx0 + j * 11, 28, tx0 + j * 11 + 8, 34), fill=(*hex_rgb(hx_v), 255))
    draw_small_text(card, tx0, 39, "SB TENGAH DI", gold)
    draw_small_text(card, tx0, 48, "JAVA & BEDROCK", gold)

    # 2) UI icon strip (all 12 extras icons)
    ic_y = 66
    draw_small_text(card, 10, ic_y, "IKON PIXEL UI (JAVA & BEDROCK):", lilac)
    ui_ids = [
        "ui_clock", "ui_star", "ui_coin", "ui_shard", "ui_players", "ui_signal",
        "ui_globe", "ui_sword", "ui_shield", "cipi_paw",
    ]
    for i, eid in enumerate(ui_ids):
        r_i, c_i = divmod(i, 5)
        card.alpha_composite(extras_logical[eid], (12 + c_i * 34, ic_y + 9 + r_i * 11))

    # 3) Rank harmony 2x3 badges
    hb_y = ic_y + 36
    draw_small_text(card, 10, hb_y, "SENADA BADGE RANK:", sky)
    harmony_ids = ["member", "milk_cipi", "pop_cipi", "cute_cipi", "star_cipi", "free_cipi"]
    for i, rid in enumerate(harmony_ids):
        r_i, c_i = divmod(i, 2)
        b = logicals[by_id[rid]["id"]]
        cell_x = 8 + c_i * 88
        cell_y = hb_y + 9 + r_i * 11
        card.alpha_composite(b, (cell_x + (80 - b.width) // 2, cell_y))

    # 4) Checklist v3.8 + ping sprites
    ck_y = hb_y + 45
    checks = [
        ("TANPA GARIS & TANPA BAR", mint),
        ("8 BARIS (SEBELUMNYA 14)", sky),
        ("FULL SMALL-CAPS + ANGKA", lilac),
        ("0 BARIS KOSONG DI SCOREBOARD", pink),
    ]
    for i, (txt, col) in enumerate(checks):
        cx0 = 10
        cy0 = ck_y + i * 9
        draw_ui_icon(card, "check", cx0, cy0 + 1, col)
        draw_small_text(card, cx0 + 9, cy0 + 1, txt, gray)
    pg_y = ck_y + 40
    draw_small_text(card, 10, pg_y, "PING:", lilac)
    for i, bars in enumerate((5, 4, 3, 2, 1)):
        card.alpha_composite(ping_sprites[f"ping_{bars}.png"], (36 + i * 14, pg_y - 1))
    draw_small_text(card, 110, pg_y + 1, "1=TRANSPARAN", dim)
    draw_small_text(card, 10, pg_y + 11, "SKIN TAB: CACHE LIVE", muted)

    # ================= COMPOSE + 3x INTEGER ZOOM (1:1 GUI SCALE 3 PIXELS) =================
    pad = 12
    gap = 16
    title_h = 22
    right_x = pad + tab_w + gap
    comp_w = right_x + right_w + pad
    comp_h = pad + title_h + tab_h + pad
    comp = Image.new("RGBA", (comp_w, comp_h), (11, 12, 18, 255))
    t1 = _mc_label("TAB NAUTICAL + LOGO VOXEL 3D", (*hex_rgb(NAUTICAL["pink"]), 255), scale=2)
    t2 = _mc_label("SCOREBOARD v3.8", (*hex_rgb(NAUTICAL["sky"]), 255), scale=2)
    comp.alpha_composite(t1, (pad, 4))
    comp.alpha_composite(t2, (right_x, 4))
    body_y = pad + title_h
    sb_x = right_x + (right_w - sb_w) // 2
    comp.alpha_composite(tab, (pad, body_y))
    comp.alpha_composite(sb, (sb_x, body_y))
    card_y = body_y + sb_h + 22
    t3 = _mc_label("DETAIL V3.8", (*hex_rgb(NAUTICAL["lilac"]), 255), scale=1)
    comp.alpha_composite(t3, (right_x + 4, body_y + sb_h + 6))
    comp.alpha_composite(card, (right_x, card_y))

    out = DIST / "preview-live-tab-scoreboard.png"
    comp.resize((comp_w * 3, comp_h * 3), Image.NEAREST).convert("RGB").save(out, optimize=True)
    return out


def render_welcome_chat_preview(cfg: dict, logicals: dict[str, Image.Image], extras_logical: dict[str, Image.Image]) -> Path:
    """Mockup of the EssentialsX join MOTD in chat (1x logical, zoomed 3x) proving logo never overlaps text."""
    by_group = {r["group"]: r for r in cfg["ranks"]}
    W, H = 256, 150
    img = Image.new("RGBA", (W, H), (14, 16, 22, 255))
    draw_small_text(img, 8, 6, "WELCOME CHAT SAAT JOIN - JAVA & HP", (255, 182, 225, 255))

    chat_top = 20
    chat_h = 122
    # translucent chat background like Minecraft
    img.alpha_composite(Image.new("RGBA", (W - 12, chat_h), (0, 0, 0, 110)), (6, chat_top))

    pad_x = 6 + 4 + 8 * 4  # Minecraft space width ~4px in 5x7 font; keep mockup aligned with pad
    logo = extras_logical["cipi_logo"]
    ascent = int(next(e["ascent"] for e in cfg["extras"] if e["id"] == "cipi_logo"))
    logo_y = chat_top + 4 + 7 - ascent
    img.alpha_composite(logo, (pad_x + 10, logo_y))

    base_y = chat_top + 4 + 6 * 9  # line 6: y = 24 + 54 = 78 (> logo bottom 24 + 51 = 75)
    x0 = pad_x + 10
    draw_small_text(img, x0, base_y + 2, "SELAMAT DATANG DI CIPI SMP!", (125, 211, 252, 255))

    y_halo = base_y + 9
    w_halo = draw_small_text(img, x0, y_halo + 2, "HALO,", (170, 170, 178, 255))
    badge = logicals[by_group["default"]["id"]]
    img.alpha_composite(badge, (x0 + w_halo + 4, y_halo))
    draw_mc_text(img, x0 + w_halo + 4 + badge.width + 4, y_halo + 1, "by2u", (255, 255, 255, 255))

    draw_small_text(img, x0, base_y + 20, "ONLINE: 5/100 - CIPISMP.MY.ID", (220, 220, 230, 255))
    draw_small_text(img, x0, base_y + 29, "STORE.CIPISMP.MY.ID - /DISCORD", (244, 164, 216, 255))
    paw = extras_logical["cipi_paw"]
    img.alpha_composite(paw, (x0, base_y + 36))
    draw_small_text(img, x0 + paw.width + 3, base_y + 38, "KETIK /MENU UNTUK MULAI!", (170, 170, 178, 255))

    out = DIST / "preview-welcome-chat.png"
    img.resize((W * 3, H * 3), Image.NEAREST).convert("RGB").save(out, optimize=True)
    return out


def render_nametag_doc_preview(cfg: dict, logicals: dict[str, Image.Image]) -> Path:
    """Write docs/nametag-explained.png: in-world nametag (1-line default & 2-line with 20 ❤ health)."""
    by_group = {r["group"]: r for r in cfg["ranks"]}
    badge_def = logicals[by_group["default"]["id"]]

    W, H = 390, 210
    img = Image.new("RGBA", (W, H), (15, 17, 24, 255))
    d = ImageDraw.Draw(img)

    def draw_scene(x0: int, label: str, with_health: bool, player_name: str) -> None:
        LY, LW, LH = 30, 186, 172
        for y in range(LY, LY + 124):
            tt = (y - LY) / 124
            col = (int(96 + 70 * tt), int(130 + 60 * tt), int(175 + 55 * tt), 255)
            d.line((x0, y, x0 + LW, y), fill=col)
        d.rectangle((x0, LY + 104, x0 + 50, LY + 124), fill=(84, 120, 88, 255))
        d.rectangle((x0 + 125, LY + 98, x0 + LW, LY + 124), fill=(78, 114, 82, 255))
        d.rectangle((x0, LY + 124, x0 + LW, LY + LH), fill=(121, 85, 58, 255))
        d.rectangle((x0, LY + 124, x0 + LW, LY + 130), fill=(96, 168, 72, 255))
        for gx in range(x0, x0 + LW, 16):
            d.line((gx, LY + 124, gx, LY + LH), fill=(104, 72, 49, 255))

        cx = x0 + LW // 2
        skin, hair = (224, 172, 138, 255), (58, 40, 30, 255)
        shirt, pants = (185, 70, 140, 255), (52, 62, 110, 255)
        d.rectangle((cx - 8, LY + 100, cx - 1, LY + 124), fill=pants)
        d.rectangle((cx + 1, LY + 100, cx + 8, LY + 124), fill=(44, 52, 96, 255))
        d.rectangle((cx - 8, LY + 76, cx + 8, LY + 100), fill=shirt)
        d.rectangle((cx - 13, LY + 76, cx - 9, LY + 99), fill=(165, 60, 125, 255))
        d.rectangle((cx - 13, LY + 94, cx - 9, LY + 100), fill=skin)
        d.rectangle((cx + 9, LY + 76, cx + 13, LY + 99), fill=(165, 60, 125, 255))
        d.rectangle((cx + 9, LY + 94, cx + 13, LY + 100), fill=skin)
        d.rectangle((cx - 8, LY + 60, cx + 8, LY + 76), fill=skin)
        d.rectangle((cx - 8, LY + 60, cx + 8, LY + 65), fill=hair)
        for ex in (-4, 3):
            d.point((cx + ex, LY + 68), fill=(255, 255, 255, 255))
            d.point((cx + ex + 1, LY + 68), fill=(55, 85, 140, 255))

        nw = sum(char_width(c) for c in player_name) - 1
        nt_w = badge_def.width + 4 + nw
        nt_x = cx - nt_w // 2
        nt_y = LY + (34 if with_health else 46)
        box_h = 22 if with_health else 13
        img.alpha_composite(Image.new("RGBA", (nt_w + 8, box_h), (0, 0, 0, 96)), (nt_x - 4, nt_y - 2))
        img.alpha_composite(badge_def, (nt_x, nt_y))
        draw_mc_text(img, nt_x + badge_def.width + 4, nt_y + 1, player_name, (255, 255, 255, 255))
        if with_health:
            hp_txt = "20 "
            hp_w = sum(char_width(c) for c in hp_txt)
            hx = cx - (hp_w + 7) // 2
            draw_mc_text(img, hx, nt_y + 10, hp_txt, (255, 255, 255, 255))
            # 5x5 pixel heart in red
            heart = [".#.#.", "#####", "#####", ".###.", "..#.."]
            for ry, row in enumerate(heart):
                for rx, bit in enumerate(row):
                    if bit == "#":
                        d.point((hx + hp_w + 1 + rx, nt_y + 12 + ry), fill=(255, 60, 70, 255))

        draw_small_text(img, x0 + 4, LY + 4, label, (255, 235, 120, 255))
        sub = "BADGE + NAMA + 20 (DARAH)" if with_health else "BADGE + NAMA"
        draw_small_text(img, x0 + 4, LY + 160, sub, (255, 255, 255, 255))

    draw_scene(8, "DEFAULT (config.yml)", False, "by2u")
    draw_scene(198, "OPSI DARAH (with-health)", True, "_redstone88")

    t = _mc_label("NAMETAG ATAS KEPALA - JAVA & HP", (255, 182, 225, 255), scale=2)
    img.alpha_composite(t, ((W - t.width) // 2, 4))

    docs_dir = ROOT / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    out = docs_dir / "nametag-explained.png"
    img.resize((W * 3, H * 3), Image.NEAREST).convert("RGB").save(out, optimize=True)
    return out


ZIP_FIXED_DATE = (2026, 1, 1, 0, 0, 0)


def write_deterministic_zip(zip_path: Path, entries: list[tuple[Path, str]]) -> None:
    """Write a byte-for-byte reproducible zip regardless of file mtime/OS."""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for src, arcname in sorted(entries, key=lambda item: item[1]):
            info = zipfile.ZipInfo(arcname, date_time=ZIP_FIXED_DATE)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3  # Unix
            info.external_attr = 0o100644 << 16
            zf.writestr(info, src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def zip_dir(src_dir: Path, zip_path: Path, strip_prefix: Path | None = None) -> None:
    base = strip_prefix or src_dir
    entries = [(p, p.relative_to(base).as_posix()) for p in src_dir.rglob("*") if p.is_file()]
    write_deterministic_zip(zip_path, entries)


def validate_outputs(
    cfg: dict,
    logicals: dict[str, Image.Image],
    rendered: dict[str, Image.Image],
    extras_logical: dict[str, Image.Image],
    extras_rendered: dict[str, Image.Image],
) -> None:
    upscale = int(cfg.get("upscale", 4))
    for r in cfg["ranks"]:
        expected_h = STYLE_HEIGHTS[r["style"]]
        logical = logicals[r["id"]]
        java_img = rendered[r["id"]]
        assert logical.height == expected_h, f"{r['id']}: tinggi logis {logical.height} != {expected_h}"
        assert java_img.height == expected_h * upscale, f"{r['id']}: tinggi PNG bukan kelipatan bulat!"
        assert java_img.width == logical.width * upscale
        if STYLE_ASCENT[r["style"]] > expected_h:
            raise AssertionError(f"{r['id']}: y_position/ascent > scale_ratio/height (ditolak Minecraft/IA)")
    for e in cfg.get("extras", []):
        lg = extras_logical[e["id"]]
        up = extras_rendered[e["id"]]
        e_upscale = int(e.get("upscale", upscale))
        assert lg.size == (int(e["width"]), int(e["height"]))
        assert up.size == (lg.width * e_upscale, lg.height * e_upscale)
        assert int(e["ascent"]) <= int(e["height"]) <= 256

    # Verify generated JSON files parse cleanly
    json.loads((BUILD / "vanilla" / "assets" / "minecraft" / "font" / "default.json").read_text("utf-8"))
    json.loads((BUILD / "vanilla" / "pack.mcmeta").read_text("utf-8"))
    json.loads((BUILD / "bedrock" / "manifest.json").read_text("utf-8"))


def main() -> int:
    args = parse_args()
    cfg = load_config(args.style)
    upscale = int(cfg.get("upscale", 4))

    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    DIST.mkdir(parents=True, exist_ok=True)

    logicals: dict[str, Image.Image] = {}
    rendered: dict[str, Image.Image] = {}
    for r in cfg["ranks"]:
        spec = spec_for(r)
        logicals[r["id"]] = render_badge_logical(spec)
        rendered[r["id"]] = render_badge(spec, upscale=upscale)

    extras_logical, extras_rendered = render_extras(cfg, upscale)
    logo_extra = next((e for e in cfg.get("extras", []) if e["id"] == "cipi_logo"), None)
    logo_4k_path: Path | None = None
    if logo_extra is not None and logo_extra["kind"] == "voxel_stacked":
        logo_4k_path = export_voxel_4k(DIST / "CIPI-SMP-Logo-HD-3840x1920.png")
    elif logo_extra is not None and logo_extra["kind"] == "logo":
        logo_master = Image.open(ROOT / logo_extra["source"]).convert("RGBA")
        logo_4k_path = export_logo_4k(logo_master, DIST / "CIPI-SMP-Logo-HD-3840x1920.png")
    pack_icon = build_pack_icon(cfg)

    ia_root = write_itemsadder(cfg, rendered, extras_rendered)
    vanilla_root = write_vanilla_java(cfg, rendered, extras_rendered, pack_icon)
    bedrock_root, bedrock_notes = write_bedrock(cfg, logicals, extras_logical, pack_icon)

    write_plugin_configs(cfg)
    write_glyph_map(cfg, logicals)
    gallery_path = render_gallery_preview(cfg, logicals)
    ingame_path = render_ingame_preview(cfg, logicals)
    live_ui_path = render_live_ui_preview(cfg, logicals, extras_logical, extras_rendered)
    welcome_ui_path = render_welcome_chat_preview(cfg, logicals, extras_logical)
    nametag_doc_path = render_nametag_doc_preview(cfg, logicals)

    validate_outputs(cfg, logicals, rendered, extras_logical, extras_rendered)

    suffix = "" if cfg["style"] == cfg.get("default_style", "compact") else f"-{cfg['style']}"
    zip_dir(ia_root, DIST / f"CipiSMP-Ranks-ItemsAdder{suffix}.zip", strip_prefix=ia_root)
    vanilla_zip_path = DIST / f"CipiSMP-Ranks-Java-Vanilla{suffix}.zip"
    zip_dir(vanilla_root, vanilla_zip_path)
    mcpack_path = DIST / f"CipiSMP-Ranks-Bedrock{suffix}.mcpack"
    zip_dir(bedrock_root, mcpack_path)

    if cfg["style"] == cfg.get("default_style", "compact"):
        build_server_pack(cfg, ia_root, mcpack_path)
        build_vanilla_server_pack(cfg, vanilla_zip_path, mcpack_path)
        build_craftengine_server_pack(cfg, mcpack_path)

    config_entries = [(p, f"configs/{p.name}") for p in (DIST / "configs").glob("*") if p.is_file()]
    config_entries.append((DIST / "glyph-map.md", "glyph-map.md"))
    write_deterministic_zip(DIST / "CipiSMP-Ranks-Configs.zip", config_entries)

    quickstart = ROOT / "templates" / "CARA-PAKAI.txt"
    if quickstart.is_file():
        shutil.copyfile(quickstart, DIST / "CARA-PAKAI.txt")

    print(f"OK: {len(cfg['ranks'])} rank dibuat (style={cfg['style']}, page={cfg['unicode_page']}xx)")
    max_w = max((logicals[r['id']].width, r['label']) for r in cfg["ranks"])
    print(f"Badge terlebar: {max_w[1]} ({max_w[0]}px logis)")
    print(f"Gallery : {gallery_path.relative_to(ROOT)}")
    print(f"In-game : {ingame_path.relative_to(ROOT)}")
    print(f"Live UI : {live_ui_path.relative_to(ROOT)}")
    print(f"Welcome : {welcome_ui_path.relative_to(ROOT)}")
    print(f"Nametag : {nametag_doc_path.relative_to(ROOT)}")
    if logo_4k_path is not None:
        print(f"Logo 4K : {logo_4k_path.relative_to(ROOT)}")
    for note in bedrock_notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
