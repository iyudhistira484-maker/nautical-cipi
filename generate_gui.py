#!/usr/bin/env python3
"""Build CipiSMP Nautical Animated GUI Kit v3.9 (CraftEngine 26.11 + DeluxeMenus + EconomyShopGUI).

Outputs:
  dist/CipiSMP-Nautical-GUI-Pack-v3.9.zip   (drop-in ke folder plugins/)
  dist/CipiSMP-CE-GUI-Only-v3.9.zip         (drop-in ke plugins/CraftEngine/resources/)
  dist/preview-gui-main-menu.png            (mockup /menu 3x)
  dist/preview-gui-shop.png                 (mockup EconomyShopGUI 3x)
  dist/preview-gui-animated.gif             (animasi gabungan frame + item .mcmeta)
  dist/gui-codepoints.md                    (tabel U+F000..F01E + contoh title)
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from generate import ROOT, write_deterministic_zip
from tools.font_5x7 import FONT_5X7, char_width
from tools.nautical_gui import (
    ACCENTS,
    GOLD,
    HULL,
    HULL_DARK,
    ICE,
    INK,
    ITEM_SPECS,
    LILAC,
    MINT,
    OUTLINE,
    PINK,
    ROSE,
    ROSE_DEEP,
    SKY,
    SKY_DEEP,
    SLATE,
    TRANSPARENT,
    WELL_RIM_HI,
    WELL_RIM_LO,
    GuiSpec,
    build_layouts,
    draw_pixel_text,
    draw_pixel_text_left,
    text_pixel_width,
    render_gui_frame,
    render_item_logical,
    render_item_texture,
    rgba,
    slot_cell_origin,
    slot_item_origin,
)

BUILD = ROOT / "build" / "cipi-gui-pack"
DIST = ROOT / "dist"
NS = "cipi_gui"
GUI_TEX_REL = "font/gui_v39"
BASE_CODEPOINT = 0xF000
SHIFT_NEG_11_RAW = "\uf808\uf802"  # CraftEngine <shift:-11> = -8 (\uf808) + -3 (\uf802)

ANIMATED_LAYOUTS = ("menu_main", "menu_sub", "menu_store", "shop_sections", "shop_section", "confirm")


def make_pack_mcmeta() -> dict:
    return {
        "pack": {
            "pack_format": 97,
            "min_format": 46,
            "max_format": 97,
            "supported_formats": {"min_inclusive": 46, "max_inclusive": 97},
            "description": "CipiSMP Nautical Animated GUI v3.9 - Java 1.21.4 s/d 26.3+ & Geyser",
        }
    }


def title_for(image_id: str, papi: bool = False) -> str:
    """DeluxeMenus & EconomyShopGUI parse legacy '&' + PAPI, NOT MiniMessage.

    Raw form works even without PAPI title support; PAPI form is human-readable.
    Both rely on `minecraft:default` font (no <font:...> tag needed).
    """
    if papi:
        return f"&f%shift_raw_-11%%image_raw_{image_id}%"
    cp = CODEPOINTS[image_id]
    return f"&f{SHIFT_NEG_11_RAW}{chr(cp)}"


CODEPOINTS: dict[str, int] = {}


def build_codepoint_table(layouts: dict[str, GuiSpec]) -> dict[str, int]:
    table: dict[str, int] = {}
    cp = BASE_CODEPOINT
    for key in ANIMATED_LAYOUTS:
        if key not in layouts:
            continue
        for f in range(4):
            img_id = f"{NS}:{key}" if f == 0 else f"{NS}:{key}_f{f}"
            table[img_id] = cp
            cp += 1
    for key in sorted(layouts):
        if key in ANIMATED_LAYOUTS:
            continue
        table[f"{NS}:{key}"] = cp
        cp += 1
    if cp > 0xF7FF:
        raise ValueError("GUI codepoints overflow into CraftEngine offset-characters page U+F800+")
    return table


def write_craftengine_pack(layouts: dict[str, GuiSpec]) -> Path:
    pack_root = BUILD / "CraftEngine" / "resources" / NS
    cfg_dir = pack_root / "configuration"
    rp_dir = pack_root / "resourcepack"
    gui_tex_dir = rp_dir / "assets" / NS / "textures" / GUI_TEX_REL
    item_tex_dir = rp_dir / "assets" / NS / "textures" / "item" / "gui"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    gui_tex_dir.mkdir(parents=True, exist_ok=True)
    item_tex_dir.mkdir(parents=True, exist_ok=True)

    (rp_dir / "pack.mcmeta").write_text(json.dumps(make_pack_mcmeta(), indent=2) + "\n", encoding="utf-8")

    # images.yml — fixed U+F000.. in minecraft:default so legacy '&' menus + TAB/PAPI work
    lines = [
        "# CipiSMP Nautical Animated GUI v3.9 — CraftEngine 26.11 images",
        "# DIPATENKAN di U+F000..U+F01B (bebas dari rank E700..E720, spacer E200,",
        "# emoji default E000+, dan offset-characters F800..F81D).",
        "#",
        "# Title SIAP PAKAI (DeluxeMenus / EconomyShopGUI — tanpa MiniMessage):",
        "#   &f%shift_raw_-11%%image_raw_cipi_gui:menu_main%",
        "#   atau raw: '&f\\uf808\\uf802" + chr(CODEPOINTS[f"{NS}:menu_main"]) + "'",
        "# Versi MiniMessage (untuk plugin berbasis Adventure):",
        "#   <white><shift:-11><image:cipi_gui:menu_main>",
        "#",
        "# bedrock.ui_image: true -> CraftEngine Geyser extension menggambar panel",
        "# yang sama di HP/Bedrock lewat textures/ce_gui_glyphs (pocket-layout: classic).",
        "images:",
    ]
    for img_id, cp in CODEPOINTS.items():
        short = img_id.split(":", 1)[1]
        base_key = re.sub(r"_f[123]$", "", short)
        spec = layouts[base_key]
        frame = 0 if short == base_key else int(short.rsplit("_f", 1)[1])
        tex_name = f"{short}.png"
        render_gui_frame(spec, frame=frame).save(gui_tex_dir / tex_name, optimize=True)
        lines += [
            f"  {img_id}:",
            f"    file: {NS}:{GUI_TEX_REL}/{tex_name}",
            f"    height: {spec.height}",
            "    ascent: 18",
            "    font: minecraft:default",
            f"    char: '{chr(cp)}'  # U+{cp:04X} {short} ({spec.rows} baris, frame {frame})",
            "    bedrock:",
            "      ui_image: true",
        ]
    (cfg_dir / "images.yml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    # items.yml + animated item textures (.png.mcmeta)
    tpl_lines = [
        "templates:",
        f"  {NS}:gui_icon:",
        "    material: ${material}",
        "    data:",
        "      item_name: <!i>${name}",
        "      lore: ${lore}",
        "      tooltip_display:",
        "        hide_tooltip: ${hide_tooltip}",
        "    model:",
        "      type: minecraft:model",
        "      path: ${model_path}",
        "      generation:",
        "        parent: minecraft:item/generated",
        "        textures:",
        "          layer0: ${model_path}",
        "",
        "items:",
    ]
    item_lines: list[str] = []
    for key in sorted(ITEM_SPECS):
        spec = ITEM_SPECS[key]
        tex, mcmeta = render_item_texture(key)
        tex.save(item_tex_dir / f"{key}.png", optimize=True)
        if mcmeta is not None:
            (item_tex_dir / f"{key}.png.mcmeta").write_text(json.dumps(mcmeta, indent=2) + "\n", encoding="utf-8")
        lore_yaml = "[" + ", ".join("'" + ("<!i>" + line if line else "") .replace("'", "''") + "'" for line in spec.lore) + "]"
        model_path = f"{NS}:item/gui/{key}"
        item_lines += [
            f"  {NS}:{key}:",
            f"    template: {NS}:gui_icon",
            "    arguments:",
            f"      material: {spec.base_material}",
            f"      name: \"{spec.name}\"",
            f"      lore: {lore_yaml}",
            f"      hide_tooltip: {'true' if spec.hidden_tooltip else 'false'}",
            f"      model_path: {model_path}",
        ]
    (cfg_dir / "items.yml").write_text("\n".join(tpl_lines + item_lines) + "\n", encoding="utf-8")
    return pack_root


def filler_entries(slots: list[int], wave: bool = False) -> dict:
    item_key = "wave_filler" if wave else "filler"
    return {
        str(s): {
            "material": f"craftengine-{NS}:{item_key}",
            "display_name": " ",
            "hide_tooltip": True,
        }
        for s in slots
    }


def write_deluxemenus_demo() -> Path:
    """Standalone /cipimenu demo so live /menu is NOT hijacked before live configs arrive."""
    dm_dir = BUILD / "DeluxeMenus" / "gui_menus"
    dm_dir.mkdir(parents=True, exist_ok=True)
    used = {4, 19, 22, 25, 38, 40, 42, 45, 46, 49, 53}
    fillers = filler_entries([s for s in range(54) if s not in used])

    def ce_item(key: str, name: str, lore: list[str], commands: list[str] | None = None) -> dict:
        entry: dict = {
            "material": f"craftengine-{NS}:{key}",
            "display_name": name,
            "lore": lore,
        }
        if commands:
            entry["left_click_commands"] = commands
        return entry

    items: dict = {
        "profil": ce_item(
            "profile",
            "&#F5F3FF&lᴘʀᴏꜰɪʟ ᴘᴇʟᴀʏᴀʀ",
            [
                "&#94A3B8Nama: &#F5F3FF%player_name%",
                "&#94A3B8Rank: %luckperms_prefix%",
                "&#94A3B8Ping: &#7DD3FC%player_ping%ms",
            ],
        ),
        "card_survival": ce_item(
            "compass",
            "&#7DD3FC&lꜱᴜʀᴠɪᴠᴀʟ & ᴡᴀʀᴘꜱ",
            ["", "&#94A3B8Pindah ke spawn, warp publik,", "&#94A3B8claim, dan dunia resource.", "", "&#FDE047▶ Klik untuk membuka!"],
            ["[player] warps", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_shop": ce_item(
            "shop",
            "&#5EEAD4&lꜱᴇʀᴠᴇʀ ꜱʜᴏᴘ",
            ["", "&#94A3B8Beli & jual blok, ore, makanan,", "&#94A3B8spawner, dan barang nether.", "", "&#5EEAD4▶ Klik untuk belanja!"],
            ["[player] shop", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_store": ce_item(
            "crate",
            "&#F472B6&lᴄʀᴀᴛᴇꜱ & ꜱᴛᴏʀᴇ",
            ["", "&#94A3B8Beli kunci crate, rank Cipi,", "&#94A3B8dan perk pendukung server.", "", "&#FDE047▶ Klik untuk melihat!"],
            ["[player] shopkey", "[sound] UI_BUTTON_CLICK"],
        ),
        "util_rtp": ce_item(
            "rtp",
            "&#5EEAD4&lʀᴀɴᴅᴏᴍ ᴛᴇʟᴇᴘᴏʀᴛ",
            ["&#94A3B8Mulai petualangan di titik acak.", "", "&#5EEAD4▶ Klik untuk RTP!"],
            ["[close]", "[player] rtp", "[sound] ENTITY_EXPERIENCE_ORB_PICKUP"],
        ),
        "util_vote": ce_item(
            "vote",
            "&#FDE047&lᴠᴏᴛᴇ & ʜᴀᴅɪᴀʜ",
            ["&#94A3B8Vote harian untuk key & shards.", "", "&#FDE047▶ Klik untuk vote!"],
            ["[player] vote", "[sound] UI_BUTTON_CLICK"],
        ),
        "util_discord": ce_item(
            "discord",
            "&#7DD3FC&lᴅɪꜱᴄᴏʀᴅ",
            ["&#94A3B8Info update, event & giveaway.", "", "&#7DD3FC▶ Klik untuk link!"],
            ["[player] discord", "[sound] UI_BUTTON_CLICK"],
        ),
        "bar_shards": ce_item(
            "shard",
            "&#C084FC&lꜱʜᴀʀᴅꜱ",
            ["&#94A3B8Mata uang spesial event & store."],
            ["[player] shards", "[sound] UI_BUTTON_CLICK"],
        ),
        "bar_balance": ce_item(
            "coin",
            "&#FDE047&lʙᴀʟᴀɴᴄᴇ",
            ["&#94A3B8Saldo kamu:", "&#FDE047$%vault_eco_balance_formatted%"],
        ),
        "bar_info": ce_item(
            "pearl",
            "&#F472B6&lᴄɪᴘɪꜱᴍᴘ.ᴍʏ.ɪᴅ",
            ["&#94A3B8Online: &#F5F3FF%server_online%&#94A3B8/&#F5F3FF%server_max_players%", "&#94A3B8Store: &#F472B6store.cipismp.my.id"],
        ),
        "bar_close": ce_item(
            "close",
            "&#FB7185&lᴛᴜᴛᴜᴘ",
            ["&#94A3B8Tutup menu utama."],
            ["[close]", "[sound] UI_BUTTON_CLICK"],
        ),
    }
    slot_map = {
        "profil": 4,
        "card_survival": 19,
        "card_shop": 22,
        "card_store": 25,
        "util_rtp": 38,
        "util_vote": 40,
        "util_discord": 42,
        "bar_shards": 45,
        "bar_balance": 46,
        "bar_info": 49,
        "bar_close": 53,
    }
    wave_slots = [36 + c for c in (0, 1, 3, 5, 7, 8)]  # utility row 4 water channel
    placed = {f"{k}_{slot_map[k]}": {"slots": [slot_map[k]], "priority": 3, **v} for k, v in items.items()}
    placed["filler_background"] = {
        "slots": sorted(int(s) for s in fillers if int(s) not in wave_slots),
        "priority": 1,
        "material": f"craftengine-{NS}:filler",
        "display_name": " ",
        "hide_tooltip": True,
    }
    placed["filler_water_channel"] = {
        "slots": wave_slots,
        "priority": 2,
        "material": f"craftengine-{NS}:wave_filler",
        "display_name": " ",
        "hide_tooltip": True,
    }

    menu = {
        "menu_title": title_for(f"{NS}:menu_main"),
        # Readable PAPI equivalent: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_main%'
        "open_command": ["cipimenu", "menum"],
        "size": 54,
        "update_interval": 20,
        "items": placed,
    }
    out = dm_dir / "cipi_nautical_menu.yml"
    out.write_text(
        "# CipiSMP Nautical GUI v3.9 — Demo aman (/cipimenu), TIDAK menimpa /menu live.\n"
        "# Ganti open_command ke [menu] setelah menu live lama dibackup/di-patch.\n"
        + yaml.safe_dump(menu, allow_unicode=True, sort_keys=False, width=140),
        encoding="utf-8",
    )
    return out


def write_esgui_snippet() -> Path:
    es_dir = BUILD / "EconomyShopGUI"
    es_dir.mkdir(parents=True, exist_ok=True)
    snippet = {
        "_PETUNJUK": [
            "EconomyShopGUI 7.x memakai legacy '&' + PlaceholderAPI (bukan MiniMessage).",
            "1) config.yml -> main-menu-title / shop-menu-title: pakai nilai 'title_papi' di bawah.",
            "2) sections.yml -> setiap section 'title': pakai shop_sections (sesuaikan size=36).",
            "3) shops/*.yml -> 'title': pakai shop_section (size=54).",
            "4) Ikon nav bisa memakai item-model: cipi_gui:item/gui/<nama> pada base material yang sama.",
        ],
        "title_papi": {
            "main_sections_27": f"&f%shift_raw_-11%%image_raw_{NS}:shop_sections_3%",
            "main_sections_36": f"&f%shift_raw_-11%%image_raw_{NS}:shop_sections%",
            "shop_page_54": f"&f%shift_raw_-11%%image_raw_{NS}:shop_section%",
        },
        "title_raw": {
            "main_sections_27": title_for(f"{NS}:shop_sections_3"),
            "main_sections_36": title_for(f"{NS}:shop_sections"),
            "shop_page_54": title_for(f"{NS}:shop_section"),
        },
        "nav_items_item_model": {
            "previous_page": {"material": "ARROW", "item-model": f"{NS}:prev"},
            "next_page": {"material": "ARROW", "item-model": f"{NS}:next"},
            "back_button": {"material": "SPECTRAL_ARROW", "item-model": f"{NS}:back"},
            "close_button": {"material": "BARRIER", "item-model": f"{NS}:close"},
            "balance_info": {"material": "GOLD_INGOT", "item-model": f"{NS}:coin"},
            "filler": {"material": "GRAY_STAINED_GLASS_PANE", "item-model": f"{NS}:filler", "hide-tooltip": True},
        },
    }
    out = es_dir / "cipi-esgui-snippet.yml"
    out.write_text(yaml.safe_dump(snippet, allow_unicode=True, sort_keys=False, width=140), encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# Studio-grade in-game mockups (3x nearest-neighbor) + animated GIF
# ---------------------------------------------------------------------------


def _vanilla_item_placeholder(kind: str) -> Image.Image:
    """Small recognizable 16x16 vanilla stand-in for shop/preview items."""
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    d = ImageDraw.Draw(im)
    if kind == "diamond":
        d.polygon([(4, 3), (11, 3), (15, 7), (8, 14), (1, 7)], fill=rgba("#155E75"))
        d.polygon([(4, 4), (11, 4), (14, 7), (2, 7)], fill=rgba("#67E8F9"))
        d.polygon([(2, 7), (8, 14), (14, 7)], fill=rgba("#22D3EE"))
        d.line((5, 4, 7, 4), fill=ICE)
    elif kind == "gold":
        chamfer = [(3, 6), (11, 4), (14, 9), (6, 12)]
        d.polygon(chamfer, fill=rgba("#B45309"))
        d.polygon([(3, 5), (11, 3), (14, 8), (6, 11)], fill=GOLD)
        d.line((6, 6, 10, 5), fill=rgba("#FEF9C3"))
    elif kind == "iron":
        d.polygon([(3, 6), (11, 4), (14, 9), (6, 12)], fill=SLATE)
        d.polygon([(3, 5), (11, 3), (14, 8), (6, 11)], fill=rgba("#CBD5E1"))
        d.line((6, 6, 10, 5), fill=ICE)
    elif kind == "wheat":
        d.line((7, 14, 7, 4), fill=rgba("#CA8A04"))
        for yy in (4, 6, 8, 10):
            d.line((7, yy + 1, 4, yy - 1), fill=GOLD)
            d.line((8, yy + 1, 11, yy - 1), fill=GOLD)
    elif kind == "beef":
        chamfer_pts = [(4, 4), (11, 3), (14, 8), (10, 13), (3, 11), (2, 6)]
        d.polygon(chamfer_pts, fill=ROSE_DEEP)
        d.polygon([(5, 5), (10, 4), (12, 8), (9, 11), (4, 10)], fill=ROSE)
        d.point((7, 7), fill=rgba("#FECDD3"))
    elif kind == "log":
        d.rectangle((3, 2, 12, 13), fill=rgba("#78350F"))
        d.line((5, 3, 5, 12), fill=rgba("#A16207"))
        d.line((9, 3, 9, 12), fill=rgba("#A16207"))
        d.rectangle((3, 1, 12, 2), fill=rgba("#D6B483"))
        d.rectangle((6, 1, 9, 2), fill=rgba("#A16207"))
    elif kind == "emerald_ore":
        d.rectangle((2, 2, 13, 13), fill=rgba("#64748B"))
        for gx, gy in ((5, 4), (10, 6), (6, 10), (11, 11)):
            d.rectangle((gx, gy, gx + 1, gy + 1), fill=MINT)
    elif kind == "bread":
        d.polygon([(2, 8), (6, 4), (13, 6), (14, 10), (8, 13), (2, 11)], fill=rgba("#B45309"))
        d.polygon([(3, 8), (7, 5), (13, 7), (8, 11)], fill=rgba("#F59E0B"))
    else:
        d.rectangle((4, 4, 11, 11), fill=LILAC)
    return im


def _draw_player_inventory(canvas: Image.Image, ox: int, oy: int, rows: int) -> None:
    d = ImageDraw.Draw(canvas)
    cont_h = 114 + 18 * rows
    # Vanilla generic_54 lower panel geometry: inv slots at 18*rows + 32, hotbar at +58
    split = 17 + 18 * rows
    d.rectangle((ox, oy + split, ox + 175, oy + cont_h - 1), fill=rgba("#161D2E"))
    d.line((ox, oy + split, ox + 175, oy + split), fill=INK)
    d.line((ox, oy + cont_h - 1, ox + 175, oy + cont_h - 1), fill=INK)
    draw_pixel_text_left(canvas, ox + 8, oy + 18 * rows + 24, "INVENTORY", top=rgba("#94A3B8"), bottom=SLATE, outline=INK)
    kinds = ["diamond", "iron", "log", "bread", "gold", None, None, None, None]
    for r in range(4):
        for c in range(9):
            x = ox + 8 + 18 * c
            y = oy + 18 * rows + 32 + 18 * r + (4 if r == 3 else 0)
            d.rectangle((x, y, x + 17, y + 17), fill=WELL_RIM_LO)
            d.line((x, y, x + 17, y), fill=WELL_RIM_HI)
            d.line((x, y, x, y + 17), fill=WELL_RIM_HI)
            if r == 3 and kinds[c]:
                canvas.alpha_composite(_vanilla_item_placeholder(kinds[c]), (x + 1, y + 1))


def _draw_tooltip(canvas: Image.Image, x: int, y: int, title: str, lines: list[str], title_col=SKY) -> None:
    all_lines = [title] + lines
    text_w = max(text_pixel_width(t) for t in all_lines if t)
    w = text_w + 12
    h = 6 + len(all_lines) * 10 + 2
    d = ImageDraw.Draw(canvas)
    x0, y0 = x, y
    d.rectangle((x0 - 1, y0 - 1, x0 + w, y0 + h), fill=OUTLINE)
    d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), fill=rgba("#100018", 250))
    d.line((x0, y0, x0 + w - 1, y0), fill=rgba("#38007F"))
    d.line((x0, y0 + 1, x0 + w - 1, y0 + 1), fill=rgba("#25005B"))
    d.line((x0, y0, x0, y0 + h - 1), fill=rgba("#25005B"))
    d.line((x0 + w - 1, y0, x0 + w - 1, y0 + h - 1), fill=rgba("#25005B"))
    d.line((x0, y0 + h - 1, x0 + w - 1, y0 + h - 1), fill=rgba("#4B00B3"))
    for i, line in enumerate(all_lines):
        if not line:
            continue
        col = title_col if i == 0 else rgba("#B6C2E2")
        draw_pixel_text_left(
            canvas,
            x0 + 6,
            y0 + 5 + i * 10,
            line,
            top=col,
            bottom=col if i == 0 else rgba("#94A3B8"),
            outline=INK,
        )


def _compose_menu_scene(
    spec: GuiSpec,
    frame: int,
    slot_items: dict[tuple[int, int], Image.Image],
    hover: tuple[int, int] | None = None,
    tooltip: tuple | None = None,
    tooltip_mode: str = "above",
) -> Image.Image:
    cont_w = 176
    cont_h = 114 + 18 * spec.rows
    pad_x, pad_top, pad_bot = 30, 26, 22
    W = cont_w + pad_x * 2
    H = cont_h + pad_top + pad_bot
    canvas = Image.new("RGBA", (W, H), rgba("#080E1C"))
    bg = ImageDraw.Draw(canvas)
    for y in range(H):
        t = y / max(1, H - 1)
        bg.line((0, y, W - 1, y), fill=rgba("#0B1930") if t < 0.5 else rgba("#070D1A"))
    for bx, by in ((18, 32), (W - 20, 52), (22, H - 40), (W - 16, H - 70), (12, 110)):
        bg.point((bx, by), fill=rgba("#1E3A5F"))
        bg.point((bx + 1, by), fill=rgba("#152C49"))

    ox, oy = pad_x, pad_top
    _draw_player_inventory(canvas, ox, oy, spec.rows)

    gui_img = render_gui_frame(spec, frame=frame)
    canvas.alpha_composite(gui_img, (ox - 3, oy - 5))

    for (c, r), icon in slot_items.items():
        ix, iy = slot_item_origin(c, r)
        px_x, px_y = ox + ix - 3, oy + iy - 5
        canvas.alpha_composite(icon, (px_x, px_y))
        count = STACK_COUNTS.get((c, r)) if spec.key == "shop_section" else None
        if count:
            tw = text_pixel_width(count)
            draw_pixel_text_left(
                canvas,
                px_x + 16 - tw,
                px_y + 16 - 8,
                count,
                top=ICE,
                bottom=ICE,
                outline=None,
                shadow=INK,
            )

    if hover is not None:
        hc, hr = hover
        ix, iy = slot_item_origin(hc, hr)
        hl = Image.new("RGBA", (16, 16), (255, 255, 255, 95))
        canvas.alpha_composite(hl, (ox + ix - 3, oy + iy - 5))
        if tooltip is not None:
            title, lines = tooltip[0], tooltip[1]
            tcol = tooltip[2] if len(tooltip) > 2 else SKY
            tw = max(text_pixel_width(t) for t in [title] + lines if t) + 12
            th = 6 + (1 + len(lines)) * 10 + 2
            if tooltip_mode == "above":
                tx = ox + ix - 3 + 8 - tw // 2
                ty = oy + iy - 5 - th - 4
            else:
                tx = ox + ix - 3 + 22
                ty = oy + iy - 5 - 10
            tx = max(6, min(W - tw - 6, tx))
            ty = max(6, min(H - th - 6, ty))
            _draw_tooltip(canvas, tx, ty, title, lines, title_col=tcol)
    return canvas


def _frame_card(scene: Image.Image, badge: str, subtitle: str, scale: int = 3) -> Image.Image:
    up = scene.resize((scene.width * scale, scene.height * scale), Image.Resampling.NEAREST)
    margin = 18
    head_h = 78
    foot_h = 34
    card = Image.new("RGBA", (up.width + margin * 2, up.height + head_h + foot_h), rgba("#070B16"))
    d = ImageDraw.Draw(card)
    for x in range(card.width):
        t = x / max(1, card.width - 1)
        col = SKY if t < 0.5 else PINK if t > 0.8 else LILAC
        d.line((x, 0, x, 2), fill=col)
        d.line((x, card.height - 3, x, card.height - 1), fill=col)
    d.rectangle((0, 0, 2, card.height - 1), fill=SKY_DEEP)
    d.rectangle((card.width - 3, 0, card.width - 1, card.height - 1), fill=PINK)

    head_w = text_pixel_width(badge) + 4
    head_tmp = Image.new("RGBA", (head_w, 12), TRANSPARENT)
    draw_pixel_text_left(head_tmp, 2, 2, badge, top=ICE, bottom=SKY, outline=INK)
    card.alpha_composite(head_tmp.resize((head_w * 2, 24), Image.Resampling.NEAREST), (margin, 12))

    sub_w = text_pixel_width(subtitle) + 4
    sub_tmp = Image.new("RGBA", (sub_w, 12), TRANSPARENT)
    draw_pixel_text_left(sub_tmp, 2, 2, subtitle, top=rgba("#94A3B8"), bottom=SLATE, outline=INK)
    card.alpha_composite(sub_tmp.resize((sub_w * 2, 24), Image.Resampling.NEAREST), (margin, 48))
    card.alpha_composite(up, (margin, head_h))
    return card


STACK_COUNTS: dict[tuple[int, int], str] = {
    (2, 0): "64", (4, 0): "64", (5, 0): "32", (1, 1): "64", (3, 1): "16",
    (6, 2): "64", (2, 3): "48", (7, 4): "12",
}


def render_previews(layouts: dict[str, GuiSpec]) -> tuple[Path, Path, Path, Path]:
    # --- Main menu mockup ---
    main_spec = layouts["menu_main"]
    main_icons = {
        (4, 0): render_item_logical("profile", 1),
        (1, 2): render_item_logical("compass", 1),
        (4, 2): render_item_logical("shop", 1),
        (7, 2): render_item_logical("crate", 3),
        (2, 4): render_item_logical("rtp", 2),
        (4, 4): render_item_logical("vote", 1),
        (6, 4): render_item_logical("discord", 2),
        (0, 5): render_item_logical("shard", 3),
        (1, 5): render_item_logical("coin", 0),
        (4, 5): render_item_logical("pearl", 2),
        (8, 5): render_item_logical("close", 1),
    }
    # Subtle animated water channel along utility row 4 (row 0 stays clean navy)
    for c in (0, 1, 3, 5, 7, 8):
        main_icons[(c, 4)] = render_item_logical("wave_filler", 2)

    scene_main = _compose_menu_scene(
        main_spec,
        frame=0,
        slot_items=main_icons,
        hover=(4, 2),
    )
    main_path = DIST / "preview-gui-main-menu.png"
    _frame_card(scene_main, "CIPI SMP - NAUTICAL GUI V3.9", "MAIN MENU / 6 ROWS / ANIMATED .MCMETA ITEMS / JAVA + BEDROCK").convert("RGB").save(
        main_path, optimize=True
    )

    # --- Shop mockup (EconomyShopGUI 6 rows) ---
    shop_spec = layouts["shop_section"]
    product_kinds = [
        "diamond", "gold", "iron", "emerald_ore", "log", "wheat", "beef", "bread", "diamond",
        "iron", "gold", "log", "log", "bread", "wheat", "beef", "emerald_ore", "diamond",
        "diamond", "emerald_ore", "gold", "iron", "wheat", "bread", "beef", "log", "diamond",
        "gold", "iron", "log", "bread", "wheat", "beef", "emerald_ore", "diamond", "gold",
        "log", "wheat", "bread", "iron", "gold", "diamond", "emerald_ore", "beef", "log",
    ]
    shop_icons: dict[tuple[int, int], Image.Image] = {}
    for idx, kind in enumerate(product_kinds):
        shop_icons[(idx % 9, idx // 9)] = _vanilla_item_placeholder(kind)
    shop_icons.update({
        (0, 5): render_item_logical("prev", 0),
        (1, 5): render_item_logical("shop", 0),
        (2, 5): render_item_logical("coin", 0),
        (4, 5): render_item_logical("back", 0),
        (6, 5): render_item_logical("close", 0),
        (7, 5): render_item_logical("shop", 2),
        (8, 5): render_item_logical("next", 2),
    })
    scene_shop = _compose_menu_scene(
        shop_spec,
        frame=0,
        slot_items=shop_icons,
        hover=(0, 0),
    )
    shop_path = DIST / "preview-gui-shop.png"
    _frame_card(scene_shop, "ECONOMYSHOPGUI - NAUTICAL RESKIN", "45 PRODUCT WELLS + ANIMATED NAV BAR / EXACT SLOT ALIGNMENT").convert("RGB").save(
        shop_path, optimize=True
    )

    # --- Store mockup (4 rows) with compact tooltip on balance ---
    store_spec = layouts["menu_store"]
    store_icons = {
        (1, 1): render_item_logical("key", 2),
        (4, 1): render_item_logical("pearl", 2),
        (7, 1): render_item_logical("spawner", 2),
        (0, 3): render_item_logical("coin", 0),
        (4, 3): render_item_logical("shard", 2),
        (8, 3): render_item_logical("back", 0),
    }
    scene_store = _compose_menu_scene(
        store_spec,
        frame=0,
        slot_items=store_icons,
        hover=(1, 1),
    )
    store_path = DIST / "preview-gui-store.png"
    _frame_card(scene_store, "CIPI STORE & SUBMENUS - 4 ROWS", "SHOPKEY / RANKS / SHOPSPAWNER / VOTE / DISCORD / WARPS").convert("RGB").save(
        store_path, optimize=True
    )

    # --- Animated GIF (8 frames @ 100ms, matching frametime 2 = 0.8s loop) ---
    gif_frames: list[Image.Image] = []
    gif_key_cycle = {
        (4, 0): "profile", (1, 2): "compass", (4, 2): "shop", (7, 2): "crate",
        (2, 4): "rtp", (4, 4): "vote", (6, 4): "discord", (0, 5): "shard",
        (1, 5): "coin", (4, 5): "pearl", (8, 5): "close",
    }
    for f in range(8):
        icons = {(c, r): render_item_logical(k, f) for (c, r), k in gif_key_cycle.items()}
        for c in (0, 1, 3, 5, 7, 8):
            icons[(c, 4)] = render_item_logical("wave_filler", f)
        sc = _compose_menu_scene(main_spec, frame=f % 4, slot_items=icons)
        # 2x scale keeps GIF compact & smooth while preserving crisp pixels
        up = sc.resize((sc.width * 2, sc.height * 2), Image.Resampling.NEAREST)
        gif_frames.append(up.convert("P", palette=Image.Palette.ADAPTIVE, colors=256))
    gif_path = DIST / "preview-gui-animated.gif"
    gif_frames[0].save(
        gif_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=100,
        loop=0,
        disposal=2,
        optimize=False,
    )
    return main_path, shop_path, store_path, gif_path


def write_docs(layouts: dict[str, GuiSpec]) -> tuple[Path, Path]:
    guide = BUILD / "CARA-PAKAI-GUI.txt"
    guide.write_text(
        """================================================================
 CIPI SMP NAUTICAL ANIMATED GUI v3.9 — GINKO STUDIO STYLE
================================================================
APA YANG ADA DI PAKET INI?
 1. CraftEngine/resources/cipi_gui/
    - 13 desain panel chest pixel-art (1 s/d 6 baris) dengan plaque judul,
      rivet kuningan, kartu kategori, slot well cekung & gelombang laut.
    - 6 desain utama punya 4 frame gelombang/lampu laut (U+F000..F017).
    - Slot 16x16 dicat navy opaque (menutup chest abu-abu vanilla generic_54,
      sama seperti GUI bawaan CE) -> item, jumlah stack & hover tetap di atasnya.
    - 23 ikon GUI custom (16x16 HD 4x = 64x64), 21 di antaranya ANIMASI
      .png.mcmeta 8 frame (0.8 detik loop, interpolate: false -> tajam, no blur).
      Termasuk 'wave_filler': slot kosong berisi animasi riak air laut!
 2. DeluxeMenus/gui_menus/cipi_nautical_menu.yml
    - Demo aman: buka dengan /cipimenu (TIDAK menimpa /menu live kamu).
 3. EconomyShopGUI/cipi-esgui-snippet.yml
    - Title & item-model siap tempel ke config.yml / sections.yml / shops/*.yml.

KENAPA ANIMASI MEMAKAI ITEM .MCMETA?
  Font bitmap Minecraft dijahit ke atlas statis -> .mcmeta di textures/font TIDAK
  beranimasi di Java. Menyalahkan/reopen inventory tiap 0.4 detik bikin hover lore
  kedip & reset kursor. Karena itu animasi utama dipasang di atlas ITEM (.mcmeta)
  + wave_filler: halus, 0 lag, 0 flicker, jalan di Java & Bedrock.
  Frame border _f0.._f3 tetap disediakan jika ingin dipakai per halaman/state.

CARA PASANG (2 MENIT):
 A. Ekstrak isi ZIP ke folder 'plugins/' (CraftEngine/resources/cipi_gui akan
    dibuat baru; TIDAK menimpa cipi_ranks, TAB, LuckPerms, atau Essentials).
 B. Pastikan di plugins/CraftEngine/config.yml:
      resource-pack.cache-resource-files: false
      bedrock.container.pocket-layout: classic
 C. Hapus 'plugins/CraftEngine/cache/mcpacks_default.json' (opsional, disarankan).
 D. Start server -> tunggu 'Done' -> di KONSOL jalankan:
      ce reload all
    Tunggu upload resource pack sukses, lalu jalankan:
      dm reload
 E. Disconnect -> masuk lagi -> Accept pack -> ketik: /cipimenu

BEDROCK / HP:
  Agar panel background muncul juga di Bedrock (bukan hanya ikonnya), pastikan
  CraftEngine Geyser Extension ada di:
      plugins/Geyser-Spigot/extensions/craftengine*.jar
  Tanpa extension itu, Java tetap full panel + animasi; Bedrock tetap rapi karena
  semua ikon memakai base material vanilla yang tematik (bukan paper polos).

CARA MEMAKAI DI MENU LAIN (DeluxeMenus):
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub%'   (4 baris / size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_store%' (4 baris / size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:generic_6%'  (6 baris / size 54)
  Ikon: material: craftengine-cipi_gui:<nama_ikon>
        (contoh: craftengine-cipi_gui:pearl, compass, key, nether, spawner,
         vote, discord, coin, shard, next, prev, back, close, filler, wave_filler)
  PENTING: DeluxeMenus memakai prefix 'craftengine-' (bukan 'craftengine:') dan
  TIDAK membaca tag MiniMessage <shift:...> -> selalu pakai %shift_raw_-11%
  atau karakter raw '\\uf808\\uf802' seperti pada contoh di atas!

DAFTAR UKURAN YANG WAJIB COCOK DENGAN GAMBAR:
  generic_1      -> size 9  (1 baris)
  generic_2      -> size 18 (2 baris)
  confirm        -> size 27 (3 baris)
  generic_3      -> size 27 (3 baris)
  menu_sub       -> size 36 (4 baris)
  menu_store     -> size 36 (4 baris)
  shop_sections_3-> size 27 (3 baris)
  shop_sections  -> size 36 (4 baris)
  generic_4      -> size 36 (4 baris)
  generic_5      -> size 45 (5 baris)
  menu_main      -> size 54 (6 baris)
  shop_section   -> size 54 (6 baris)
  generic_6      -> size 54 (6 baris)
""",
        encoding="utf-8",
    )

    cp_doc = DIST / "gui-codepoints.md"
    rows = [
        "# CipiSMP Nautical GUI v3.9 — Codepoint & Item Reference",
        "",
        "Semua glyph GUI berada di `minecraft:default` font pada **U+F000..U+F01E**,",
        "`ascent: 18`, `height: 32 + 18*rows`, offset **`<shift:-11>`** (`\\uf808\\uf802`).",
        "Tidak bentrok dengan rank `E700..E720`, CE spacer `E200+`, emoji `E000+`, atau offset `F800+`.",
        "",
        "| Image ID | Char | Rows | Frame | Title (DeluxeMenus / ESGUI) |",
        "|---|---|---:|---:|---|",
    ]
    for img_id, cp in CODEPOINTS.items():
        short = img_id.split(":", 1)[1]
        base_key = re.sub(r"_f[123]$", "", short)
        spec = layouts[base_key]
        fr = 0 if short == base_key else int(short.rsplit("_f", 1)[1])
        rows.append(
            f"| `{img_id}` | `U+{cp:04X}` | {spec.rows} (size {spec.rows*9}) | {fr} | `&f%shift_raw_-11%%image_raw_{img_id}%` |"
        )
    rows += [
        "",
        "## CraftEngine GUI Items (DeluxeMenus: `craftengine-cipi_gui:<id>`)",
        "",
        "| Item ID | Base Material (fallback Bedrock) | Animated |",
        "|---|---|---|",
    ]
    for key in sorted(ITEM_SPECS):
        s = ITEM_SPECS[key]
        rows.append(f"| `cipi_gui:{key}` | `minecraft:{s.base_material}` | {'8 frame .mcmeta' if s.animated else 'static'} |")
    cp_doc.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return guide, cp_doc


def zip_subdir(src: Path, zip_path: Path, strip: Path) -> None:
    entries = []
    for f in sorted(src.rglob("*")):
        if f.is_file():
            entries.append((f, f.relative_to(strip).as_posix()))
    write_deterministic_zip(zip_path, entries)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if BUILD.exists():
        shutil.rmtree(BUILD)
    BUILD.mkdir(parents=True)
    DIST.mkdir(parents=True, exist_ok=True)

    layouts = build_layouts()
    CODEPOINTS.clear()
    CODEPOINTS.update(build_codepoint_table(layouts))

    pack_root = write_craftengine_pack(layouts)
    write_deluxemenus_demo()
    write_esgui_snippet()
    guide, cp_doc = write_docs(layouts)
    main_prev, shop_prev, store_prev, gif_prev = render_previews(layouts)

    full_zip = DIST / "CipiSMP-Nautical-GUI-Pack-v3.9.zip"
    ce_zip = DIST / "CipiSMP-CE-GUI-Only-v3.9.zip"
    zip_subdir(BUILD, full_zip, BUILD)
    zip_subdir(pack_root, ce_zip, pack_root.parent)
    shutil.copyfile(guide, DIST / "CARA-PAKAI-GUI.txt")
    shutil.copyfile(ROOT / "tools" / "apply_cipi_gui.py", DIST / "apply-cipi-gui.py")

    for p in (full_zip, ce_zip, main_prev, shop_prev, store_prev, gif_prev, cp_doc, DIST / "apply-cipi-gui.py"):
        print(f"{p.relative_to(ROOT)}  ({p.stat().st_size:,} bytes)  sha256={sha256(p)[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
