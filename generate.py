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
import io
import json
import shutil
import sys
import uuid
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

from tools.badge import (
    ICONS,
    ICON_THEMES,
    STYLE_ASCENT,
    STYLE_HEIGHTS,
    BadgeSpec,
    hex_rgba,
    mix,
    render_badge,
    render_badge_logical,
)
from tools.font_5x7 import FONT_5X7, char_width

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

    return cfg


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
    return {
        "pack": {
            "pack_format": 46,
            "supported_formats": {"min_inclusive": 15, "max_inclusive": 999},
            "description": "CipiSMP Nautical Ranks - Java + Geyser",
        }
    }


def write_itemsadder(cfg: dict, rendered: dict[str, Image.Image]) -> Path:
    ns = cfg["namespace"]
    base = BUILD / "itemsadder" / "contents" / ns
    tex_dir = base / "resourcepack" / "assets" / ns / "textures" / "font" / "rank"
    cfg_dir = base / "configs"
    tex_dir.mkdir(parents=True, exist_ok=True)
    cfg_dir.mkdir(parents=True, exist_ok=True)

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

    yml_path = cfg_dir / f"{ns}.yml"
    yml_path.write_text("\n".join(lines), encoding="utf-8")
    return BUILD / "itemsadder"


def write_vanilla_java(cfg: dict, rendered: dict[str, Image.Image], pack_icon: Image.Image) -> Path:
    ns = cfg["namespace"]
    base = BUILD / "vanilla"
    tex_dir = base / "assets" / ns / "textures" / "font" / "rank"
    font_dir = base / "assets" / "minecraft" / "font"
    tex_dir.mkdir(parents=True, exist_ok=True)
    font_dir.mkdir(parents=True, exist_ok=True)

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


def write_bedrock(cfg: dict, logicals: dict[str, Image.Image], pack_icon: Image.Image) -> tuple[Path, list[str]]:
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
    tab_ranks = [r for r in ranks if r.get("tab_sort")]
    group_order = ",".join(r["group"] for r in tab_ranks)

    # 1) LuckPerms console commands
    lp_lines = [
        "# CipiSMP Nautical Ranks - LuckPerms (jalankan dari KONSOL server tanpa '/')",
        "# Prefix berisi karakter Unicode asli + &r agar badge tidak ketint warna chat lain.",
        "# Jika grup belum dibuat, hapus tanda '#' pada baris 'lp creategroup' yang diperlukan.",
        "# Berlaku untuk Java DAN Bedrock/Geyser tanpa placeholder tambahan.",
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
        '  tabprefix: "%luckperms_prefix% "',
        '  tagprefix: "%luckperms_prefix% "',
        '  customtabname: "%player%"',
        '  tabsuffix: "%luckperms_suffix%"',
        '  tagsuffix: "%luckperms_suffix%"',
        "",
    ]
    (out / "TAB-groups.yml").write_text("\n".join(tg_lines), encoding="utf-8")

    # 4) Ready-to-use TAB config.yml (surgical line edit on CipiSMP base template)
    base_tab = ROOT / "templates" / "TAB-config.base.yml"
    if base_tab.is_file():
        raw_lines = base_tab.read_text(encoding="utf-8").splitlines()
        patched: list[str] = [
            "# [CIPI RANKS] Berdasarkan CipiSMP-TAB-config-1bar.yml (17 Nov 2026).",
            "# [CIPI RANKS] HANYA 2 bagian yang diubah: scoreboard-teams.sorting-types",
            "# [CIPI RANKS] dan primary-group-finding-list. Cek tanggal config live-mu dulu",
            "# [CIPI RANKS] sebelum menimpa agar perubahan lain setelah 17 Nov tidak hilang.",
        ]
        in_primary = False
        primary_done = False
        import re

        for line in raw_lines:
            m_groups = re.match(r"^(\s*)-\s*GROUPS:.*$", line)
            if m_groups:
                patched.append(f'{m_groups.group(1)}- "GROUPS:{group_order}"')
                continue
            if re.match(r"^primary-group-finding-list:\s*$", line):
                in_primary = True
                patched.append(line)
                continue
            if in_primary:
                if re.match(r"^\s+-\s+.*$", line):
                    if not primary_done:
                        patched.extend(f"  - {r['group']}" for r in tab_ranks)
                        primary_done = True
                    continue
                in_primary = False
            patched.append(line)
        (out / "TAB-config-ready.yml").write_text("\n".join(patched) + "\n", encoding="utf-8")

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


def validate_outputs(cfg: dict, logicals: dict[str, Image.Image], rendered: dict[str, Image.Image]) -> None:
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

    ia_root = write_itemsadder(cfg, rendered)
    vanilla_root = write_vanilla_java(cfg, rendered, build_pack_icon(cfg))
    bedrock_root, bedrock_notes = write_bedrock(cfg, logicals, build_pack_icon(cfg))

    write_plugin_configs(cfg)
    write_glyph_map(cfg, logicals)
    gallery_path = render_gallery_preview(cfg, logicals)
    ingame_path = render_ingame_preview(cfg, logicals)

    validate_outputs(cfg, logicals, rendered)

    suffix = "" if cfg["style"] == cfg.get("default_style", "compact") else f"-{cfg['style']}"
    zip_dir(ia_root, DIST / f"CipiSMP-Ranks-ItemsAdder{suffix}.zip", strip_prefix=ia_root)
    zip_dir(vanilla_root, DIST / f"CipiSMP-Ranks-Java-Vanilla{suffix}.zip")
    zip_dir(bedrock_root, DIST / f"CipiSMP-Ranks-Bedrock{suffix}.mcpack")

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
    for note in bedrock_notes:
        print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
