#!/usr/bin/env python3
"""Build CipiSMP Nautical Animated GUI & RPG HUD Kit v4.0 (original Nautical-Medieval spec).

Outputs:
  dist/CipiSMP-Nautical-GUI-Pack-v3.9.zip   (CE pack + Live-Patched DM/ESGUI/AuraSkills + patcher)
  dist/CipiSMP-CE-GUI-Only-v3.9.zip         (drop-in ke plugins/CraftEngine/resources/)
  dist/CipiSMP-Live-Configs-Patched-v3.9.zip(DM + ESGUI + AuraSkills non-destructive patch)
  dist/CipiSMP-Full-Plugins-Unarchive-v3.9.zip (root == plugins/: GUI v4.0 + Ranks v3.8 + AuraSkills)
  dist/CipiSMP-BetterHud-Addon-v4.0.zip     (OPSIONAL Tier-B HUD: Captain Card + Harbor Watch)
  dist/preview-gui-{main-menu,crate,shop,store,guide,missions,warps,auraskills,icons}.png/.gif
  dist/preview-hud-captain.png              (mockup HUD RPG dua tingkat + hotbar Tier-A)
  dist/gui-codepoints.md                    (tabel U+F000.. + contoh title & base material)
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw

from generate import ROOT, write_deterministic_zip
from tools.gui_palette import (
    GOLD,
    GOLD_HI,
    ICE,
    INK,
    LILAC,
    MINT,
    PARCH_GRID,
    PARCH_HI,
    PARCH_SHADE,
    PARCH_SLOT,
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
from tools.hud_v4 import (
    VANILLA_HUD_REL,
    render_hud_preview,
    render_vanilla_hud_sprites,
    write_betterhud_addon,
)
from tools.nautical_gui import (
    ITEM_SPECS,
    GuiSpec,
    build_layouts,
    crop_generic_54,
    draw_pixel_text,
    draw_pixel_text_left,
    render_crafting_table,
    render_furnace_container,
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
GUI_TEX_REL = "font/gui_v39e"  # bumped per rev so client/proxy caches never stick (v4.0 = v39e)
BASE_CODEPOINT = 0xF000
# CraftEngine v148 offset-characters: -1..-16 -> U+F800..U+F80F, so U+F80A = index 10 = EXACT -11.
# (Previous "\uf808\uf802" was -9 + -3 = -12, a 1px horizontal shift bug.)
SHIFT_NEG_11_RAW = "\uf80a"

# Keep menu_main (F000) & menu_crate (F004) first for stable demo titles.
ANIMATED_LAYOUTS = (
    "menu_main",
    "menu_crate",
    "menu_sub",
    "menu_store",
    "shop_sections",
    "shop_section",
    "confirm",
    # v4.0 Merchant Harbor / bespoke panels (4-frame pennants, brass studs & scene loops)
    "shop_sections_3",
    "shop_category_3",
    "shop_category_4",
    "sellgui",
    "menu_warps",
    "menu_rtp",
    "menu_shopkey",
    "menu_shopneth",
    "menu_shopspawner",
    "aura_skills",
    "aura_stats",
    "aura_progression",
    "aura_abilities",
    "aura_sources",
    "aura_stat_info",
)

CODEPOINTS: dict[str, int] = {}


def make_pack_mcmeta() -> dict:
    return {
        "pack": {
            "pack_format": 97,
            "min_format": 46,
            "max_format": 97,
            "supported_formats": {"min_inclusive": 46, "max_inclusive": 97},
            "description": "CipiSMP Nautical GUI v4.0 (Merchant Harbor + AuraSkills + RPG HUD) - Java 1.21.4 s/d 26.3+ & Geyser",
        }
    }


def title_for(image_id: str, papi: bool = False) -> str:
    """DeluxeMenus & EconomyShopGUI parse legacy '&' + PAPI, NOT MiniMessage."""
    if papi:
        return f"&f%shift_raw_-11%%image_raw_{image_id}%"
    if not CODEPOINTS:
        from tools.nautical_gui import build_layouts as _bl

        CODEPOINTS.update(build_codepoint_table(_bl()))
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
    render_crafting_table().save(mc_container_dir / "crafting_table.png", optimize=True)
    for furn in ("furnace", "blast_furnace", "smoker"):
        render_furnace_container(furn).save(mc_container_dir / f"{furn}.png", optimize=True)
    # v4.0 Tier-A RPG HUD: exact-size vanilla hotbar/selector/XP/heart/food/armor/air sprites.
    hud_dir = rp_dir / VANILLA_HUD_REL
    for rel, sprite in render_vanilla_hud_sprites().items():
        hp = hud_dir / rel
        hp.parent.mkdir(parents=True, exist_ok=True)
        sprite.save(hp, optimize=True)
    # Single-key lang merge (MC 1.13+): hides gray 'Inventory' caption only.
    lang_json = json.dumps({"container.inventory": ""}, indent=2) + "\n"
    (mc_lang_dir / "en_us.json").write_text(lang_json, encoding="utf-8")
    (mc_lang_dir / "id_id.json").write_text(lang_json, encoding="utf-8")

    last_cp = max(CODEPOINTS.values())
    lines = [
        "# CipiSMP Nautical GUI v4.0 (Merchant Harbor / Scroll / Kraken / AuraSkills) — CraftEngine 26.11",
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
# DeluxeMenus hub (/menu, /cipimenu, /menum) & Kraken Crate (/cipicrate) wired to live menus
# ---------------------------------------------------------------------------


def _dm_icon_fields(key: str) -> dict:
    """DeluxeMenus 1.14.1 native item_model + non-AIR vanilla base material.

    DM 1.14.1-Release has no active 'craftengine-' prefix hook (and loads before CE items),
    so 'material: craftengine-...' is rejected as invalid. Native 'item_model:' calls
    ItemMeta#setItemModel (no NMS) and resolves assets/cipi_gui/items/<key>.json generated by CE.
    """
    base = ITEM_SPECS[key].base_material.upper() if key in ITEM_SPECS else "PAPER"
    return {"material": base, "item_model": f"{NS}:{key}"}


def _ce_entry(key: str, name: str, lore: list[str], commands: list[str] | None = None, prio: int = 3) -> dict:
    entry: dict = {
        **_dm_icon_fields(key),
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
        **_dm_icon_fields("filler"),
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
            ["&#64748BNama: &#334155%player_name%", "&#64748BRank: %luckperms_prefix%", "&#64748BPing: &#0284C7%player_ping%ms", "", "&#D97706▶ Klik untuk statistik!"],
            ["[openmenu] stats", "[sound] UI_BUTTON_CLICK"],
        ),
        47: _ce_entry(
            "coin", "&#D97706&lʙᴀʟᴀɴᴄᴇ",
            ["&#64748BSaldo kamu:", "&#D97706$%vault_eco_balance_formatted%", "", "&#D97706▶ Klik untuk buka /shop!"],
            ["[player] shop", "[sound] UI_BUTTON_CLICK"],
        ),
        48: _ce_entry(
            "skill", "&#C084FC&lᴀᴜʀᴀ ꜱᴋɪʟʟꜱ",
            ["&#64748BPower: &#FDE047%auraskills_power%", "&#64748BMana: &#38BDF8%auraskills_mana_int%/%auraskills_mana_max_int%", "", "&#D97706▶ Klik untuk buka /skills!"],
            ["[player] skills", "[sound] UI_BUTTON_CLICK"],
        ),
        49: _ce_entry(
            "shard", "&#7C3AED&lꜱʜᴀʀᴅꜱ",
            ["&#64748BMata uang spesial event & store.", "", "&#D97706▶ Klik untuk cek shards!"],
            ["[player] shards", "[sound] UI_BUTTON_CLICK"],
        ),
        50: _ce_entry(
            "crate", "&#D97706&lᴄɪᴘɪ ᴄʀᴀᴛᴇꜱ",
            ["&#64748BCek kunci & teleport ke area crate.", "", "&#FDE047▶ Klik untuk buka /cipicrate!"],
            ["[openmenu] cipicrate", "[sound] UI_BUTTON_CLICK"],
        ),
        51: _ce_entry(
            "discord", "&#0284C7&lᴅɪꜱᴄᴏʀᴅ",
            ["&#64748BInfo update, event & giveaway.", "", "&#0284C7▶ Klik untuk link!"],
            ["[openmenu] socials", "[sound] UI_BUTTON_CLICK"],
        ),
        53: _ce_entry(
            "close", "&#E11D48&lᴛᴜᴛᴜᴘ",
            ["&#64748BTutup menu utama."],
            ["[close]", "[sound] UI_BUTTON_CLICK"],
        ),
    }

    # [openmenu] <id> calls DeluxeMenus directly (no BetterRTP '/rtp' command alias ambiguity!)
    placed: dict[str, dict] = {
        "card_warps": _overlay_entry(
            sorted(warps_slots),
            ["[openmenu] warps", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_rtp": _overlay_entry(
            sorted(rtp_slots),
            ["[openmenu] rtp", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_vote": _overlay_entry(
            sorted(vote_slots),
            ["[openmenu] vote", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_spawner": _overlay_entry(
            sorted(spawner_slots),
            ["[openmenu] shopspawner", "[sound] UI_BUTTON_CLICK"],
        ),
        "card_store": _overlay_entry(
            sorted(store_slots),
            ["[openmenu] socials", "[sound] UI_BUTTON_CLICK"],
            prio=3,
        ),
    }
    for slot, entry in bar_buttons.items():
        placed[f"bar_{slot}"] = {"slot": slot, **entry}

    # Vertical gaps between left/right cards, directly above (4) & below (40) the STORE card
    placed["nav_guide"] = {
        "slot": 4,
        **_ce_entry(
            "book", "&#D97706&lᴘᴀɴᴅᴜᴀɴ ꜱᴇʀᴠᴇʀ",
            ["&#64748BAh, rules, rtp, warps & shop", "&#64748Bdalam satu panduan.", "", "&#D97706▶ Klik untuk buka /guide!"],
            ["[openmenu] guide", "[sound] UI_BUTTON_CLICK"],
        ),
    }
    placed["nav_settings"] = {
        "slot": 40,
        **_ce_entry(
            "settings", "&#0284C7&lᴘᴇɴɢᴀᴛᴜʀᴀɴ",
            ["&#64748BAtur preferensi akunmu.", "", "&#0284C7▶ Klik untuk buka /settings!"],
            ["[openmenu] settings", "[sound] UI_BUTTON_CLICK"],
        ),
    }

    used = set().union(warps_slots, rtp_slots, vote_slots, spawner_slots, store_slots, set(bar_buttons), {4, 40})
    placed["filler_background"] = {
        "slots": [s for s in range(54) if s not in used],
        "priority": 1,
        **_dm_icon_fields("filler"),
        "display_name": " ",
        "hide_tooltip": True,
    }

    menu = {
        "menu_title": title_for(f"{NS}:menu_main"),
        "pocket-layout": "classic",
        # Readable PAPI equivalent: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_main%'
        # MOTD live menyuruh 'Ketik /menu untuk mulai!'; tidak ada menu DM live lain yang memakai /menu.
        # DeluxeMenus otomatis melewati alias yang sudah didaftarkan plugin lain (pakai --no-menu-alias bila perlu).
        "open_command": ["cipimenu", "menum", "menu"],
        "register_command": True,
        "size": 54,
        "update_interval": 20,
        "items": placed,
    }
    out = dm_dir / "cipi_nautical_menu.yml"
    out.write_text(
        "# CipiSMP Nautical GUI v4.0 (Nautical Server-Selector style) — Hub utama (/menu, /cipimenu, /menum).\n"
        "# 5 kartu ilustrasi + GUIDE (slot 4) + SETTINGS (slot 40) + rel navigasi bawah terhubung ke menu live.\n"
        + yaml.safe_dump(menu, allow_unicode=True, sort_keys=False, width=140),
        encoding="utf-8",
    )
    return out


# v4.0 explicit request: pressing WARP (slots 18-19) OR the center Kraken crate (slot 13)
# closes the menu and teleports straight to 'warp crates' (NOT '/crates' selector).
CRATE_WARP_COMMANDS = ["[close]", "[player] warp crates", "[sound] ENTITY_ENDERMAN_TELEPORT"]


def write_deluxemenus_crate_demo() -> Path:
    dm_dir = BUILD / "DeluxeMenus" / "gui_menus"
    dm_dir.mkdir(parents=True, exist_ok=True)
    buttons = {
        11: _ce_entry(
            "key", "&#D97706&lᴋᴜɴᴄɪ & ʙᴇʟɪ ᴋᴇʏ",
            [
                "&#94A3B8Common: &#FDE047%excellentcrates_key_balance_common%",
                "&#94A3B8Crimson: &#FB7185%excellentcrates_key_balance_crimson%",
                "&#94A3B8Gold: &#FDE047%excellentcrates_key_balance_gold%",
                "&#94A3B8Prime: &#67E8F9%excellentcrates_key_balance_prime%",
                "&#94A3B8Amethyst: &#C084FC%excellentcrates_key_balance_amethyst%",
                "",
                "&#FDE047▶ Klik untuk beli kunci di /shopkey!",
            ],
            ["[openmenu] shopkey", "[sound] UI_BUTTON_CLICK"],
        ),
        13: _ce_entry(
            "crate", "&#FDE047&lᴀʀᴇᴀ ᴋʀᴀᴋᴇɴ ᴄʀᴀᴛᴇ",
            [
                "&#94A3B8Peti harta laut dalam: set, totem,",
                "&#94A3B8coin & perk langka ExcellentCrates.",
                "",
                "&#67E8F9▶ Teleport otomatis ke warp crates!",
            ],
            list(CRATE_WARP_COMMANDS),
        ),
        15: _ce_entry(
            "pearl", "&#F472B6&lᴄɪᴘɪ ꜱᴛᴏʀᴇ",
            ["&#94A3B8Dapatkan rank & key bundle di", "&#94A3B8store.cipismp.my.id.", "", "&#FDE047▶ Klik untuk membuka store!"],
            ["[openmenu] socials", "[sound] UI_BUTTON_CLICK"],
        ),
        24: _ce_entry(
            "back", "&#67E8F9&lᴋᴇᴍʙᴀʟɪ",
            ["&#94A3B8Kembali ke menu utama /menu."],
            ["[openmenu] cipimenu", "[sound] UI_BUTTON_CLICK"],
        ),
        26: _ce_entry(
            "close", "&#FB7185&lᴛᴜᴛᴜᴘ",
            ["&#94A3B8Tutup menu crate."],
            ["[close]", "[sound] UI_BUTTON_CLICK"],
        ),
    }
    placed = {f"btn_{slot}": {"slot": slot, **entry} for slot, entry in buttons.items()}
    # Painted lilac WARP plaque sits at bottom-left spanning slots 18 & 19 -> auto-teleport warp crates
    placed["open_button"] = _overlay_entry([18, 19], list(CRATE_WARP_COMMANDS), prio=3)
    used = set(buttons) | {18, 19}
    placed["filler_background"] = {
        "slots": [s for s in range(27) if s not in used],
        "priority": 1,
        **_dm_icon_fields("filler"),
        "display_name": " ",
        "hide_tooltip": True,
    }
    menu = {
        "menu_title": title_for(f"{NS}:menu_crate"),
        "pocket-layout": "classic",
        "open_command": ["cipicrate"],
        "register_command": True,
        "size": 27,
        "items": placed,
    }
    out = dm_dir / "cipi_nautical_crate.yml"
    out.write_text(
        "# CipiSMP Nautical GUI v4.0 (Kraken Harbor Crate) — /cipicrate.\n"
        "# Tombol WARP (slot 18-19) & ikon Kraken (slot 13): [close] -> [player] warp crates.\n"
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
            "PENTING ukuran ESGUI: 'gui-rows: N' = N baris KONTEN + 1 baris nav-bar (maks 54 slot).",
            "   gui-rows: 2 -> 27 total (shop_sections_3 / shop_category_3); gui-rows: 3 -> 36 total (shop_sections / shop_category_4).",
            "1) config.yml lama -> main-menu-title / shop-menu-title: pakai nilai 'title_papi' di bawah.",
            "2) sections.yml lama -> setiap section 'title': pakai shop_sections (size=36) / shop_sections_3 (size=27).",
            "3) shops/*.yml -> 'title' (jika ada): pakai shop_section (size=54: 45 slot produk krem + bar nav kayu di baris 6).",
            "4) Live ESGUI v7: title menu utama ada di LanguageFiles/lang-en.yml -> inventory-main-shop-title (main-menu.gui-rows: 3 = 36 slot = shop_sections);",
            "   title kategori ada di sections/<Kategori>.yml -> pages.*.gui-rows: 3 = 27 konten + 9 nav = 36 slot -> shop_category_4.",
            "   Test.yml yang awalnya tanpa gui-rows (page size 18, deco slot 20..27 ditolak) diberi gui-rows: 3 per halaman.",
            "   shops/*.yml v7 TIDAK disuntikkan 'title' baru; harga & slot produk 100% utuh, gui-rows eksplisit tidak diubah.",
            "5) Live shops-nav-bar (slot 1..9 = kolom 0..8 baris bawah): 1=saldo(coin), 3=prev, 5=back, 7=next, 9=info(shop).",
            "6) Filler kaca nav-bar / main-menu.fill-item -> material: AIR (+ enable: false di fill-item).",
            "   JANGAN pakai material: AIR di buy/sell/buy-stacks-screen (NPE TransactionItem di ESGUI 7.3.4):",
            "   entri filler kaca polos tanpa action/type cukup DIHAPUS dari items agar slot kosong alami.",
            "7) Ikon nav: material asli dipertahankan + item-model: cipi_gui:<nama> (ID item CE -> assets/cipi_gui/items/<nama>.json;",
            "   ESGUI Free mengabaikan item-model sehingga tombol tetap berfungsi dengan material vanilla & small-caps).",
            "8) Layar beli/jual/stacks (menu-size: 3 = total 3 baris, slot 0-indexed) -> confirm: 4=stacks/sellall, 9-11=kurang, 13=item, 15-17=tambah, 21-23=back/toggle/confirm.",
        ],
        "title_papi": {
            "main_sections_27": f"&f%shift_raw_-11%%image_raw_{NS}:shop_sections_3%",
            "main_sections_36": f"&f%shift_raw_-11%%image_raw_{NS}:shop_sections%",
            "shop_page_27": f"&f%shift_raw_-11%%image_raw_{NS}:shop_category_3%",
            "shop_page_36": f"&f%shift_raw_-11%%image_raw_{NS}:shop_category_4%",
            "shop_page_54": f"&f%shift_raw_-11%%image_raw_{NS}:shop_section%",
            "confirm_27": f"&f%shift_raw_-11%%image_raw_{NS}:confirm%",
            "sellgui_54": f"&f%shift_raw_-11%%image_raw_{NS}:sellgui%",
        },
        "title_raw": {
            "main_sections_27": title_for(f"{NS}:shop_sections_3"),
            "main_sections_36": title_for(f"{NS}:shop_sections"),
            "shop_page_27": title_for(f"{NS}:shop_category_3"),
            "shop_page_36": title_for(f"{NS}:shop_category_4"),
            "shop_page_54": title_for(f"{NS}:shop_section"),
            "confirm_27": title_for(f"{NS}:confirm"),
            "sellgui_54": title_for(f"{NS}:sellgui"),
        },
        "nav_items_item_model": {
            "previous_page": {"material": "ARROW", "item-model": f"{NS}:prev", "action": "PAGE_BACK", "slot": 3},
            "next_page": {"material": "ARROW", "item-model": f"{NS}:next", "action": "PAGE_NEXT", "slot": 7},
            "back_button": {"material": "SPECTRAL_ARROW", "item-model": f"{NS}:back", "action": "BACK", "slot": 5},
            "close_button": {"material": "BARRIER", "item-model": f"{NS}:close", "action": "BACK"},
            "balance_info": {"material": "SUNFLOWER", "item-model": f"{NS}:coin", "slot": 1},
            "filler": {"material": "AIR", "name": " "},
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
    pad_right = max(pad_x, spec.width - 176 + 6)
    W = pad_x + 176 + pad_right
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
    (4, 0): "book", (4, 4): "settings",
    (0, 5): "profile", (2, 5): "coin", (3, 5): "skill", (4, 5): "shard",
    (5, 5): "crate", (6, 5): "discord", (8, 5): "close",
}
CRATE_CYCLE: dict[tuple[int, int], str] = {
    (2, 1): "key", (4, 1): "crate", (6, 1): "pearl", (6, 2): "back", (8, 2): "close",
}
STORE_CYCLE: dict[tuple[int, int], str] = {
    (1, 2): "pearl", (4, 2): "key", (7, 2): "spawner", (0, 3): "back", (4, 3): "coin", (8, 3): "close",
}

# Vanilla product preview materials (only used for mockup previews, never written to configs)
_PREVIEW_VANILLA: dict[str, str] = {
    "BARREL": "log", "EMERALD": "emerald_ore", "OAK_SIGN": "log", "NETHERITE_SWORD": "iron",
    "SKELETON_SKULL": "iron", "CLOCK": "gold", "RED_DYE": "beef", "BELL": "gold",
    "GRASS_BLOCK": "log", "NETHERRACK": "beef", "END_STONE": "gold", "LIME_CANDLE": "gold",
    "RED_CANDLE": "beef", "GOLD_INGOT": "gold", "DIAMOND": "diamond", "AMETHYST_SHARD": "diamond",
}


def _icons_from_patched_dm(yml_path: Path, frame: int = 0) -> dict[tuple[int, int], Image.Image]:
    """Render preview slot items directly from a patched live DeluxeMenus YAML."""
    doc = yaml.safe_load(yml_path.read_text(encoding="utf-8"))
    out: dict[tuple[int, int], Image.Image] = {}
    for entry in (doc.get("items") or {}).values():
        if not isinstance(entry, dict):
            continue
        mat = str(entry.get("material", ""))
        im = str(entry.get("item_model", ""))
        if im.startswith(f"{NS}:") and im.split(":", 1)[1] in ITEM_SPECS:
            key = im.split(":", 1)[1]
        elif mat.startswith(f"craftengine-{NS}:"):  # legacy v3.9 files only
            key = mat.split(":", 1)[1]
        else:
            key = ""
        if key:
            if key in ("filler", "wave_filler"):
                continue
            icon = render_item_logical(key, frame)
        elif mat.upper() == "AIR":
            continue
        else:
            kind = _PREVIEW_VANILLA.get(mat.upper(), "diamond")
            icon = _vanilla_item_placeholder(kind)
        raw = entry.get("slots", [entry.get("slot", -1)])
        for s in (raw if isinstance(raw, list) else [raw]):
            if isinstance(s, int) and 0 <= s < 54:
                out[(s % 9, s // 9)] = icon
    return out


def render_previews(layouts: dict[str, GuiSpec], live_dir: Path | None = None) -> list[Path]:
    gen54 = render_generic_54()

    # 1. Main menu (/cipimenu) — pure illustrated Server Selector scene
    main_spec = layouts["menu_main"]
    main_icons = {(c, r): render_item_logical(k, 1) for (c, r), k in MAIN_BAR_CYCLE.items()}
    scene_main = _compose_menu_scene(main_spec, frame=0, slot_items=main_icons, gen54=gen54)
    main_path = DIST / "preview-gui-main-menu.png"
    _frame_card(scene_main, "CIPI SMP /CIPIMENU - 6 BARIS", "KARTU ILUSTRASI + KARANG SAMPING + AIR CYAN").convert("RGB").save(main_path, optimize=True)

    # 2. Kraken Crate (/cipicrate) — tentacles, suckers, coral & WARP plaque (-> warp crates)
    crate_spec = layouts["menu_crate"]
    crate_icons = {(c, r): render_item_logical(k, 2) for (c, r), k in CRATE_CYCLE.items()}
    scene_crate = _compose_menu_scene(crate_spec, frame=0, slot_items=crate_icons, gen54=gen54)
    crate_path = DIST / "preview-gui-crate.png"
    _frame_card(scene_crate, "CIPI SMP /CIPICRATE - 3 BARIS", "TOMBOL WARP & KRAKEN -> TELEPORT WARP CRATES").convert("RGB").save(crate_path, optimize=True)

    # 3. EconomyShopGUI LIVE category page (pages.*.gui-rows: 3 = 27 content + 9 nav = 4 rows / 36:
    # 7 products at 1-indexed slots 11..17 -> row 1 cols 1..7 + 5 nav buttons on row 3 cols 0,2,4,6,8)
    shop_spec = layouts["shop_category_4"]
    shop_icons: dict[tuple[int, int], Image.Image] = {}
    farm_file = (live_dir / "EconomyShopGUI" / "shops" / "Farming.yml") if live_dir else None
    if farm_file and farm_file.is_file():
        fdoc = yaml.safe_load(farm_file.read_text(encoding="utf-8"))
        for it in fdoc["pages"]["page1"]["items"].values():
            s0 = int(it["slot"]) - 1  # ESGUI product slots are 1-indexed
            kind = _PREVIEW_VANILLA.get(str(it["material"]).upper(), "wheat")
            shop_icons[(s0 % 9, s0 // 9)] = _vanilla_item_placeholder(kind)
    else:
        for idx, kind in enumerate(("log", "gold", "bread", "diamond", "wheat", "beef", "emerald_ore"), start=1):
            shop_icons[(idx, 1)] = _vanilla_item_placeholder(kind)
    shop_icons.update({
        (0, 3): render_item_logical("coin", 0),
        (2, 3): render_item_logical("prev", 0),
        (4, 3): render_item_logical("back", 0),
        (6, 3): render_item_logical("next", 2),
        (8, 3): render_item_logical("shop", 1),
    })
    scene_shop = _compose_menu_scene(shop_spec, frame=0, slot_items=shop_icons, gen54=gen54)
    shop_path = DIST / "preview-gui-shop.png"
    _frame_card(scene_shop, "MERCHANT HARBOR /SHOP ESGUI - 4 BARIS", "LENGKUNG MAHONI + PENNANT + SUMUR PAHAT (LIVE)").convert("RGB").save(shop_path, optimize=True)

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

    # 6. Live /guide menu (rendered directly from the patched live YAML!)
    guide_spec = layouts["menu_guide"]
    if live_dir is not None and (live_dir / "DeluxeMenus" / "gui_menus" / "guide.yml").is_file():
        guide_icons = _icons_from_patched_dm(live_dir / "DeluxeMenus" / "gui_menus" / "guide.yml", frame=0)
    else:
        guide_icons = {}
    scene_guide = _compose_menu_scene(guide_spec, frame=0, slot_items=guide_icons, gen54=gen54)
    guide_path = DIST / "preview-gui-guide.png"
    _frame_card(scene_guide, "LIVE /GUIDE - PANDUAN SERVER (4 BARIS)", "SLOT LIVE PRESISI + PANAH KEMBALI KE /MENU").convert("RGB").save(guide_path, optimize=True)

    # 7. Island Missions vertical scroll (Jinno right panel) + outer reef overhang
    missions_spec = layouts["missions_6"]
    mission_icons = {
        (c, r): _vanilla_item_placeholder(("diamond", "gold", "log", "wheat", "emerald_ore")[(c + r) % 5])
        for r in range(5)
        for c in (1, 3, 4, 5, 7)
    }
    mission_icons.update({
        (0, 5): render_item_logical("trophy", 0),
        (2, 5): render_item_logical("prev", 0),
        (4, 5): render_item_logical("book", 0),
        (6, 5): render_item_logical("next", 0),
        (8, 5): render_item_logical("close", 0),
    })
    scene_missions = _compose_menu_scene(missions_spec, frame=0, slot_items=mission_icons, gen54=gen54)
    missions_path = DIST / "preview-gui-missions.png"
    _frame_card(scene_missions, "ISLAND MISSIONS - SCROLL VERTIKAL (6 BARIS)", "FINIAL EMAS DI PUNCAK + PLAQUE KANAN + KARANG").convert("RGB").save(missions_path, optimize=True)

    # 7b. v4.0 /warps (4 destination postcards + harbor chart table, rendered from patched live YAML)
    warps_spec = layouts["menu_warps"]
    if live_dir is not None and (live_dir / "DeluxeMenus" / "gui_menus" / "warps.yml").is_file():
        warps_icons = _icons_from_patched_dm(live_dir / "DeluxeMenus" / "gui_menus" / "warps.yml", frame=0)
    else:
        warps_icons = {
            (4, 0): render_item_logical("compass", 0), (1, 1): render_item_logical("crate", 0),
            (3, 1): render_item_logical("sword", 0), (5, 1): render_item_logical("bed", 0),
            (7, 1): render_item_logical("trophy", 0), (4, 2): render_item_logical("back", 0),
        }
    scene_warps = _compose_menu_scene(warps_spec, frame=0, slot_items=warps_icons, gen54=gen54)
    warps_path = DIST / "preview-gui-warps.png"
    _frame_card(scene_warps, "LIVE /WARPS - PETA PELABUHAN (3 BARIS)", "4 KARTU DESTINASI + PLAQUE DERMAGA PRESISI").convert("RGB").save(warps_path, optimize=True)

    # 7c. v4.0 AuraSkills /skills (3 family bands: Combat, Gathering, Mystic + hub back & close)
    aura_spec = layouts["aura_skills"]
    aura_icons: dict[tuple[int, int], Image.Image] = {
        (0, 0): render_item_logical("profile", 0),
        (8, 0): render_item_logical("skill", 2),
        (0, 4): render_item_logical("back", 0),
        (8, 4): render_item_logical("close", 0),
    }
    combat = ("diamond", "iron", "diamond", "gold")
    gather = ("wheat", "log", "iron", "gold", "iron")
    mystic = ("wheat", "emerald_ore", "diamond", "gold", "beef", "iron")
    for c, kind in zip(range(2, 6), combat):
        aura_icons[(c, 1)] = _vanilla_item_placeholder(kind)
    for c, kind in zip(range(2, 7), gather):
        aura_icons[(c, 2)] = _vanilla_item_placeholder(kind)
    for c, kind in zip(range(1, 7), mystic):
        aura_icons[(c, 3)] = _vanilla_item_placeholder(kind)
    scene_aura = _compose_menu_scene(aura_spec, frame=0, slot_items=aura_icons, gen54=gen54)
    aura_path = DIST / "preview-gui-auraskills.png"
    _frame_card(scene_aura, "AURASKILLS /SKILLS - 5 BARIS (SLATE)", "3 JALUR KELUARGA SKILL + POWER + KEMBALI /MENU").convert("RGB").save(aura_path, optimize=True)

    # 7d. v4.0 Two-tier RPG HUD mockup (Captain Card + Harbor Watch MMORPG bars + Tier-A hotbar)
    hud_path = DIST / "preview-hud-captain.png"
    hud_scene = render_hud_preview(render_vanilla_hud_sprites()["hotbar.png"])
    _frame_card(hud_scene, "HUD RPG CIPI - CAPTAIN CARD & HARBOR WATCH", "TIER A HOTBAR VANILLA + TIER B BETTERHUD OPSIONAL", scale=3).convert("RGB").save(hud_path, optimize=True)

    # 8. Icon showcase — all hand-placed 16x16 pixel-grid icons (frame 0 vs frame 2)
    CW, CH, COLS = 72, 46, 6
    keys = list(ITEM_SPECS)
    nrows = (len(keys) + COLS - 1) // COLS
    sheet = Image.new("RGBA", (COLS * CW + 4, nrows * CH + 4), rgba("#2A1A12"))
    sd = ImageDraw.Draw(sheet)
    for idx, key in enumerate(keys):
        cx = 2 + (idx % COLS) * CW
        cy = 2 + (idx // COLS) * CH
        sd.rectangle((cx + 1, cy + 1, cx + CW - 2, cy + CH - 2), fill=PARCH_SHADE, outline=WOOD_OUTLINE)
        sd.rectangle((cx + 3, cy + 3, cx + CW - 4, cy + 25), fill=PARCH_HI, outline=PARCH_GRID)
        for wi, fr in enumerate((0, 2 if ITEM_SPECS[key].animated else 0)):
            wx = cx + 6 + wi * 34
            sd.rectangle((wx - 1, cy + 4, wx + 16, cy + 21), fill=PARCH_SLOT, outline=PARCH_GRID)
            if key != "filler":
                sheet.alpha_composite(render_item_logical(key, fr), (wx, cy + 5))
        # 3-state frame indicator (lit = animated)
        anim = ITEM_SPECS[key].animated
        for di in range(3):
            dot_col = (SKY if di != 1 else GOLD_HI) if anim else PARCH_GRID
            sd.rectangle((cx + 59 + di * 3, cy + 6, cx + 60 + di * 3, cy + 7), fill=dot_col)
        tw = text_pixel_width(key.upper())
        draw_pixel_text_left(
            sheet, cx + (CW - tw) // 2, cy + 30, key.upper(),
            top=WOOD_OUTLINE, bottom=None, outline=None, shadow=None,
        )
        for wi, cap in enumerate(("F0", "F2" if anim else "--")):
            cap_w = text_pixel_width(cap)
            well_cx = cx + 6 + wi * 34 + 8
            draw_pixel_text_left(
                sheet, well_cx - cap_w // 2, cy + 37, cap,
                top=rgba("#7C5A3C"), bottom=None, outline=None, shadow=None,
            )
    icons_path = DIST / "preview-gui-icons.png"
    _frame_card(
        sheet, f"{len(keys)} IKON PIXEL-GRID 16X16 (HAND-PLACED)",
        "F0 VS F2 - OUTLINE 1PX UTUH & SIMETRIS", scale=2,
    ).convert("RGB").save(icons_path, optimize=True)

    return [
        main_path, crate_path, shop_path, store_path, guide_path, missions_path,
        warps_path, aura_path, hud_path, gif_path, icons_path,
    ]


def write_docs(layouts: dict[str, GuiSpec]) -> tuple[Path, Path]:
    last_cp = max(CODEPOINTS.values())
    guide = BUILD / "CARA-PAKAI-GUI.txt"
    guide.write_text(
        f"""================================================================
 CIPI SMP NAUTICAL GUI v4.0 — MERCHANT HARBOR / AURASKILLS / HUD
================================================================
BARU DI v4.0 (ORISINAL CIPI SMP — BUKAN KLON REFERENSI):
 0. /cipicrate: tombol WARP (slot 18-19) & ikon Kraken (slot 13) sekarang menjalankan
    [close] -> [player] warp crates -> [sound] ENTITY_ENDERMAN_TELEPORT (bukan /crates).
    Slot 11 menampilkan jumlah 5 kunci ExcellentCrates & membuka /shopkey; slot 24 kembali ke /menu.
    Rel /menu bertambah: slot 48 = AURA SKILLS (/skills) & slot 50 = CIPI CRATES (/cipicrate).
 0b. MERCHANT HARBOR (EcoShop /shop utama, kategori, beli/jual/stacks, /sellgui & toko DM):
    lengkung mahoni + paku kuningan + pennant swallowtail crimson & teal beranimasi 4 fase +
    ubin peta laut krem + sumur pahat berbingkai kuningan/warna + rel dermaga + timbangan niaga.
    Harga, slot, stack-size, material produk & gui-rows live TIDAK diubah.
 0c. /warps & /rtp: 4 kartu pos destinasi (crates, arena PvP, AFK malam, leaderboard mercusuar)
    di atas slot 10/12/14/16; /rtp punya 3 zona gerbang (Nether basalt+lava, Overworld air terjun,
    The End obsidian+void) di sekitar slot 11/13/15. Semua dekorasi dilindungi mask sumur slot.
 0d. AuraSkills (6 menu Slate + config.yml + messages/global.yml):
    - commands.stats.enabled: false -> /stats tetap milik DeluxeMenus (tabrakan command hilang);
      stat Aura tetap dibuka dari /skills -> tombol stats kanan-atas.
    - Title memakai PAPI CE + options.format_title: false; fill kaca hitam dimatikan agar panel
      tampak rapi; item_model native hanya dipasang di tombol nav non-head.
    - Semua {{key}}, {{internal}}, material skill/stat/potion/head, groups, track 24 level & lore
      MiniMessage dipertahankan utuh. Slot kosong 36 (4,0) di /skills diberi tombol kembali ke /menu.
    - Actionbar: [ HP x/y | MP m/n | PWR %auraskills_power% | $%vault_eco_balance_formatted% ].
 0e. HUD RPG DUA TINGKAT:
    - TIER A (langsung aktif tanpa plugin baru): 43 sprite vanilla di gui/sprites/hud/ ukuran PERSIS
      (hotbar 182x22, selection 24x23, offhand 29x24, XP 182x5, heart/food/armor/air 9x9, alpha 0/255)
      + actionbar AuraSkills + TAB CipiSMP. Aman untuk Java & Bedrock.
    - TIER B (OPSIONAL, ZIP terpisah CipiSMP-BetterHud-Addon-v4.0.zip): Captain Card kiri-atas
      (head, rank, nama, saldo, level, dunia & XYZ) + piringan Harbor Watch di atas hotbar
      (HP merah, Mana AuraSkills cyan via PAPI task + listener placeholder, Food amber, XP mint).
      BetterHud merge otomatis ke CraftEngine (enable-self-host: false). Baca CARA-PAKAI-BETTERHUD.txt.
 0f. Reskin container vanilla diperluas: crafting_table.png + furnace/blast_furnace/smoker.png
    memakai rak kayu & grid air cyan yang sama dengan generic_54.png & inventory.png.

DESAIN DASAR (FLAT PIXEL ART, TANPA GRADASI / NEON BERANTAKAN):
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
 4. {len(layouts)} layout ({len(CODEPOINTS)} glyph U+F000..U+{last_cp:04X}) + {len(ITEM_SPECS)} ikon CraftEngine (64x64 HD 4x):
    - {sum(1 for s in ITEM_SPECS.values() if s.animated)} ikon ANIMASI .png.mcmeta 8 frame (0.8 detik loop, interpolate: false).
    - Semua {len(ITEM_SPECS)} ikon DIGAMBAR sebagai pixel-grid 16x16 eksplisit (tools/gui_icons.py):
      outline tinta 1px sudah tertanam di grid (tanpa auto-outline/dilasi prosedural),
      siluet simetris (gear settings 8 gigi, kompas, jam, bintang vote, hati, piala,
      permata, shard, tengkorak), 0 piksel terlepas, ramp datar 3-4 nada (alpha 0/255).
    - Lihat perbandingan frame 0 vs frame 2 semua ikon di dist/preview-gui-icons.png.
    - Shift judul DIPERBAIKI: \\uf80a = tepat -11px (sebelumnya \\uf808\\uf802 = -12px, geser 1px).
    - Karang + rumput laut bergoyang keluar bingkai kanan (menu_main, menu_store, missions_6)
      digambar pada kanvas 214px mulai container x=173 -> NOL piksel menutupi item slot,
      dan tetap 1 glyph (aman untuk Bedrock ui_image CraftEngine).
    - Island Missions scroll vertikal ('missions' 4 baris & 'missions_6' 6 baris):
      rol berdiri kiri-kanan, finial emas di puncak tiang, plaque kayu di tiang kanan.
    - Kraken Crate: tentakel lantai di bibir bawah + tombol ungu WARP di KIRI BAWAH (slot 18-19 -> warp crates).
    - FULL SMALL-CAPS di SEMUA display_name & lore item (kode warna & PAPI %...% dilindungi).

================================================================
HASIL AUDIT & PATCH KONFIGURASI LIVE (dari upload main 3b822b5)
================================================================
Folder 'Live-Patched/' (juga di CipiSMP-Live-Configs-Patched-v3.9.zip) berisi
konfigurasi live kamu yang SUDAH dipatch dan SIAP TIMPA:
 - DeluxeMenus (11 menu): guide, rtp, rules, settings, socials, stats, vote,
   warps, shopkey, shopneth (netherite_shop), shopspawner (smart_spawner_shop).
   * Setiap menu punya panel parchment berjudul sendiri dengan bingkai slot berwarna
     yang PAS 1:1 dengan posisi item aslinya (size & slot TIDAK diubah!).
   * Semua kaca stained-glass jadi transparan (material vanilla + item_model: cipi_gui:filler).
   * Semua permission, harga [takemoney]/eco & lore tetap utuh + full small-caps.
   * WIRING HUB (atas permintaanmu):
     - /menu (alias /cipimenu & /menum) membuka hub utama (MOTD 'Ketik /menu untuk mulai!'
       sekarang berfungsi; DeluxeMenus otomatis skip jika plugin lain sudah pakai /menu).
     - Hub: GUIDE buku (slot 4 -> guide) & SETTINGS gear (slot 40 -> settings),
       BALANCE koin (slot 47 -> /shop), PROFIL (45 -> stats), SHARDS (49 -> /shards),
       DISCORD (51 -> socials), TUTUP (53 -> close), 5 kartu ilustrasi -> menu live.
     - Tombol panah 'KEMBALI KE MENU' di 8 submenu (guide, warps, rtp, rules, settings,
       stats, vote, socials) kembali ke /cipimenu. 3 toko (shopkey/shopneth/shopspawner)
       tetap tombol merah TUTUP ([close]).
     - Di /guide: warps, rtp & discord kini memakai [openmenu] langsung (tanpa chat).
   * Semua menu otomatis diset pocket-layout: classic agar HP/Bedrock memakai chest UI
     ber-texture CraftEngine (bukan form tombol bawaan DeluxeMenus).
   * config.yml: suppress_default_italics: true ditambahkan (sebelumnya belum ada!)
     + mendaftarkan cipimenu & cipicrate tanpa menimpa ID menu yang sudah ada.
   * rtp.yml: ditambah tombol NETHER (slot 11 -> betterrtp world world_nether) &
     THE END (slot 15 -> betterrtp world world_the_end), sesuai WorldType di BetterRTP.
     Tombol OVERWORLD asli di slot 13 tetap persis sama.
 - EconomyShopGUI v7 (7 kategori + config.yml + lang-en.yml + shops/Test.yml) — UKURAN PRESISI:
   * Aturan resmi ESGUI: 'gui-rows: N' = N baris KONTEN + 1 baris nav-bar (maks 54 slot).
   * /shop utama (main-menu.gui-rows: 3 = 27 konten + 9 nav = 36 slot) -> shop_sections (4 baris):
     7 bingkai kategori di baris 1 kolom 1..7 + 5 bingkai nav di baris 3 kolom 0,2,4,6,8.
   * Semua 7 kategori live (Farming, Food, Miscellaneous, MobsDrop, Ores, Tools, Test) memakai
     pages.*.gui-rows: 3 (27 konten + 9 nav = 36 slot) -> shop_category_4 (4 baris).
   * FIX ESGUI 7.3.4: Test.yml sebelumnya tanpa gui-rows -> dihitung 18 slot sehingga 152 item
     deco di slot 20..27 ditolak. Patcher menambahkan gui-rows: 3 di 19 halaman Test.yml
     TANPA mengubah harga, slot, atau material produk apa pun.
   * FIX NPE TransactionItem: filler kaca polos di buy/sell/buy-stacks-screen DIHAPUS dari
     daftar items (bukan diubah ke material: AIR yang memicu item null di ESGUI 7.3.4).
     Tombol SELECTED_ITEM, CONFIRM & semua tombol action (+/- jumlah, stacks) tetap utuh.
   * Layar beli/jual/beli-per-stack (menu-size: 3 = total 3 baris, slot 0-indexed) -> confirm:
     4=stacks/jual-semua, 9-11=-32/-16/-1, 13=item terpilih, 15-17=+1/+8/+16,
     baris bawah 21=Kembali, 22=Ganti Beli/Jual, 23=Konfirmasi.
   * /sellgui (gui-rows: 6) -> sellgui (6 baris: baris 0..4 bebas taruh barang + rel bawah).
   * shops/*.yml TIDAK disuntikkan title palsu; 6 shop yang tidak berubah tidak ditulis ulang.
   * Filler nav-bar -> AIR (kunci urutan tetap); main-menu.fill-item -> AIR + enable: false.
     Ikon nav menyertakan item-model: cipi_gui:<ikon> (ID item CE valid; ESGUI Free mengabaikannya
     dengan aman sehingga tombol tetap jalan dengan material asli & small-caps).

CATATAN PENTING LIVE (tidak diubah otomatis demi keamanan):
 - vote.yml tombol 'vote_now' menjalankan '[player] vote' lalu '[close]' di dalam
   menu /vote itu sendiri (loop menutup diri). Command asli dipertahankan; jika
   plugin voting punya command link (mis. /votelinks), ganti '[player] vote' di
   DeluxeMenus/gui_menus/vote.yml dengan command tersebut.

CARA PASANG (PILIH SALAH SATU):
 OPSI 1 — SIAP PAKAI (disarankan karena sudah dicocokkan ke config live kamu):
   1. Backup dulu folder plugins/DeluxeMenus & plugins/EconomyShopGUI di server.
   2. Ekstrak CipiSMP-Nautical-GUI-Pack-v3.9.zip (isi v4.0):
      - CraftEngine/resources/cipi_gui/ -> timpa ke plugins/CraftEngine/resources/cipi_gui/
      - Live-Patched/DeluxeMenus/*      -> timpa ke plugins/DeluxeMenus/
      - Live-Patched/EconomyShopGUI/*   -> timpa ke plugins/EconomyShopGUI/
        (hanya berisi YAML: config.yml, sections/, shops/, LanguageFiles/lang-en.yml;
         TIDAK menyentuh database transaksi, cache, atau file bahasa lain).
      - Live-Patched/AuraSkills/*       -> timpa ke plugins/AuraSkills/
        (hanya config.yml, messages/global.yml & menus/*.yml; data pemain/level TIDAK disentuh).
   3. OPSIONAL HUD BetterHud (Tier B): ekstrak CipiSMP-BetterHud-Addon-v4.0.zip ke plugins/,
      lalu ikuti BetterHud/CARA-PAKAI-BETTERHUD.txt.
 OPSI 2 — PATCH CONFIG TERBARU SENDIRI (jika config live berubah lagi nanti):
      python3 apply-cipi-gui.py --plugins /path/to/plugins --out /path/to/plugins-patched --install-hub --add-rtp-worlds
      (tambahkan --in-place untuk menulis langsung dengan backup otomatis *.bak-cipi;
       tambahkan --no-hub-nav bila tombol back ingin tetap [close],
       --no-menu-alias bila /menu sudah dipakai plugin lain, atau --no-auraskills bila AuraSkills dilewati)

 SETELAH FILE MASUK:
   1. Pastikan di plugins/CraftEngine/config.yml:
        resource-pack.cache-resource-files: false
        bedrock.container.pocket-layout: classic
   2. Hapus 'plugins/CraftEngine/cache/mcpacks_default.json' agar pack lama tidak nyangkut.
   3. Nyalakan server -> tunggu 'Done', lalu di KONSOL jalankan:
        ce reload all
        dm reload
      (Untuk EconomyShopGUI: pasang config saat server MATI lalu nyalakan penuh; jangan hanya
       /sreload saat boot sebelumnya gagal. Cek log: harus '13 GUI menus loaded!' & ESGUI hijau.)
   4. Rejoin -> Accept resource pack -> coba:
        /menu  /guide  /rtp  /warps  /shop  /shopkey  /shopneth  /shopspawner  /cipicrate  /skills  /stats
      (di /cipicrate: klik WARP atau ikon Kraken tengah -> otomatis pindah ke warp crates)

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

CARA MEMAKAI DI DELUXEMENUS LAIN (DeluxeMenus 1.14.1+):
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub%'   (size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_store%' (size 36)
  menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate%' (size 27)
  Contoh item ikon (pasangan WAJIB material vanilla non-AIR + item_model):
    tombol_back:
      material: SPECTRAL_ARROW          # base material sesuai gui-codepoints.md
      item_model: cipi_gui:back         # -> assets/cipi_gui/items/back.json (dibuat CE)
      display_name: '&#D97706&lᴋᴇᴍʙᴀʟɪ'
      slot: 22
    filler_bg:
      material: GRAY_STAINED_GLASS_PANE
      item_model: cipi_gui:filler
      display_name: ' '
      hide_tooltip: true
      slots: [0, 1, 2, 3, 5, 6, 7, 8]
  PENTING:
   - JANGAN pakai 'material: craftengine-cipi_gui:<id>' di DM 1.14.1-Release (hook craftengine-
     tidak aktif di rilis itu / DM load sebelum CE -> 'Material ... is not valid!' & menu diskip).
   - JANGAN pakai 'material: AIR' untuk item ber-item_model di DM (DM return sebelum setItemModel).
   - 'item_model' & 'hide_tooltip' memakai API ItemMeta Bukkit/Paper murni — tetap jalan walau
     log DM menulis 'Could not setup a NMS hook' (warning NMS hanya mematikan opsi nbt_*).
   - DM TIDAK membaca MiniMessage <shift:...> -> selalu pakai %shift_raw_-11%.

ECONOMYSHOPGUI (lihat EconomyShopGUI/cipi-esgui-snippet.yml):
  Aturan: gui-rows: N = N baris konten + 1 baris nav (menu-size di buy/sell = TOTAL baris).
  /shop utama gui-rows: 3 (36 total)    -> shop_sections (7 kategori baris 1 col 1..7)
  /shop utama gui-rows: 2 (27 total)    -> shop_sections_3
  kategori gui-rows: 3 (36 total, LIVE) -> shop_category_4 (7 produk baris 1 col 1..7; nav baris 3)
  kategori gui-rows: 2 (27 total)       -> shop_category_3
  kategori padat (54 total)             -> shop_section (45 produk; nav col 0,2,4,6,8)
  layar beli/jual/stacks menu-size: 3   -> confirm (bingkai pas slot live 0-indexed)
  /sellgui gui-rows: 6                  -> sellgui

DAFTAR UKURAN:
  generic_1..6    -> size 9..54 (grid parchment seragam)
  confirm         -> size 27 | menu_crate -> size 27 (Kraken, WARP di slot 18-19 & Kraken 13 -> warp crates)
  aura_skills     -> size 45 (/skills: 3 jalur skill + back 36 + close 44)
  aura_stats      -> size 36 (stat internal AuraSkills: skull 13, back 27)
  aura_progression-> size 54 (jalur S 24 level + rel atas 0..4 + nav 45,46,52,53)
  aura_abilities  -> size 36 (pasif 11..15 + mana ability 22 + back 27)
  aura_sources    -> size 54 (grid sumber XP 28/hal + back 45, prev 48, sort 49, next 50)
  aura_stat_info  -> size 54 (stat 8, trait kolom 8, modifier 1..6 x baris 1..4, back 45)
  menu_rtp        -> size 27 (live /rtp: header 4, nether 11, overworld 13, end 15, tutup 22)
  menu_warps      -> size 27 (live /warps) | menu_rules -> size 27 (live /rules)
  menu_settings   -> size 27 (live /settings) | menu_socials -> size 27 (live /socials, /store)
  menu_vote       -> size 27 (live /vote) | shop_sections_3 -> size 27 (gui-rows: 2)
  shop_sections   -> size 36 (/shop utama live, gui-rows: 3 + nav)
  shop_category_3 -> size 27 (gui-rows: 2 + nav) | shop_category_4 -> size 36 (semua 7 kategori live)
  sellgui         -> size 54 (/sellgui)
  menu_sub        -> size 36 | menu_store -> size 36 | shop_sections -> size 36
  menu_guide      -> size 36 (live /guide) | menu_stats -> size 36 (live /stats)
  missions        -> size 36 (scroll vertikal Jinno)
  menu_shopkey    -> size 45 (live /shopkey)
  menu_main       -> size 54 (/cipimenu + karang kanan) | shop_section -> size 54
  menu_shopneth   -> size 54 (live /shopneth) | menu_shopspawner -> size 54 (live /shopspawner)
  missions_6      -> size 54 (scroll vertikal Jinno + karang kanan)
""",
        encoding="utf-8",
    )

    cp_doc = DIST / "gui-codepoints.md"
    rows = [
        "# CipiSMP Nautical GUI v4.0 (Merchant Harbor + AuraSkills + RPG HUD) — Codepoint & Item Reference",
        "",
        f"Semua glyph GUI berada di `minecraft:default` font pada **U+F000..U+{last_cp:04X}** ({len(CODEPOINTS)} glyph, {len(layouts)} layout),",
        "`ascent: 18`, `height: 32 + 18*rows`, offset **`<shift:-11>`** = raw **`\\uf80a`** (tepat -11px).",
        "Panel `menu_main`, `menu_store`, `missions_6` berlebar `214px` (karang keluar bingkai di container `x>=173`,",
        "di luar semua interior slot). Panel lain berlebar `182px`.",
        f"Tekstur di `cipi_gui:{GUI_TEX_REL}/`. Inventory bawah & hotbar berasal dari override",
        "`assets/minecraft/textures/gui/container/generic_54.png` (Java + CE BedrockGuiGenerator),",
        "ditambah `inventory.png`, `crafting_table.png`, `furnace.png`, `blast_furnace.png`, `smoker.png`,",
        "serta 43 sprite HUD vanilla ukuran presisi di `assets/minecraft/textures/gui/sprites/hud/` (Tier A).",
        "",
        "## v4.0 — Perubahan Utama",
        "",
        "- **CipiCrate (`/cipicrate`)**: tombol `WARP` (slot 18–19) & ikon Kraken (slot 13) menjalankan",
        "  `[close]` → `[player] warp crates` → `[sound] ENTITY_ENDERMAN_TELEPORT` (bukan `/crates`).",
        "  Slot 11 menampilkan saldo 5 kunci ExcellentCrates & membuka `/shopkey`; slot 15 membuka store.",
        "- **`/menu` rail**: slot 48 = **SKILLS** (`[player] skills`), slot 50 = **CRATES** (`[openmenu] cipicrate`).",
        "- **Merchant Harbor (ESGUI & toko DM)**: lengkung mahoni, paku kuningan, pennant crimson/teal",
        "  beranimasi 4 fase, sumur pahat hangat & rel dermaga; harga/slot/`gui-rows` live 100% utuh.",
        "- **`/warps` & `/rtp`**: 4 kartu pos destinasi (crates, pvp, afk, top) & 3 gerbang dimensi",
        "  (Nether, Overworld, The End) dengan mask keras agar tidak menutup interior item.",
        "- **AuraSkills (Slate)**: `commands.stats.enabled: false` (menghindari tabrakan `/stats` DM;",
        "  stat Aura tetap dibuka dari `/skills` → tombol stats), `options.format_title: false` +",
        "  title PAPI `%shift_raw_-11%%image_raw_cipi_gui:aura_*%`, `fill.enabled: false`, `item_model`",
        "  native hanya di tombol nav non-head, tombol kembali `/menu` di slot kosong 36 `/skills`,",
        "  serta actionbar `[ HP x/y | MP m/n | PWR p | $saldo ]` di `messages/global.yml`.",
        "- **HUD dua tingkat**: Tier A (tanpa plugin baru) = sprite vanilla hotbar/selector/XP/heart/food/",
        "  armor/air ukuran persis + actionbar AuraSkills. Tier B = `CipiSMP-BetterHud-Addon-v4.0.zip`",
        "  terpisah (Captain Card kiri-atas + bar HP/Mana/Food/XP di atas hotbar, merge ke CraftEngine).",
        "",
        "| Image ID | Char | Rows | Frame | Title (DeluxeMenus / ESGUI / AuraSkills PAPI) |",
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
        "## CraftEngine GUI Items (DeluxeMenus 1.14.1: `material` + `item_model`)",
        "",
        "Di DeluxeMenus tulis `material: <BASE_UPPER>` + `item_model: <Item ID>` (bukan `craftengine-...`, bukan `AIR`).",
        "CraftEngine otomatis membuat `assets/cipi_gui/items/<id>.json` dari setiap `cipi_gui:<id>` di bawah.",
        "",
        "| Item ID (`item_model`) | DM `material` / Base CE (fallback Bedrock) | Animated |",
        "|---|---|---|",
    ]
    for key in sorted(ITEM_SPECS):
        s = ITEM_SPECS[key]
        rows.append(f"| `cipi_gui:{key}` | `{s.base_material.upper()}` (`minecraft:{s.base_material}`) | {'8 frame .mcmeta' if s.animated else 'static'} |")
    cp_doc.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return guide, cp_doc


def zip_subdir(src: Path, zip_path: Path, strip: Path) -> None:
    entries = [(f, f.relative_to(strip).as_posix()) for f in sorted(src.rglob("*")) if f.is_file()]
    write_deterministic_zip(zip_path, entries)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_live_patched() -> tuple[Path, dict]:
    """Patch the committed live-configs/ snapshot (from main 3b822b5) deterministically."""
    from tools.apply_cipi_gui import patch_plugins

    live_src = ROOT / "live-configs"
    live_dst = BUILD / "Live-Patched"
    summary: dict = {"changed_files": [], "item_swaps": {}, "warnings": [], "skipped": []}
    if live_src.is_dir():
        report = patch_plugins(
            live_src, live_dst,
            small_caps=True, install_hub=True, add_rtp_worlds=True,
        )
        summary = {
            "source": "live-configs/ (snapshot upload origin/main 3b822b5)",
            "changed_files": sorted(dict.fromkeys(report.changed_files)),
            "item_swaps": dict(sorted(report.item_swaps.items())),
            "skipped": report.skipped,
            "warnings": report.warnings,
        }
        (DIST / "live-patch-report.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return live_dst, summary



def ensure_craftengine_server_pack() -> Path:
    """Ensure build/craftengine-server-pack (from generate.py) exists & is newer than rank sources."""
    ce_pack = ROOT / "build" / "craftengine-server-pack"
    stamp = ce_pack / "README-DEPLOY.txt"
    srcs = [ROOT / "generate.py", ROOT / "ranks.json"]
    for sub in ("tools", "templates"):
        d = ROOT / sub
        if d.is_dir():
            srcs.extend(p for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    gui_only = {"gui_icons.py", "gui_palette.py", "gui_scenes.py", "nautical_gui.py", "small_text.py", "apply_cipi_gui.py", "font_5x5.py", "hud_v4.py"}
    srcs = [p for p in srcs if p.name not in gui_only]
    newest = max((p.stat().st_mtime for p in srcs if p.is_file()), default=0.0)
    if not (ce_pack / "CraftEngine" / "resources" / "cipi_ranks").is_dir() or not stamp.is_file() or newest > stamp.stat().st_mtime:
        subprocess.run(
            [sys.executable, str(ROOT / "generate.py"), "--style", "compact"],
            cwd=ROOT, check=True, stdout=subprocess.DEVNULL,
        )
    return ce_pack


TESTING_README = """================================================================
 CIPI SMP — FULL PLUGINS UNARCHIVE PACK (v4.0 GUI/HUD + v3.8 RANKS)
 Langsung ekstrak ke dalam folder:  plugins/
================================================================
ISI ZIP (sudah berbentuk folder plugin, TANPA pembungkus Live-Patched):
  CraftEngine/resources/cipi_gui/    -> 36 layout GUI v4.0 (Merchant Harbor, Warps/RTP, AuraSkills)
                                        + 39 ikon pixel-grid + 6 container vanilla + 43 sprite HUD Tier-A
  CraftEngine/resources/cipi_ranks/  -> 21 badge rank + logo voxel 3D + ikon UI + ping
  CraftEngine/config.v148.ready.yml  -> config CE siap pakai (tidak menimpa otomatis)
  DeluxeMenus/                       -> config.yml + 13 menu (11 live + /cipimenu + /cipicrate)
                                        semua sudah pocket-layout: classic (aman Bedrock)
                                        /cipicrate WARP & Kraken -> [close] + warp crates
                                        rail /menu: 48 SKILLS (/skills) & 50 CRATES (/cipicrate)
  EconomyShopGUI/                    -> config.yml + sections/ + shops/ + LanguageFiles/ (Merchant Harbor)
  AuraSkills/                        -> config.yml (/stats diserahkan ke DM) + actionbar HP|MP|PWR|Saldo
                                        + 6 menu Slate ber-panel rapi (data level pemain tidak disentuh)
  TAB/                               -> config.yml + animations.yml + groups.yml + varian
  Essentials/motd-cipi-logo.txt      -> MOTD logo voxel (tidak menimpa motd.txt otomatis)
  LuckPerms/live-update-commands.txt -> command prefix badge (tanpa sentuh database)
  Geyser-Spigot/packs/*.mcpack       -> pack font Bedrock untuk badge chat/scoreboard HP

OPSIONAL (TIDAK di dalam ZIP ini): CipiSMP-BetterHud-Addon-v4.0.zip
  Captain Card kiri-atas + bar MMORPG HP/Mana/Food/XP di atas hotbar (BetterHud, merge ke CE).

LANGKAH DI SERVER TESTING (Paper 26.3 + Java 25):
1. Matikan server. Pastikan JAR ini ada di plugins/:
   - CraftEngine 26.11
   - PlaceholderAPI
   - DeluxeMenus 1.14.1-Release
   - EconomyShopGUI v7 (Free/Premium)
   - Vault + EssentialsX 2.22.1
   - LuckPerms 5.5.71
   - TAB 6.2.1
   Khusus tes HP/Bedrock, tambahkan:
   - Geyser-Spigot 2.12.1 & Floodgate 2.2.5 di plugins/
   - craftengine-geyser-*.jar di plugins/Geyser-Spigot/extensions/  (BUKAN di plugins/)
   JANGAN pasang ItemsAdder / Nexo / Oraxen bersamaan dengan CraftEngine.

2. Ekstrak SELURUH isi ZIP ini langsung ke dalam folder plugins/.
   - Jika CraftEngine baru pertama kali dijalankan (fresh): rename
     plugins/CraftEngine/config.v148.ready.yml -> config.yml
     (sudah berisi cache-resource-files: false & hosting mcpacks).
   - Pastikan di server.properties: resource-pack= & resource-pack-sha1= KOSONG.
   - Jika ingin MOTD berlogo di server testing: salin isi
     plugins/Essentials/motd-cipi-logo.txt -> plugins/Essentials/motd.txt

3. Nyalakan server sampai 'Done', lalu dari KONSOL (tanpa tanda '/'):
   papi ecloud download Player
   papi ecloud download Vault
   papi ecloud download LuckPerms
   papi ecloud download Statistic
   papi ecloud download Server
   papi ecloud download Essentials
   papi reload
   Lalu copy-paste semua baris di plugins/LuckPerms/live-update-commands.txt
   (JANGAN pakai 'lp import' — cukup command di txt agar permission tidak tertimpa).

4. Wajib reload resource pack setelah server 'Done':
   ce reload all
   dm reload
   tab reload
   (Jika baru memasang Geyser extension / .mcpack: lakukan RESTART penuh 1x dulu.)
   Tunggu upload mcpacks selesai -> rejoin Java/HP & Accept resource pack (F3+T di Java).
   Cek di log saat boot: DeluxeMenus harus '13 GUI menus loaded!' (bukan 3) tanpa
   'Material ... is not valid!', dan EconomyShopGUI harus enabled (hijau) tanpa NPE.

5. Command tes:
   /menu  (atau /cipimenu)   -> hub utama
   /shop                     -> ESGUI utama 4 baris; kategori Blok/Farming dll. 4 baris
                              + klik produk untuk layar konfirmasi beli/jual (3 baris)
   /guide  /settings  /stats -> submenu live DM dengan panah kembali ke /menu
   /skills                   -> 3 jalur keluarga AuraSkills + tombol kembali /menu (slot 36)
                                & tombol stats kanan-atas untuk atribut AuraSkills
   /cipicrate                -> panel Kraken; klik WARP (18-19) atau Kraken (13) = teleport warp crates

Catatan plugin opsional live:
   Tanpa BetterRTP / CoinsEngine / ExcellentCrates / DonutShards / Lifesteal, semua GUI
   tetap terbuka & ter-texture normal; hanya placeholder lore plugin tersebut tampil
   mentah (%...%) dan tombolnya tidak beraksi sampai plugin itu dipasang.
================================================================
"""


def build_full_plugins_zip(pack_root: Path, live_dir: Path) -> Path:
    """Single drop-in ZIP whose root IS plugins/ (GUI v3.9 + Ranks/TAB v3.8 + Bedrock pack)."""
    ce_pack = ensure_craftengine_server_pack()
    entries: list[tuple[Path, str]] = []
    seen: set[str] = set()

    def add_tree(src_root: Path, prefix: str = "") -> None:
        for p in sorted(src_root.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(src_root).as_posix()
            arc = f"{prefix}{rel}"
            if arc in seen:
                raise ValueError(f"Duplicate arcname in full plugins zip: {arc}")
            seen.add(arc)
            entries.append((p, arc))

    add_tree(ce_pack)
    add_tree(pack_root, "CraftEngine/resources/cipi_gui/")
    live_src = ROOT / "live-configs"
    for plugin in ("DeluxeMenus", "EconomyShopGUI", "AuraSkills"):
        if not (live_dir / plugin).is_dir() and not (live_src / plugin).is_dir():
            continue
        if (live_dir / plugin).is_dir():
            add_tree(live_dir / plugin, f"{plugin}/")
        # Live-Patched is intentionally non-destructive (omits untouched files like shops/*.yml).
        # For a fresh testing server, backfill untouched files from the pristine live snapshot.
        src_plugin = live_src / plugin
        if src_plugin.is_dir():
            for p in sorted(src_plugin.rglob("*")):
                if not p.is_file():
                    continue
                arc = f"{plugin}/{p.relative_to(src_plugin).as_posix()}"
                if arc not in seen:
                    seen.add(arc)
                    entries.append((p, arc))
    readme_path = BUILD / "MULAI-TESTING.txt"
    readme_path.parent.mkdir(parents=True, exist_ok=True)
    readme_path.write_text(TESTING_README, encoding="utf-8")
    entries.append((readme_path, "MULAI-TESTING.txt"))

    forbidden = ("Live-Patched/", "ItemsAdder/", "skincache.yml", "Essentials/motd.txt", "CraftEngine/config.yml")
    for _, arc in entries:
        if any(bad in arc for bad in forbidden) or arc.endswith(".db"):
            raise ValueError(f"Forbidden entry in plugins drop-in zip: {arc}")

    out = DIST / "CipiSMP-Full-Plugins-Unarchive-v3.9.zip"
    write_deterministic_zip(out, entries)
    return out


def main() -> int:
    # generate.py wipes build/ entirely, so ensure rank/CE server-pack BEFORE creating BUILD.
    ensure_craftengine_server_pack()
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
    live_dir, live_summary = build_live_patched()
    bh_build = ROOT / "build" / "cipi-betterhud-addon"
    if bh_build.exists():
        shutil.rmtree(bh_build)
    bh_dir = bh_build / "BetterHud"
    write_betterhud_addon(bh_dir)
    bh_zip = DIST / "CipiSMP-BetterHud-Addon-v4.0.zip"
    zip_subdir(bh_dir, bh_zip, bh_dir.parent)
    guide, cp_doc = write_docs(layouts)
    previews = render_previews(layouts, live_dir=live_dir)

    full_zip = DIST / "CipiSMP-Nautical-GUI-Pack-v3.9.zip"
    ce_zip = DIST / "CipiSMP-CE-GUI-Only-v3.9.zip"
    live_zip = DIST / "CipiSMP-Live-Configs-Patched-v3.9.zip"
    shutil.copyfile(ROOT / "tools" / "apply_cipi_gui.py", BUILD / "apply-cipi-gui.py")
    zip_subdir(BUILD, full_zip, BUILD)
    zip_subdir(pack_root, ce_zip, pack_root.parent)
    full_plugins_zip: Path | None = None
    if live_dir.is_dir():
        zip_subdir(live_dir, live_zip, live_dir)
        full_plugins_zip = build_full_plugins_zip(pack_root, live_dir)
    shutil.copyfile(guide, DIST / "CARA-PAKAI-GUI.txt")
    shutil.copyfile(ROOT / "tools" / "apply_cipi_gui.py", DIST / "apply-cipi-gui.py")

    outputs = [full_zip, ce_zip, *previews, cp_doc, DIST / "apply-cipi-gui.py"]
    if live_zip.is_file():
        outputs.append(live_zip)
        outputs.append(DIST / "live-patch-report.json")
    if full_plugins_zip is not None:
        outputs.append(full_plugins_zip)
    outputs.append(bh_zip)
    for p in outputs:
        print(f"{p.relative_to(ROOT)}  ({p.stat().st_size:,} bytes)  sha256={sha256(p)[:16]}")
    if live_summary.get("warnings"):
        print("Live patch notes:", json.dumps(live_summary["warnings"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
