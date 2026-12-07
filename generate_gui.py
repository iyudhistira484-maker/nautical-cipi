#!/usr/bin/env python3
"""Build CipiSMP Nautical Animated GUI Kit v3.9 (Jinno/Ginko studio pixel-art spec).

Outputs:
  dist/CipiSMP-Nautical-GUI-Pack-v3.9.zip   (drop-in ke folder plugins/)
  dist/CipiSMP-CE-GUI-Only-v3.9.zip         (drop-in ke plugins/CraftEngine/resources/)
  dist/preview-gui-main-menu.png            (mockup /cipimenu — Server Selector style)
  dist/preview-gui-crate.png                (mockup /cipicrate — Kraken Crate style)
  dist/preview-gui-shop.png                 (mockup EconomyShopGUI — parchment 45 slots)
  dist/preview-gui-store.png                (mockup /shopkey — 3 illustrated cards)
  dist/preview-gui-animated.gif             (animasi gelembung Kraken + item .mcmeta)
  dist/gui-codepoints.md                    (tabel U+F000..F022 + contoh title)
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
from tools.gui_palette import (
    GOLD,
    ICE,
    INK,
    LILAC,
    MINT,
    PINK,
    ROSE,
    ROSE_DEEP,
    SKY,
    SLATE,
    TRANSPARENT,
    WOOD_DARK,
    WOOD_MID,
    WOOD_OUTLINE,
    rgba,
)
from tools.nautical_gui import (
    ITEM_SPECS,
    GuiSpec,
    build_layouts,
    crop_generic_54,
    draw_pixel_text,
    draw_pixel_text_left,
    render_generic_54,
    render_gui_frame,
    render_item_logical,
    render_item_texture,
    render_survival_inventory,
    slot_item_origin,
    text_pixel_width,
)
from tools.small_text import to_small_caps

BUILD = ROOT / "build" / "cipi-gui-pack"
DIST = ROOT / "dist"
NS = "cipi_gui"
GUI_TEX_REL = "font/gui_v39c"  # bumped per typography rev so client/proxy caches never stick
BASE_CODEPOINT = 0xF000
SHIFT_NEG_11_RAW = "\uf808\uf802"  # CraftEngine <shift:-11> = -8 (\uf808) + -3 (\uf802)

ANIMATED_LAYOUTS = (
    "menu_main",
    "menu_crate",
    "menu_sub",
    "menu_store",
    "shop_sections",
    "shop_section",
    "confirm",
)

CODEPOINTS: dict[str, int] = {}


def make_pack_mcmeta() -> dict:
    return {
        "pack": {
            "pack_format": 97,
            "min_format": 46,
            "max_format": 97,
            "supported_formats": {"min_inclusive": 46, "max_inclusive": 97},
            "description": "CipiSMP Nautical GUI v3.9 (Jinno-style flat pixel art) - Java 1.21.4 s/d 26.3+ & Geyser",
        }
    }


def title_for(image_id: str, papi: bool = False) -> str:
    """DeluxeMenus & EconomyShopGUI parse legacy '&' + PAPI, NOT MiniMessage."""
    if papi:
        return f"&f%shift_raw_-11%%image_raw_{image_id}%"
    return f"&f{SHIFT_NEG_11_RAW}{chr(CODEPOINTS[image_id])}"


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
    mc_container_dir = rp_dir / "assets" / "minecraft" / "textures" / "gui" / "container"
    mc_lang_dir = rp_dir / "assets" / "minecraft" / "lang"
    for d in (cfg_dir, gui_tex_dir, item_tex_dir, mc_container_dir, mc_lang_dir):
        d.mkdir(parents=True, exist_ok=True)

    (rp_dir / "pack.mcmeta").write_text(json.dumps(make_pack_mcmeta(), indent=2) + "\n", encoding="utf-8")

    # Vanilla container reskins (wooden shelf + cyan water player inventory & hotbar).
    # CE BedrockGuiGenerator reads generic_54.png -> Bedrock container_1..6.png!
    render_generic_54().save(mc_container_dir / "generic_54.png", optimize=True)
    render_survival_inventory().save(mc_container_dir / "inventory.png", optimize=True)
    # Single-key lang merge (MC 1.13+): hides gray 'Inventory' caption only.
    lang_json = json.dumps({"container.inventory": ""}, indent=2) + "\n"
    (mc_lang_dir / "en_us.json").write_text(lang_json, encoding="utf-8")
    (mc_lang_dir / "id_id.json").write_text(lang_json, encoding="utf-8")

    last_cp = max(CODEPOINTS.values())
    lines = [
        "# CipiSMP Nautical GUI v3.9 (Jinno/Ginko flat pixel-art spec) — CraftEngine 26.11",
        f"# DIPATENKAN di U+F000..U+{last_cp:04X} (bebas dari rank E700..E720, spacer E200,",
        "# emoji default E000+, dan offset-characters F800..F81D).",
        "#",
        "# Title SIAP PAKAI (DeluxeMenus / EconomyShopGUI — tanpa MiniMessage):",
        "#   &f%shift_raw_-11%%image_raw_cipi_gui:menu_main%",
        "#   &f%shift_raw_-11%%image_raw_cipi_gui:menu_crate%",
        "# Versi MiniMessage (untuk plugin berbasis Adventure):",
        "#   <white><shift:-11><image:cipi_gui:menu_main>",
        "#",
        "# bedrock.ui_image: true + generic_54.png override -> panel atas & inventory",
        "# air cyan tampil di Java & Bedrock (pocket-layout: classic + CE Geyser ext).",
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
        small_lore = [to_small_caps(line) for line in spec.lore]
        lore_yaml = "[" + ", ".join("'" + ("<!i>" + line if line else "").replace("'", "''") + "'" for line in small_lore) + "]"
        model_path = f"{NS}:item/gui/{key}"
        item_lines += [
            f"  {NS}:{key}:",
            f"    template: {NS}:gui_icon",
            "    arguments:",
            f"      material: {spec.base_material}",
            f"      name: \"{to_small_caps(spec.name)}\"", 
            f"      lore: {lore_yaml}",
            f"      hide_tooltip: {'true' if spec.hidden_tooltip else 'false'}",
            f"      model_path: {model_path}",
        ]
    (cfg_dir / "items.yml").write_text("\n".join(tpl_lines + item_lines) + "\n", encoding="utf-8")
    return pack_root


# ---------------------------------------------------------------------------
# DeluxeMenus demos (safe commands: /cipimenu & /cipicrate, never hijack live /menu)
# ---------------------------------------------------------------------------


def _ce_entry(key: str, name: str, lore: list[str], commands: list[str] | None = None, prio: int = 3) -> dict:
    entry: dict = {
        "material": f"craftengine-{NS}:{key}",
        "display_name": to_small_caps(name),
        "lore": [to_small_caps(line) for line in lore],
        "priority": prio,
    }
    if commands:
        entry["left_click_commands"] = commands
    return entry


def _overlay_entry(slots: list[int], commands: list[str], prio: int = 2) -> dict:
    """Invisible clickable overlay over background-painted scene art."""
    return {
        "slots": sorted(slots),
        "priority": prio,
        "material": f"craftengine-{NS}:filler",
        "display_name": " ",
        "hide_tooltip": True,
        "left_click_commands": commands,
    }


def write_deluxemenus_demo() -> Path:
    dm_dir = BUILD / "DeluxeMenus" / "gui_menus"
    dm_dir.mkdir(parents=True, exist_ok=True)

    store_slots = {12, 13, 14, 21, 22, 23, 30, 31, 32}
    warps_slots = ({0, 1, 2, 3, 9, 10, 11, 18, 19, 20}) - store_slots
    rtp_slots = ({5, 6, 7, 8, 15, 16, 17, 24, 25, 26}) - store_slots
    vote_slots = {27, 28, 29, 36, 37, 38, 39}
    spawner_slots = {33, 34, 35, 41, 42, 43, 44}
    bar_buttons = {
        45: _ce_entry(
            "profile", "&#334155&lᴘʀᴏꜰɪʟ ᴘᴇʟᴀʏᴀʀ",
            ["&#64748BNama: &#334155%player_name%", "&#64748BRank: %luckperms_prefix%", "&#64748BPing: &#0284C7%player_ping%ms"],
        ),
        47: _ce_entry(
            "coin", "&#D97706&lʙᴀʟᴀɴᴄᴇ",
            ["&#64748BSaldo kamu:", "&#D97706$%vault_eco_balance_formatted%"],
        ),
        49: _ce_entry(
            "shard", "&#7C3AED&lꜱʜᴀʀᴅꜱ",
            ["&#64748BMata uang spesial event & store.", "", "&#D97706▶ Klik untuk cek shards!"],
            ["[player] shards", "[sound] UI_BUTTON_CLICK"],
        ),
        51: _ce_entry(
            "discord", "&#0284C7&lᴅɪꜱᴄᴏʀᴅ",
            ["&#64748BInfo update, event & giveaway.", "", "&#0284C7▶ Klik untuk link!"],
            ["[player] discord", "[sound] UI_BUTTON_CLICK"],
        ),
        53: _ce_entry(
            "close", "&#E11D48&lᴛᴜᴛᴜᴘ",
            ["&#64748BTutup menu utama."],
            ["[close]", "[sound] UI_BUTTON_CLICK"],
        ),
    }

    placed: dict[str, dict] = {
        "card_warps": _overlay_entry(
            sorted(warps_slots),
            ["[player] warps", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_rtp": _overlay_entry(
            sorted(rtp_slots),
            ["[close]", "[player] rtp", "[sound] ENTITY_EXPERIENCE_ORB_PICKUP"],
        ),
        "card_vote": _overlay_entry(
            sorted(vote_slots),
            ["[player] vote", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_spawner": _overlay_entry(
            sorted(spawner_slots),
            ["[player] shopspawner", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_store": _overlay_entry(
            sorted(store_slots),
            ["[player] buy", "[sound] UI_BUTTON_CLICK"],
            prio=3,
        ),
    }
    for slot, entry in bar_buttons.items():
        placed[f"bar_{slot}"] = {"slot": slot, **entry}

    used = set().union(warps_slots, rtp_slots, vote_slots, spawner_slots, store_slots, set(bar_buttons))
    placed["filler_background"] = {
        "slots": [s for s in range(54) if s not in used],
        "priority": 1,
        "material": f"craftengine-{NS}:filler",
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
        "# CipiSMP Nautical GUI v3.9 (Jinno Server-Selector style) — Demo aman (/cipimenu).\n"
        "# TIDAK menimpa /menu live. Keempat kartu ilustrasi + kartu STORE di tengah bisa diklik penuh.\n"
        + yaml.safe_dump(menu, allow_unicode=True, sort_keys=False, width=140),
        encoding="utf-8",
    )
    return out


def write_deluxemenus_crate_demo() -> Path:
    dm_dir = BUILD / "DeluxeMenus" / "gui_menus"
    dm_dir.mkdir(parents=True, exist_ok=True)
    buttons = {
        11: _ce_entry(
            "key", "&#D97706&lʙᴇʟɪ ᴋᴜɴᴄɪ ᴄʀᴀᴛᴇ",
            ["&#94A3B8Beli kunci Nautical untuk membuka peti.", "", "&#FDE047▶ Klik untuk membeli!"],
            ["[player] shopkey", "[sound] UI_BUTTON_CLICK"],
        ),
        13: _ce_entry(
            "crate", "&#FDE047&lᴋʀᴀᴋᴇɴ ᴄʀᴀᴛᴇ",
            ["&#94A3B8Peti harta laut dalam berisi rank,", "&#94A3B8shards, coin & perk langka.", "", "&#FDE047▶ Klik atau tekan OPEN!"],
            ["[player] crates", "[sound] BLOCK_CHEST_OPEN"],
        ),
        15: _ce_entry(
            "pearl", "&#F472B6&lᴄɪᴘɪ ꜱᴛᴏʀᴇ",
            ["&#94A3B8Dapatkan rank & key bundle.", "", "&#FDE047▶ Klik untuk membuka store!"],
            ["[player] buy", "[sound] UI_BUTTON_CLICK"],
        ),
        19: _ce_entry(
            "back", "&#FDE047&lᴋᴇᴍʙᴀʟɪ",
            ["&#94A3B8Kembali ke menu utama."],
            ["[player] cipimenu", "[sound] UI_BUTTON_CLICK"],
        ),
        25: _ce_entry(
            "close", "&#FB7185&lᴛᴜᴛᴜᴘ",
            ["&#94A3B8Tutup menu crate."],
            ["[close]", "[sound] UI_BUTTON_CLICK"],
        ),
    }
    placed = {f"btn_{slot}": {"slot": slot, **entry} for slot, entry in buttons.items()}
    placed["open_button"] = _overlay_entry([22], ["[player] crates", "[sound] BLOCK_CHEST_OPEN"], prio=3)
    used = set(buttons) | {22}
    placed["filler_background"] = {
        "slots": [s for s in range(27) if s not in used],
        "priority": 1,
        "material": f"craftengine-{NS}:filler",
        "display_name": " ",
        "hide_tooltip": True,
    }
    menu = {
        "menu_title": title_for(f"{NS}:menu_crate"),
        "open_command": ["cipicrate"],
        "size": 27,
        "items": placed,
    }
    out = dm_dir / "cipi_nautical_crate.yml"
    out.write_text(
        "# CipiSMP Nautical GUI v3.9 (Jinno Kraken-Crate style) — Demo aman (/cipicrate).\n"
        "# Tombol ungu OPEN di slot 22 memakai filler transparan yang bisa diklik.\n"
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
            "2) sections.yml -> setiap section 'title': pakai shop_sections (size=36) / shop_sections_3 (size=27).",
            "3) shops/*.yml -> 'title': pakai shop_section (size=54: 45 slot produk krem + bar nav kayu di baris 6).",
            "4) Tombol nav default ESGUI: letakkan prev=45, info=47, back=49, close=51, next=53 agar pas dengan bingkai tombol.",
            "5) Ikon nav memakai item-model: cipi_gui:item/gui/<nama> pada base material vanilla yang sama.",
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
# Pixel-exact in-game mockups (uses the REAL generic_54.png from the pack!)
# ---------------------------------------------------------------------------


def _vanilla_item_placeholder(kind: str) -> Image.Image:
    im = Image.new("RGBA", (16, 16), TRANSPARENT)
    d = ImageDraw.Draw(im)
    if kind == "diamond":
        d.polygon([(4, 3), (11, 3), (15, 7), (8, 14), (1, 7)], fill=rgba("#155E75"))
        d.polygon([(4, 4), (11, 4), (14, 7), (2, 7)], fill=rgba("#67E8F9"))
        d.polygon([(2, 7), (8, 14), (14, 7)], fill=rgba("#22D3EE"))
        d.line((5, 4, 7, 4), fill=ICE)
    elif kind == "gold":
        d.polygon([(3, 6), (11, 4), (14, 9), (6, 12)], fill=rgba("#B45309"))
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
        d.polygon([(4, 4), (11, 3), (14, 8), (10, 13), (3, 11), (2, 6)], fill=ROSE_DEEP)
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


HOTBAR_KINDS = ("diamond", "iron", "log", "bread", "gold")


def _compose_menu_scene(
    spec: GuiSpec,
    frame: int,
    slot_items: dict[tuple[int, int], Image.Image],
    gen54: Image.Image,
    hover: tuple[int, int] | None = None,
    hotbar_frame: int | None = None,
) -> Image.Image:
    cont = crop_generic_54(gen54, spec.rows)
    pad_x, pad_top, pad_bot = 26, 22, 18
    W = 176 + pad_x * 2
    H = cont.height + pad_top + pad_bot
    canvas = Image.new("RGBA", (W, H), rgba("#122036"))
    # Subtle underwater backdrop bands (flat, not noisy)
    bg = ImageDraw.Draw(canvas)
    bg.rectangle((0, 0, W - 1, H // 2), fill=rgba("#152742"))
    ox, oy = pad_x, pad_top
    canvas.alpha_composite(cont, (ox, oy))
    canvas.alpha_composite(render_gui_frame(spec, frame=frame), (ox - 3, oy - 5))

    # Player hotbar sample items at exact container coords (8+18c, 18*rows + 90)
    hf = frame if hotbar_frame is not None else 0
    for c, kind in enumerate(HOTBAR_KINDS):
        canvas.alpha_composite(_vanilla_item_placeholder(kind), (ox + 8 + 18 * c, oy + 18 * spec.rows + 90))
    if hotbar_frame is not None:
        canvas.alpha_composite(render_item_logical("compass", hf), (ox + 8 + 18 * 6, oy + 18 * spec.rows + 90))
        canvas.alpha_composite(render_item_logical("key", hf), (ox + 8 + 18 * 7, oy + 18 * spec.rows + 90))

    for (c, r), icon in slot_items.items():
        ix, iy = slot_item_origin(c, r)
        px_x, px_y = ox + ix - 3, oy + iy - 5
        canvas.alpha_composite(icon, (px_x, px_y))
        count = STACK_COUNTS.get((c, r)) if spec.key == "shop_section" else None
        if count:
            tw = text_pixel_width(count)
            draw_pixel_text_left(
                canvas, px_x + 15 - tw, px_y + 16 - 6, count,
                top=ICE, bottom=None, outline=None, shadow=INK,
            )
    if hover is not None:
        hc, hr = hover
        ix, iy = slot_item_origin(hc, hr)
        hl = Image.new("RGBA", (16, 16), (255, 255, 255, 80))
        canvas.alpha_composite(hl, (ox + ix - 3, oy + iy - 5))
    return canvas


def _frame_card(scene: Image.Image, badge: str, subtitle: str, scale: int = 3) -> Image.Image:
    """Clean studio presentation frame (flat borders, zero neon gradient clutter)."""
    up = scene.resize((scene.width * scale, scene.height * scale), Image.Resampling.NEAREST)
    margin = 16
    head_h = 74
    card = Image.new("RGBA", (up.width + margin * 2, up.height + head_h + margin), rgba("#0B1322"))
    d = ImageDraw.Draw(card)
    d.rectangle((0, 0, card.width - 1, card.height - 1), outline=rgba("#1E3A5F"))
    # Single restrained sky accent rule under header
    d.line((margin, head_h - 8, margin + 72, head_h - 8), fill=SKY)
    d.line((margin + 73, head_h - 8, margin + 100, head_h - 8), fill=LILAC)

    head_w = text_pixel_width(badge) + 2
    head_tmp = Image.new("RGBA", (head_w, 8), TRANSPARENT)
    draw_pixel_text_left(head_tmp, 0, 1, badge, top=ICE, bottom=None, outline=None, shadow=INK)
    card.alpha_composite(head_tmp.resize((head_w * 3, 24), Image.Resampling.NEAREST), (margin, 10))

    sub_w = text_pixel_width(subtitle) + 2
    sub_scale = 2 if sub_w * 3 > card.width - margin * 2 else 3
    assert sub_w * sub_scale <= card.width - margin * 2, f"Subtitle preview melampaui kartu: {subtitle}"
    sub_tmp = Image.new("RGBA", (sub_w, 8), TRANSPARENT)
    draw_pixel_text_left(sub_tmp, 0, 1, subtitle, top=rgba("#94A3B8"), bottom=None, outline=None, shadow=None)
    card.alpha_composite(
        sub_tmp.resize((sub_w * sub_scale, 8 * sub_scale), Image.Resampling.NEAREST),
        (margin, 44 if sub_scale == 2 else 40),
    )
    card.alpha_composite(up, (margin, head_h))
    return card


STACK_COUNTS: dict[tuple[int, int], str] = {
    (2, 0): "64", (4, 0): "64", (5, 0): "32", (1, 1): "64", (3, 1): "16",
    (6, 2): "64", (2, 3): "48", (7, 4): "12",
}

MAIN_BAR_CYCLE: dict[tuple[int, int], str] = {
    (0, 5): "profile", (2, 5): "coin", (4, 5): "shard", (6, 5): "discord", (8, 5): "close",
}
CRATE_CYCLE: dict[tuple[int, int], str] = {
    (2, 1): "key", (4, 1): "crate", (6, 1): "pearl", (1, 2): "back", (7, 2): "close",
}
STORE_CYCLE: dict[tuple[int, int], str] = {
    (1, 2): "pearl", (4, 2): "key", (7, 2): "spawner", (0, 3): "back", (4, 3): "coin", (8, 3): "close",
}


def render_previews(layouts: dict[str, GuiSpec]) -> tuple[Path, Path, Path, Path, Path]:
    gen54 = render_generic_54()

    # 1. Main menu (/cipimenu) — pure illustrated Server Selector scene
    main_spec = layouts["menu_main"]
    main_icons = {(c, r): render_item_logical(k, 1) for (c, r), k in MAIN_BAR_CYCLE.items()}
    scene_main = _compose_menu_scene(main_spec, frame=0, slot_items=main_icons, gen54=gen54)
    main_path = DIST / "preview-gui-main-menu.png"
    _frame_card(scene_main, "CIPI SMP /CIPIMENU - 6 BARIS", "KARTU ILUSTRASI BISA DIKLIK + INVENTORY AIR CYAN").convert("RGB").save(main_path, optimize=True)

    # 2. Kraken Crate (/cipicrate) — tentacles, suckers, coral & OPEN plaque
    crate_spec = layouts["menu_crate"]
    crate_icons = {(c, r): render_item_logical(k, 2) for (c, r), k in CRATE_CYCLE.items()}
    scene_crate = _compose_menu_scene(crate_spec, frame=0, slot_items=crate_icons, gen54=gen54)
    crate_path = DIST / "preview-gui-crate.png"
    _frame_card(scene_crate, "CIPI SMP /CIPICRATE - 3 BARIS", "TENTAKEL KRAKEN + GELEMBUNG NAIK + TOMBOL OPEN").convert("RGB").save(crate_path, optimize=True)

    # 3. EconomyShopGUI product page (6 rows: 45 cream tiles + wooden nav rail)
    shop_spec = layouts["shop_section"]
    product_kinds = [
        "diamond", "gold", "iron", "emerald_ore", "log", "wheat", "beef", "bread", "diamond",
        "iron", "gold", "log", "log", "bread", "wheat", "beef", "emerald_ore", "diamond",
        "diamond", "emerald_ore", "gold", "iron", "wheat", "bread", "beef", "log", "diamond",
        "gold", "iron", "log", "bread", "wheat", "beef", "emerald_ore", "diamond", "gold",
        "log", "wheat", "bread", "iron", "gold", "diamond", "emerald_ore", "beef", "log",
    ]
    shop_icons: dict[tuple[int, int], Image.Image] = {
        (idx % 9, idx // 9): _vanilla_item_placeholder(kind) for idx, kind in enumerate(product_kinds)
    }
    shop_icons.update({
        (0, 5): render_item_logical("prev", 0),
        (2, 5): render_item_logical("coin", 0),
        (4, 5): render_item_logical("back", 0),
        (6, 5): render_item_logical("close", 1),
        (8, 5): render_item_logical("next", 2),
    })
    scene_shop = _compose_menu_scene(shop_spec, frame=0, slot_items=shop_icons, gen54=gen54)
    shop_path = DIST / "preview-gui-shop.png"
    _frame_card(scene_shop, "ECONOMYSHOPGUI SERVER SHOP - 6 BARIS", "45 SLOT PRODUK PARCHMENT + REL NAVIGASI KAYU").convert("RGB").save(shop_path, optimize=True)

    # 4. Store submenu (4 rows: 3 illustrated cards + buy wells + nav rail)
    store_spec = layouts["menu_store"]
    store_icons = {(c, r): render_item_logical(k, 0 if k == "coin" else 2) for (c, r), k in STORE_CYCLE.items()}
    scene_store = _compose_menu_scene(store_spec, frame=0, slot_items=store_icons, gen54=gen54)
    store_path = DIST / "preview-gui-store.png"
    _frame_card(scene_store, "CIPI STORE & SUBMENUS - 4 BARIS", "RANKS / KEYS / SPAWNER + SLOT BELI BERBINGKAI").convert("RGB").save(store_path, optimize=True)

    # 5. Animated GIF — Kraken Crate (8 frames @ 100ms: bubbles rise 2px/frame + .mcmeta items)
    gif_frames: list[Image.Image] = []
    for f in range(8):
        icons = {(c, r): render_item_logical(k, f) for (c, r), k in CRATE_CYCLE.items()}
        sc = _compose_menu_scene(crate_spec, frame=f % 4, slot_items=icons, gen54=gen54, hotbar_frame=f)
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
    return main_path, crate_path, shop_path, store_path, gif_path


def write_docs(layouts: dict[str, GuiSpec]) -> tuple[Path, Path]:
    last_cp = max(CODEPOINTS.values())
    guide = BUILD / "CARA-PAKAI-GUI.txt"
    guide.write_text(
        f"""================================================================
 CIPI SMP NAUTICAL GUI v3.9 — JINNO / GINKO STUDIO PIXEL-ART SPEC
================================================================
DESAIN BARU (FLAT PIXEL ART, TANPA GRADASI / NEON BERANTAKAN):
 1. Panel Scroll Kayu + Parchment (gaya Server Selector & Island Missions):
    - Papan nama kayu cokelat dengan FULL SMALL FONT 5x5 putih + drop-shadow 1px.
    - Semua teks PNG (plaque judul, label kartu, tombol OPEN) memakai font 5x5 seragam.
    - Rol parchment krem dengan bola finial emas di kiri & kanan.
    - Tiang kayu hangat sejajar presisi dengan tiang inventory di bawahnya.
    - Grid slot parchment krem berlapis (Island Missions) — item sangat kontras.
 2. Panel Kraken Crate ('menu_crate', size 27):
    - Interior plum gelap dibingkai 4 lengan tentakel lilac dengan sucker pink,
      rumput laut hijau, karang tabung biru, tombol ungu 'OPEN' (bisa diklik),
      dan gelembung yang NAIK 2px setiap fase (_f0.._f3).
 3. Reskin Inventory Pemain & Hotbar ASLI (Java + Bedrock):
    - assets/minecraft/textures/gui/container/generic_54.png
    - assets/minecraft/textures/gui/container/inventory.png  (inventory tombol E)
    - assets/minecraft/lang/en_us.json & id_id.json ('container.inventory': '')
      -> menghilangkan tulisan abu-abu 'Inventory' bawaan tanpa menimpa terjemahan lain.
    - Rak kayu pemisah + grid inventory 9x3 kaca air cyan + tray hotbar cyan.
    - CraftEngine BedrockGuiGenerator otomatis memakai generic_54.png ini untuk
      membuat container_1..6.png di Bedrock/HP!
 4. 14 layout (35 glyph U+F000..U+{last_cp:04X}) + 23 ikon CraftEngine (64x64 HD 4x):
    - 21 ikon ANIMASI .png.mcmeta 8 frame (0.8 detik loop, interpolate: false).
    - Semua ikon memakai outline 1px tegas & ramp warna datar 3-nada (alpha 0/255).
    - FULL SMALL-CAPS di SEMUA display_name & lore item (CraftEngine + demo DM):
      contoh: '&#F472B6&lᴄɪᴘɪ ꜱᴛᴏʀᴇ' / '&#94A3B8ᴋʟɪᴋ ᴜɴᴛᴜᴋ ᴍᴇᴍʙᴜᴋᴀ!'.
      Kode warna (&#RRGGBB/&l) & placeholder %vault_...% otomatis dilindungi.
    - apply-cipi-gui.py juga mengubah nama/lore tombol live ke full small-caps
      secara default (tambahkan --keep-case bila ingin kapitalisasi asli).

CARA PASANG (2 MENIT):
 A. Ekstrak isi ZIP ke folder 'plugins/' (membuat CraftEngine/resources/cipi_gui/;
    TIDAK menimpa cipi_ranks, TAB, LuckPerms, Essentials, atau config DM/ESGUI live).
 B. Pastikan di plugins/CraftEngine/config.yml:
      resource-pack.cache-resource-files: false
      bedrock.container.pocket-layout: classic
 C. Hapus 'plugins/CraftEngine/cache/mcpacks_default.json' agar pack lama tidak nyangkut.
 D. Di KONSOL server jalankan:
      ce reload all
      dm reload
 E. Rejoin -> Accept resource pack -> coba:
      /cipimenu   (menu utama 6 baris: Warps, RTP, Vote, Spawner, Store tengah)
      /cipicrate  (menu Kraken Crate 3 baris dengan tombol OPEN)

CATATAN OVERRIDE VANILLA:
  Karena generic_54.png & inventory.png ikut di-reskin, chest biasa di dunia &
  inventory pemain (tombol E) juga otomatis tampil Nautical kayu + air cyan.
  Jika suatu saat kamu TIDAK ingin chest vanilla berubah, cukup hapus folder:
    CraftEngine/resources/cipi_gui/resourcepack/assets/minecraft/
  (panel custom DeluxeMenus/ESGUI lewat title glyph tetap berfungsi).

BEDROCK / HP:
  Pastikan CraftEngine Geyser Extension ada di:
      plugins/Geyser-Spigot/extensions/craftengine*.jar
  dan 'pocket-layout: classic' aktif (sudah aktif di config v148 CipiSMP).

CARA MEMAKAI DI DELUXEMENUS LAIN:
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub%'   (size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_store%' (size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate%' (size 27)
  Ikon: material: craftengine-cipi_gui:<nama_ikon>
  PENTING: DeluxeMenus memakai prefix 'craftengine-' (bukan 'craftengine:') dan
  TIDAK membaca MiniMessage <shift:...> -> selalu pakai %shift_raw_-11%.

ECONOMYSHOPGUI (lihat EconomyShopGUI/cipi-esgui-snippet.yml):
  sections size 27 -> shop_sections_3
  sections size 36 -> shop_sections
  halaman shop size 54 -> shop_section (45 produk baris 0..4, nav baris 5:
    prev=45, info=47, back=49, close=51, next=53 agar pas di bingkai tombol).

DAFTAR UKURAN:
  generic_1       -> size 9  (1 baris)
  generic_2       -> size 18 (2 baris)
  confirm         -> size 27 (3 baris)
  menu_crate      -> size 27 (3 baris, Kraken)
  shop_sections_3 -> size 27 (3 baris)
  generic_3       -> size 27 (3 baris)
  menu_sub        -> size 36 (4 baris)
  menu_store      -> size 36 (4 baris)
  shop_sections   -> size 36 (4 baris)
  generic_4       -> size 36 (4 baris)
  generic_5       -> size 45 (5 baris)
  menu_main       -> size 54 (6 baris)
  shop_section    -> size 54 (6 baris)
  generic_6       -> size 54 (6 baris)
""",
        encoding="utf-8",
    )

    cp_doc = DIST / "gui-codepoints.md"
    rows = [
        "# CipiSMP Nautical GUI v3.9 (Jinno-style) — Codepoint & Item Reference",
        "",
        f"Semua glyph GUI berada di `minecraft:default` font pada **U+F000..U+{last_cp:04X}** ({len(CODEPOINTS)} glyph, 14 layout),",
        "`ascent: 18`, `height: 32 + 18*rows`, offset **`<shift:-11>`** (`\\uf808\\uf802`).",
        "Tekstur di `cipi_gui:font/gui_v39c/`. Inventory bawah & hotbar berasal dari override",
        "`assets/minecraft/textures/gui/container/generic_54.png` (Java + CE BedrockGuiGenerator).",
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
    entries = [(f, f.relative_to(strip).as_posix()) for f in sorted(src.rglob("*")) if f.is_file()]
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
    write_deluxemenus_crate_demo()
    write_esgui_snippet()
    guide, cp_doc = write_docs(layouts)
    previews = render_previews(layouts)

    full_zip = DIST / "CipiSMP-Nautical-GUI-Pack-v3.9.zip"
    ce_zip = DIST / "CipiSMP-CE-GUI-Only-v3.9.zip"
    zip_subdir(BUILD, full_zip, BUILD)
    zip_subdir(pack_root, ce_zip, pack_root.parent)
    shutil.copyfile(guide, DIST / "CARA-PAKAI-GUI.txt")
    shutil.copyfile(ROOT / "tools" / "apply_cipi_gui.py", DIST / "apply-cipi-gui.py")

    for p in (full_zip, ce_zip, *previews, cp_doc, DIST / "apply-cipi-gui.py"):
        print(f"{p.relative_to(ROOT)}  ({p.stat().st_size:,} bytes)  sha256={sha256(p)[:16]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
