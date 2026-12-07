from __future__ import annotations

import hashlib
import json
import re as _re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from PIL import Image

import generate_gui
from tools.apply_cipi_gui import (
    ICON_BASE_MATERIALS,
    MODEL_OVERRIDE_KEYS,
    _is_pure_esgui_filler,
    ascii_only,
    item_commands,
    patch_plugins,
    pick_dm_layout,
)
from tools.nautical_gui import (
    ITEM_SPECS,
    _glyph_rows,
    build_layouts,
    crop_generic_54,
    render_generic_54,
    render_gui_frame,
    render_item_logical,
    render_item_texture,
    render_survival_inventory,
    shelf_png_y,
    slot_item_origin,
    text_pixel_width,
)
from tools.small_text import has_plain_ascii_letters, to_small_caps

ROOT = Path(__file__).resolve().parents[1]
CE_GUI = ROOT / "build" / "cipi-gui-pack" / "CraftEngine" / "resources" / "cipi_gui"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestNauticalGuiV41(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        generate_gui.main()
        cls.layouts = build_layouts()

    def test_01_canvas_dimensions_and_ascent(self) -> None:
        self.assertEqual(len(self.layouts), 36)
        for key, spec in self.layouts.items():
            with self.subTest(layout=key):
                expected_w = 214 if spec.overhang_reef else 182
                self.assertEqual(spec.width, expected_w)
                self.assertEqual(spec.height, 32 + 18 * spec.rows)
                self.assertGreaterEqual(spec.height, 18)
                self.assertLessEqual(spec.height, 256)
                img = render_gui_frame(spec, 0)
                self.assertEqual(img.size, (expected_w, 32 + 18 * spec.rows))

    def test_02_all_slot_interiors_opaque_no_vanilla_gray_bleed(self) -> None:
        for key, spec in self.layouts.items():
            for frame in range(4):
                img = render_gui_frame(spec, frame)
                px = img.load()
                for r in range(spec.rows):
                    for c in range(9):
                        ix, iy = slot_item_origin(c, r)
                        for dx, dy in ((0, 0), (15, 0), (0, 15), (15, 15), (8, 8)):
                            with self.subTest(layout=key, frame=frame, slot=(c, r)):
                                self.assertEqual(px[ix + dx, iy + dy][3], 255)

    def test_03_player_inventory_and_outer_margins_never_covered(self) -> None:
        for key, spec in self.layouts.items():
            img = render_gui_frame(spec, 0)
            px = img.load()
            clear_from = shelf_png_y(spec.rows) + 1
            for y in range(clear_from, spec.height):
                for x in range(spec.width):
                    with self.subTest(layout=key, x=x, y=y):
                        self.assertEqual(px[x, y][3], 0)
            for x in range(spec.width):
                self.assertEqual(px[x, 0][3], 0)

    def test_04_header_titles_fit_plaque_full_small_font(self) -> None:
        for key, spec in self.layouts.items():
            with self.subTest(layout=key):
                self.assertLessEqual(text_pixel_width(spec.title) + 16, 150)
                for ch in spec.title:
                    if ch == " ":
                        continue
                    rows = _glyph_rows(ch)
                    self.assertIsNotNone(rows, f"Glyph hilang untuk {ch!r}")
                    self.assertLessEqual(len(rows), 5, "Font besar (>5px) tidak boleh dipakai di GUI")

    def test_05_codepoints_have_zero_collision(self) -> None:
        cps = sorted(generate_gui.CODEPOINTS.values())
        expected_cps = len(generate_gui.ANIMATED_LAYOUTS) * 4 + (len(self.layouts) - len(generate_gui.ANIMATED_LAYOUTS))
        self.assertEqual(len(cps), expected_cps)  # 22*4 + 14 = 102
        self.assertEqual(len(cps), 102)
        self.assertEqual(len(cps), len(set(cps)))
        self.assertEqual(cps[0], 0xF000)
        self.assertEqual(cps[-1], 0xF065)
        ranks = json.loads((ROOT / "ranks.json").read_text(encoding="utf-8"))
        base_cp = int(ranks["unicode_page"], 16) << 8
        total = len(ranks["ranks"]) + len(ranks.get("extras", []))
        used_existing = {base_cp + i for i in range(total)}
        self.assertIn(0xE720, used_existing)
        self.assertTrue(used_existing.isdisjoint(set(cps)))
        for cp in cps:
            self.assertFalse(0xE000 <= cp <= 0xEFFF)
            self.assertFalse(0xF800 <= cp <= 0xFFFF)
        # Exact -11px shift verified against live CraftEngine v148 offset-characters table
        self.assertEqual(generate_gui.SHIFT_NEG_11_RAW, "\uf80a")
        ce_cfg = yaml.safe_load((ROOT / "templates" / "CraftEngine-config.v148.ready.yml").read_text(encoding="utf-8"))
        offsets = ce_cfg["image"]["offset-characters"]

        def _cp(v: str) -> int:
            return ord(v) if len(v) == 1 else int(v.removeprefix("\\u"), 16)

        self.assertEqual(_cp(offsets[-11]), 0xF80A)
        self.assertEqual((_cp(offsets[-9]), _cp(offsets[-3])), (0xF808, 0xF802))  # old bug = -9 + -3 = -12px, NOT -11px

    def test_06_animated_item_strips_and_mcmeta_crisp_alpha(self) -> None:
        self.assertEqual(len(ITEM_SPECS), 39)
        for key, spec in ITEM_SPECS.items():
            tex, mcmeta = render_item_texture(key)
            with self.subTest(item=key):
                if spec.animated:
                    self.assertEqual(tex.size, (64, 64 * 8))
                    self.assertEqual(mcmeta, {"animation": {"frametime": 2, "interpolate": False}})
                    f0 = render_item_logical(key, 0).tobytes()
                    f2 = render_item_logical(key, 2).tobytes()
                    self.assertNotEqual(f0, f2, f"{key} tidak berubah antar frame")
                else:
                    self.assertEqual(tex.size, (64, 64))
                    self.assertIsNone(mcmeta)
                # Anti-slop crispness: zero semi-transparent glow pixels
                self.assertTrue(set(tex.getchannel("A").tobytes()).issubset({0, 255}))
        filler = render_item_logical("filler", 0)
        self.assertEqual(set(filler.getchannel("A").tobytes()), {0})
        wave = render_item_logical("wave_filler", 0)
        r_ch, g_ch, b_ch, a_ch = (ch.tobytes() for ch in wave.split())
        for r, g, b, a in zip(r_ch, g_ch, b_ch, a_ch):
            self.assertEqual(a, 255)
            self.assertGreater(b, r + 40)  # cyan water family

    def test_07_gui_frames_animate_and_have_hard_edges(self) -> None:
        for key in generate_gui.ANIMATED_LAYOUTS:
            spec = self.layouts[key]
            frames = [render_gui_frame(spec, f) for f in range(4)]
            with self.subTest(layout=key):
                self.assertEqual(len({im.tobytes() for im in frames}), 4)
                for im in frames:
                    self.assertTrue(set(im.getchannel("A").tobytes()).issubset({0, 255}))

    def test_08_generated_craftengine_yaml_and_textures(self) -> None:
        images = yaml.safe_load((CE_GUI / "configuration" / "images.yml").read_text(encoding="utf-8"))["images"]
        self.assertEqual(len(images), 102)
        for img_id, cfg in images.items():
            with self.subTest(image=img_id):
                self.assertEqual(cfg["font"], "minecraft:default")
                self.assertEqual(cfg["ascent"], 18)
                self.assertGreaterEqual(cfg["height"], cfg["ascent"])
                self.assertTrue(cfg["bedrock"]["ui_image"])
                rel = cfg["file"].split(":", 1)[1]
                self.assertTrue(rel.startswith("font/gui_v39f/"))
                png = CE_GUI / "resourcepack" / "assets" / "cipi_gui" / "textures" / rel
                self.assertTrue(png.is_file())
                import re as _re

                short = img_id.split(":", 1)[1]
                spec = self.layouts[_re.sub(r"_f[123]$", "", short)]
                with Image.open(png) as im:
                    self.assertEqual(im.size, (spec.width, cfg["height"]))

        items_doc = yaml.safe_load((CE_GUI / "configuration" / "items.yml").read_text(encoding="utf-8"))
        self.assertEqual(len(items_doc["items"]), 39)
        self.assertIn("tooltip_display", items_doc["templates"]["cipi_gui:gui_icon"]["data"])
        for item_id, cfg in items_doc["items"].items():
            mat = cfg["arguments"]["material"]
            self.assertRegex(mat, r"^[a-z0-9_]+$")
            name = cfg["arguments"]["name"]
            if name.strip():
                self.assertFalse(has_plain_ascii_letters(name), f"Nama belum full small-caps: {item_id} -> {name}")
            for line in cfg["arguments"]["lore"]:
                self.assertFalse(has_plain_ascii_letters(line), f"Lore belum full small-caps: {item_id} -> {line}")

    def _assert_dm_menu(self, path: Path, commands: list[str], size: int, cp: str) -> None:
        raw = path.read_text(encoding="utf-8")
        self.assertNotIn("<shift:", raw)
        self.assertNotIn("<image:", raw)
        self.assertNotIn("craftengine:", raw)
        self.assertNotIn("craftengine-", raw)
        doc = yaml.safe_load(raw)
        self.assertEqual(doc["open_command"], commands)
        for live_cmd in ("crates", "guide", "shop", "warps", "rtp", "vote", "shopkey", "shopneth", "shopspawner"):
            self.assertNotIn(live_cmd, commands)
        self.assertEqual(doc["size"], size)
        self.assertEqual(doc["pocket-layout"], "classic")
        self.assertTrue(doc["menu_title"].startswith(f"&f\uf80a{cp}"))
        claimed: dict[int, str] = {}
        for item_id, entry in doc["items"].items():
            self.assertTrue(str(entry.get("item_model", "")).startswith("cipi_gui:"), item_id)
            icon = entry["item_model"].split(":", 1)[1]
            self.assertIn(icon, ITEM_SPECS)
            self.assertEqual(entry["material"], ITEM_SPECS[icon].base_material.upper())
            self.assertNotEqual(entry["material"], "AIR")
            slots = entry.get("slots", [entry.get("slot")])
            for s in slots:
                self.assertIsInstance(s, int)
                self.assertNotIn(s, claimed, f"Slot {s} dipakai ganda oleh {claimed.get(s)} & {item_id}")
                claimed[s] = item_id
            if entry.get("display_name", "").strip():
                self.assertFalse(has_plain_ascii_letters(entry["display_name"]), f"display_name bukan small-caps: {item_id}")
            for line in entry.get("lore", []):
                self.assertFalse(has_plain_ascii_letters(line), f"lore bukan small-caps: {item_id} -> {line}")
            for k, v in entry.items():
                if k.endswith("_commands"):
                    for cmd in v:
                        self.assertTrue(ascii_only(cmd), f"Non-ASCII command di {item_id}: {cmd}")
        self.assertEqual(set(claimed), set(range(size)))
        return doc

    def test_09_deluxemenus_hub_has_real_single_slot_buttons(self) -> None:
        p = ROOT / "build" / "cipi-gui-pack" / "DeluxeMenus" / "gui_menus" / "cipi_nautical_menu.yml"
        doc = self._assert_dm_menu(p, ["cipimenu", "menum", "menu"], 54, "\uf000")
        expected = {
            10: ("compass", "[openmenu] warps"),
            12: ("rtp", "[openmenu] rtp"),
            14: ("skill", "[player] skills"),
            16: ("crate", "[openmenu] cipicrate"),
            20: ("shop", "[player] shop"),
            22: ("pearl", "[openmenu] socials"),
            24: ("spawner", "[openmenu] shopspawner"),
            28: ("vote", "[openmenu] vote"),
            30: ("book", "[openmenu] guide"),
            32: ("chat", "[openmenu] rules"),
            34: ("discord", "[openmenu] socials"),
            38: ("profile", "[openmenu] stats"),
            40: ("settings", "[openmenu] settings"),
            42: ("shard", "[player] shards"),
            45: ("coin", "[player] shop"),
            53: ("close", "[close]"),
        }
        self.assertEqual(len(expected), 16)
        for slot, (icon, command) in expected.items():
            item = doc["items"][f"button_{slot}"]
            self.assertEqual(item["slot"], slot)
            self.assertEqual(item["item_model"], f"cipi_gui:{icon}")
            self.assertEqual(item["left_click_commands"][0], command)
            self.assertNotIn("slots", item, "Tombol utama harus satu slot asli, bukan overlay span")
            self.assertNotIn("hide_tooltip", item, "Tombol utama harus menampilkan tooltip saat hover")
        self.assertFalse(any(key.startswith(("card_", "nav_")) for key in doc["items"]))
        filler_slots = doc["items"]["filler_background"]["slots"]
        self.assertEqual(set(filler_slots), set(range(54)) - set(expected))
        self.assertFalse(doc["items"]["filler_background"].get("left_click_commands"))

        spec = self.layouts["menu_main"]
        self.assertEqual(spec.theme, "merchant")
        self.assertEqual(spec.decor, "captain_hub")
        self.assertFalse(spec.overhang_reef)
        self.assertEqual(spec.width, 182)
        self.assertFalse(spec.scenes, "Hub tidak menggunakan kolase kartu ilustrasi")
        self.assertEqual(set(spec.slot_accents), {(1, 1), (3, 1), (5, 1), (7, 1), (2, 2), (4, 2), (6, 2),
                                                  (1, 3), (3, 3), (5, 3), (7, 3), (2, 4), (4, 4), (6, 4)})
        self.assertEqual(spec.bar_wells, {(0, 5): "gold", (8, 5): "rose"})

    def test_10_apply_cipi_gui_preserves_logic_and_detects_esgui_overflow(self) -> None:
        # Layout heuristics: 3-row crates -> Kraken; dense 6-row main -> generic_6
        self.assertEqual(
            pick_dm_layout("crates", {"size": 27, "open_command": ["crates"]}),
            "cipi_gui:menu_crate",
        )
        dense_items = {
            f"b{i}": {"material": "DIAMOND", "slot": i, "display_name": "&bBuy", "left_click_commands": ["[player] shop"]}
            for i in range(14)
        }
        self.assertEqual(
            pick_dm_layout("menu", {"size": 54, "open_command": ["menu"], "items": dense_items}),
            "cipi_gui:generic_6",
        )
        self.assertEqual(
            pick_dm_layout("menu", {"size": 54, "open_command": ["menu"], "items": {}}),
            "cipi_gui:menu_main",
        )

        with tempfile.TemporaryDirectory() as tmp:
            plugins = Path(tmp) / "plugins"
            out = Path(tmp) / "patched"
            dm_menus = plugins / "DeluxeMenus" / "gui_menus"
            es_shops = plugins / "EconomyShopGUI" / "shops"
            dm_menus.mkdir(parents=True)
            es_shops.mkdir(parents=True)

            (plugins / "DeluxeMenus" / "config.yml").write_text(
                "debug: LOW\nsuppress_default_italics: false\n", encoding="utf-8"
            )
            dm_doc = {
                "menu_title": "&8Kunci Crate",
                "open_command": ["shopkey"],
                "size": 36,
                "open_requirement": {
                    "requirements": {"perm": {"type": "has permission", "permission": "cipi.key"}}
                },
                "items": {
                    "bg": {
                        "material": "GRAY_STAINED_GLASS_PANE",
                        "custom_model_data": 1001,
                        "slots": list(range(0, 27)),
                        "display_name": "&r",
                    },
                    "nether": {
                        "material": "MAGMA_CREAM",
                        "slot": 13,
                        "display_name": "&cNether Shop",
                        "lore": ["&#64748BPrice: &#86EFAC$%vault_eco_balance_formatted%", "&7Klik untuk belanja!"],
                        "left_click_commands": ["[player] shopneth", "[sound] UI_BUTTON_CLICK"],
                        "click_requirement": {
                            "requirements": {"money": {"type": "has money", "amount": 500}}
                        },
                    },
                    "exit": {
                        "material": "BARRIER",
                        "slot": 31,
                        "display_name": "&cTutup",
                        "left_click_commands": ["[close]"],
                    },
                },
            }
            (dm_menus / "shopkey.yml").write_text(yaml.safe_dump(dm_doc, sort_keys=False), encoding="utf-8")
            es_doc = {
                "title": "&8Test Shop",
                "size": 18,
                "pages": {
                    1: {
                        "size": 18,
                        "items": {
                            "diamond": {"slot": 20, "material": "DIAMOND", "buy": 1250.0, "sell": 850.0}
                        },
                    }
                },
            }
            (es_shops / "Test.yml").write_text(yaml.safe_dump(es_doc, sort_keys=False), encoding="utf-8")
            original_dm = (dm_menus / "shopkey.yml").read_bytes()

            proc = subprocess.run(
                [sys.executable, str(ROOT / "tools" / "apply_cipi_gui.py"), "--plugins", str(plugins), "--out", str(out)],
                capture_output=True,
                text=True,
                check=True,
            )
            summary = json.loads(proc.stdout)
            self.assertEqual((dm_menus / "shopkey.yml").read_bytes(), original_dm)

            patched_dm = yaml.safe_load((out / "DeluxeMenus" / "gui_menus" / "shopkey.yml").read_text(encoding="utf-8"))
            self.assertEqual(patched_dm["menu_title"], "&f%shift_raw_-11%%image_raw_cipi_gui:menu_store%")
            self.assertEqual(patched_dm["open_command"], ["shopkey"])
            self.assertEqual(patched_dm["open_requirement"], dm_doc["open_requirement"])
            self.assertEqual(patched_dm["items"]["bg"]["material"], "GRAY_STAINED_GLASS_PANE")
            self.assertEqual(patched_dm["items"]["bg"]["item_model"], "cipi_gui:filler")
            self.assertNotIn("custom_model_data", patched_dm["items"]["bg"])
            self.assertTrue(patched_dm["items"]["bg"]["hide_tooltip"])
            self.assertEqual(patched_dm["items"]["nether"]["material"], "MAGMA_CREAM")
            self.assertEqual(patched_dm["items"]["nether"]["item_model"], "cipi_gui:nether")
            self.assertEqual(patched_dm["items"]["nether"]["display_name"], "&cɴᴇᴛʜᴇʀ ꜱʜᴏᴘ")
            self.assertEqual(
                patched_dm["items"]["nether"]["lore"],
                ["&#64748Bᴘʀɪᴄᴇ: &#86EFAC$%vault_eco_balance_formatted%", "&7ᴋʟɪᴋ ᴜɴᴛᴜᴋ ʙᴇʟᴀɴᴊᴀ!"],
            )
            self.assertEqual(
                patched_dm["items"]["nether"]["left_click_commands"],
                ["[player] shopneth", "[sound] UI_BUTTON_CLICK"],
            )
            self.assertEqual(
                patched_dm["items"]["nether"]["click_requirement"],
                dm_doc["items"]["nether"]["click_requirement"],
            )
            self.assertEqual(patched_dm["items"]["exit"]["material"], "BARRIER")
            self.assertEqual(patched_dm["items"]["exit"]["item_model"], "cipi_gui:close")
            self.assertEqual(patched_dm["items"]["exit"]["left_click_commands"], ["[close]"])

            dm_cfg = yaml.safe_load((out / "DeluxeMenus" / "config.yml").read_text(encoding="utf-8"))
            self.assertTrue(dm_cfg["suppress_default_italics"])

            patched_es = yaml.safe_load((out / "EconomyShopGUI" / "shops" / "Test.yml").read_text(encoding="utf-8"))
            self.assertEqual(patched_es["pages"], es_doc["pages"])
            self.assertTrue(patched_es["title"].startswith("&f%shift_raw_-11%%image_raw_cipi_gui:"))
            self.assertTrue(any("Test.yml" in w for w in summary["warnings"]))

    def test_11_esgui_snippet_has_27_36_54_variants(self) -> None:
        p = ROOT / "build" / "cipi-gui-pack" / "EconomyShopGUI" / "cipi-esgui-snippet.yml"
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        self.assertIn("main_sections_27", doc["title_papi"])
        self.assertIn("main_sections_36", doc["title_papi"])
        self.assertIn("shop_page_54", doc["title_papi"])
        for v in doc["title_papi"].values():
            self.assertTrue(v.startswith("&f%shift_raw_-11%%image_raw_cipi_gui:"))
        for k, v in doc["nav_items_item_model"].items():
            if "item-model" in v:
                icon_id = v["item-model"].split(":", 1)[1]
                self.assertIn(icon_id, ITEM_SPECS, f"{k} item-model tidak terdaftar di CraftEngine items.yml")

        # Live patched ESGUI nav-bars must use CE item IDs (assets/cipi_gui/items/<id>.json)
        es_cfg = yaml.safe_load((ROOT / "build" / "cipi-gui-pack" / "Live-Patched" / "EconomyShopGUI" / "config.yml").read_text(encoding="utf-8"))
        nav_count = 0
        for bar in ("main-menu-nav-bar", "shops-nav-bar", "transaction-screens-nav-bar"):
            for entry in es_cfg[bar]["items"].values():
                if "item-model" in entry:
                    self.assertTrue(entry["item-model"].startswith("cipi_gui:"))
                    icon_id = entry["item-model"].split(":", 1)[1]
                    self.assertIn(icon_id, ITEM_SPECS, f"{bar} item-model {entry['item-model']} bukan ID item CE valid")
                    nav_count += 1
        self.assertGreaterEqual(nav_count, 10)

    def test_12_deterministic_rebuild_bit_identical(self) -> None:
        artifacts = [
            ROOT / "dist" / "CipiSMP-Nautical-GUI-Pack-v3.9.zip",
            ROOT / "dist" / "CipiSMP-CE-GUI-Only-v3.9.zip",
            ROOT / "dist" / "preview-gui-main-menu.png",
            ROOT / "dist" / "preview-gui-crate.png",
            ROOT / "dist" / "preview-gui-shop.png",
            ROOT / "dist" / "preview-gui-store.png",
            ROOT / "dist" / "preview-gui-guide.png",
            ROOT / "dist" / "preview-gui-missions.png",
            ROOT / "dist" / "preview-gui-warps.png",
            ROOT / "dist" / "preview-gui-auraskills.png",
            ROOT / "dist" / "preview-hud-captain.png",
            ROOT / "dist" / "preview-gui-animated.gif",
            ROOT / "dist" / "preview-gui-icons.png",
            ROOT / "dist" / "gui-codepoints.md",
            ROOT / "dist" / "CipiSMP-Live-Configs-Patched-v3.9.zip",
            ROOT / "dist" / "CipiSMP-Full-Plugins-Unarchive-v3.9.zip",
            ROOT / "dist" / "CipiSMP-BetterHud-Addon-v4.0.zip",
            ROOT / "dist" / "live-patch-report.json",
        ]
        before = {p.name: sha256(p) for p in artifacts}
        generate_gui.main()
        after = {p.name: sha256(p) for p in artifacts}
        self.assertEqual(before, after)

    def test_13_vanilla_container_reskins_java_and_bedrock_geometry(self) -> None:
        mc_dir = CE_GUI / "resourcepack" / "assets" / "minecraft"
        gen_path = mc_dir / "textures" / "gui" / "container" / "generic_54.png"
        inv_path = mc_dir / "textures" / "gui" / "container" / "inventory.png"
        self.assertTrue(gen_path.is_file())
        self.assertTrue(inv_path.is_file())
        for loc in ("en_us.json", "id_id.json"):
            self.assertEqual(
                json.loads((mc_dir / "lang" / loc).read_text(encoding="utf-8")),
                {"container.inventory": ""},
            )

        gen = render_generic_54()
        self.assertEqual(gen.size, (256, 256))
        gpx = gen.load()
        self.assertTrue(set(gen.getchannel("A").tobytes()).issubset({0, 255}))
        for r in range(3):
            for c in range(9):
                for dx, dy in ((2, 2), (8, 8), (14, 14)):
                    rr, gg, bb, aa = gpx[8 + 18 * c + dx, 141 + 18 * r + dy]
                    self.assertEqual(aa, 255)
                    self.assertGreater(bb, rr + 40)
        for c in range(9):
            rr, gg, bb, aa = gpx[8 + 18 * c + 8, 199 + 8]
            self.assertEqual(aa, 255)
            self.assertGreater(bb, rr + 40)
        for nx, ny in ((0, 218), (1, 218), (0, 219), (1, 219), (175, 218), (174, 218), (10, 221)):
            self.assertEqual(gpx[nx, ny][3], 0, f"Stray pixel at generic_54 {(nx, ny)}")

        # Compositing each custom glyph over real generic_54 leaves zero vanilla bleed
        for key, spec in self.layouts.items():
            cont = crop_generic_54(gen, spec.rows)
            self.assertEqual(cont.size, (176, 114 + 18 * spec.rows))
            cont.alpha_composite(render_gui_frame(spec, 0), (-3, -5))
            cpx = cont.load()
            for y in range(2, 16):
                for x in (0, 1, 2, 174, 175):
                    with self.subTest(layout=key, corner=(x, y)):
                        self.assertEqual(cpx[x, y][3], 255)

        inv = render_survival_inventory()
        self.assertEqual(inv.size, (256, 256))
        ipx = inv.load()
        points = (
            [(8, 8 + 18 * i) for i in range(4)]
            + [(98, 18), (116, 18), (98, 36), (116, 36), (154, 28), (80, 62)]
            + [(8 + 18 * c, 84 + 18 * r) for r in range(3) for c in range(9)]
            + [(8 + 18 * c, 142) for c in range(9)]
        )
        for x, y in points:
            self.assertEqual(ipx[x + 7, y + 7][3], 255)
        for nx, ny in ((0, 164), (0, 165), (1, 165), (175, 164), (175, 165), (174, 165)):
            self.assertEqual(ipx[nx, ny][3], 0, f"Stray corner pixel at inventory {(nx, ny)}")

        # v4.0 warm vanilla collection: crafting_table + furnace family (exact vanilla slot UVs)
        from tools.nautical_gui import render_crafting_table, render_furnace_container

        craft = render_crafting_table()
        self.assertTrue((mc_dir / "textures" / "gui" / "container" / "crafting_table.png").is_file())
        self.assertEqual(craft.size, (256, 256))
        self.assertTrue(set(craft.getchannel("A").tobytes()).issubset({0, 255}))
        cpx2 = craft.load()
        for r in range(3):
            for c in range(3):
                self.assertEqual(cpx2[30 + 18 * c + 7, 17 + 18 * r + 7][3], 255)
        for x, y in [(124, 35)] + [(8 + 18 * c, 84 + 18 * r) for r in range(3) for c in (0, 4, 8)] + [(8, 142), (152, 142)]:
            self.assertEqual(cpx2[x + 7, y + 7][3], 255)
        for furn in ("furnace", "blast_furnace", "smoker"):
            self.assertTrue((mc_dir / "textures" / "gui" / "container" / f"{furn}.png").is_file(), furn)
            fim = render_furnace_container(furn)
            self.assertEqual(fim.size, (256, 256))
            self.assertTrue(set(fim.getchannel("A").tobytes()).issubset({0, 255}))
            fpx = fim.load()
            for x, y in ((56, 17), (56, 53), (116, 35), (80, 142)):
                self.assertEqual(fpx[x + 7, y + 7][3], 255, (furn, x, y))

    def test_14_small_caps_converter_preserves_colors_and_papi(self) -> None:
        self.assertEqual(to_small_caps("&#F472B6&lStore Cipi"), "&#F472B6&lꜱᴛᴏʀᴇ ᴄɪᴘɪ")
        self.assertEqual(to_small_caps("&7&k&l&m&n&o&rTes"), "&7&k&l&m&n&o&rᴛᴇѕ")
        self.assertEqual(
            to_small_caps("Saldo: $%vault_eco_balance_formatted% di %world%"),
            "ꜱᴀʟᴅᴏ: $%vault_eco_balance_formatted% ᴅɪ %world%",
        )
        self.assertEqual(
            to_small_caps("Diskon 30% semua rank & item"),
            "ᴅɪѕᴋᴏɴ 30% ѕᴇᴍᴜᴀ ʀᴀɴᴋ & ɪᴛᴇᴍ",
        )
        self.assertFalse(has_plain_ascii_letters("<!i>&#64748Bʀᴀɴᴋ: %luckperms_prefix%"))
        self.assertTrue(has_plain_ascii_letters("&#64748BRank: %luckperms_prefix%"))

    def test_15_live_patched_configs_preserve_logic_prices_and_slots(self) -> None:
        import re as _re

        live = ROOT / "live-configs"
        patched = ROOT / "build" / "cipi-gui-pack" / "Live-Patched"

        dm_cfg = yaml.safe_load((patched / "DeluxeMenus" / "config.yml").read_text(encoding="utf-8"))
        orig_cfg = yaml.safe_load((live / "DeluxeMenus" / "config.yml").read_text(encoding="utf-8"))
        self.assertTrue(dm_cfg["suppress_default_italics"])
        for k, v in orig_cfg["gui_menus"].items():
            self.assertEqual(dm_cfg["gui_menus"][k], v)
        self.assertEqual(dm_cfg["gui_menus"]["cipimenu"]["file"], "cipi_nautical_menu.yml")
        self.assertEqual(dm_cfg["gui_menus"]["cipicrate"]["file"], "cipi_nautical_crate.yml")

        dm_files = sorted((live / "DeluxeMenus" / "gui_menus").glob("*.yml"))
        self.assertEqual(len(dm_files), 11)
        for f in dm_files:
            with self.subTest(dm_file=f.name):
                orig = yaml.safe_load(f.read_text(encoding="utf-8"))
                new = yaml.safe_load((patched / "DeluxeMenus" / "gui_menus" / f.name).read_text(encoding="utf-8"))
                self.assertEqual(new["size"], orig["size"])
                self.assertEqual(new["open_command"], orig["open_command"])
                self.assertEqual(new.get("register_command"), orig.get("register_command"))
                m = _re.search(r"%image_raw_cipi_gui:([a-z0-9_]+)%", new["menu_title"])
                self.assertIsNotNone(m)
                self.assertEqual(self.layouts[m.group(1)].rows, orig["size"] // 9)
                self.assertTrue(new["menu_title"].startswith("&f%shift_raw_-11%"))

                lay = self.layouts[m.group(1)]
                wells = set(lay.slot_accents) | set(lay.bar_wells)
                claimed: dict[object, str] = {}
                for iid, entry in new["items"].items():
                    model_id = str(entry.get("item_model", ""))
                    if "STAINED_GLASS_PANE" in str(entry["material"]).upper():
                        self.assertIn(
                            model_id, ("cipi_gui:filler", "cipi_gui:wave_filler"),
                            f"{f.name}:{iid} kaca belum transparan",
                        )
                    self.assertFalse(str(entry["material"]).lower().startswith("craftengine-"), f"{f.name}:{iid}")
                    is_fill = model_id == "cipi_gui:filler"
                    raw = entry.get("slots", [entry.get("slot")])
                    for s in raw if isinstance(raw, list) else [raw]:
                        self.assertNotIn(s, claimed, f"{f.name} slot {s} tabrakan {claimed.get(s)} & {iid}")
                        claimed[s] = iid
                        if not is_fill and isinstance(s, int):
                            self.assertIn((s % 9, s // 9), wells, f"{f.name}:{iid} slot {s} tidak punya bingkai di {lay.key}")
                    if entry.get("display_name", "").strip():
                        self.assertFalse(has_plain_ascii_letters(entry["display_name"]), f"{f.name}:{iid} name")
                    for line in entry.get("lore", []):
                        if isinstance(line, str):
                            self.assertFalse(has_plain_ascii_letters(line), f"{f.name}:{iid} lore -> {line}")
                    for cmd in item_commands(entry):
                        if not cmd.strip().lower().startswith("[message]"):
                            self.assertTrue(ascii_only(cmd), f"{f.name}:{iid} non-ASCII cmd {cmd}")

                hub_subs = {"guide", "warps", "rtp", "rules", "settings", "stats", "vote", "socials"}
                guide_links = {"warps": "[openmenu] warps", "rtp": "[openmenu] rtp", "discord": "[openmenu] socials"}
                for iid, o_entry in orig["items"].items():
                    n_entry = new["items"][iid]
                    o_cmds = item_commands(o_entry)
                    n_cmds = item_commands(n_entry)
                    if iid == "back" and f.stem in hub_subs:
                        # Intentional hub wiring: '[close]' -> '[openmenu] cipimenu' + arrow icon
                        self.assertEqual([c.lower() for c in o_cmds if not c.lower().startswith("[sound]")], ["[close]"])
                        self.assertEqual(n_cmds, ["[openmenu] cipimenu", "[sound] UI_BUTTON_CLICK"])
                        self.assertEqual(n_entry["material"], "SPECTRAL_ARROW")
                        self.assertEqual(n_entry["item_model"], "cipi_gui:back")
                    elif f.stem == "guide" and iid in guide_links:
                        self.assertEqual(n_cmds, [guide_links[iid]])
                    else:
                        self.assertEqual(n_cmds, o_cmds, f"{f.name}:{iid} commands berubah")
                    if "click_requirement" in o_entry:
                        self.assertEqual(n_entry["click_requirement"], o_entry["click_requirement"])
                    if "slot" in o_entry:
                        self.assertEqual(n_entry.get("slot"), o_entry["slot"], f"{f.name}:{iid} slot berubah")
                    if item_commands(o_entry) and any(
                        t in " ".join(item_commands(o_entry)).lower()
                        for t in ("[takemoney]", "eco take ", "cratekey give ")
                    ):
                        # Paid product items keep their recognizable vanilla material
                        self.assertEqual(n_entry["material"], o_entry["material"])

                if f.name == "rtp.yml":
                    self.assertEqual(new["items"]["nether"]["slot"], 11)
                    self.assertEqual(new["items"]["the_end"]["slot"], 15)
                    self.assertEqual(new["items"]["overworld"]["left_click_commands"], orig["items"]["overworld"]["left_click_commands"])

        # Global [openmenu] link integrity: every target resolves to a registered gui_menus key
        registered = set(dm_cfg["gui_menus"])
        for f in sorted((patched / "DeluxeMenus" / "gui_menus").glob("*.yml")):
            doc = yaml.safe_load(f.read_text(encoding="utf-8"))
            for iid, entry in doc["items"].items():
                for cmd in item_commands(entry):
                    m_open = _re.match(r"^\[openmenu\]\s*([^\s;]+)", cmd.strip(), _re.IGNORECASE)
                    if m_open:
                        self.assertIn(m_open.group(1), registered, f"{f.name}:{iid} target {m_open.group(1)} tidak terdaftar")
        hub = yaml.safe_load((patched / "DeluxeMenus" / "gui_menus" / "cipi_nautical_menu.yml").read_text(encoding="utf-8"))
        self.assertIn("menu", hub["open_command"])

        # Opt-out flags preserve original '[close]' back buttons & skip '/menu' alias
        with tempfile.TemporaryDirectory() as tmp:
            out_opt = Path(tmp) / "optout"
            patch_plugins(live, out_opt, install_hub=True, add_rtp_worlds=True, wire_hub=False, menu_alias=False)
            g_opt = yaml.safe_load((out_opt / "DeluxeMenus" / "gui_menus" / "guide.yml").read_text(encoding="utf-8"))
            self.assertEqual(item_commands(g_opt["items"]["back"]), ["[close]"])
            self.assertEqual(item_commands(g_opt["items"]["warps"]), ["[player] warps"])
            h_opt = yaml.safe_load((out_opt / "DeluxeMenus" / "gui_menus" / "cipi_nautical_menu.yml").read_text(encoding="utf-8"))
            self.assertEqual(h_opt["open_command"], ["cipimenu", "menum"])

        # EconomyShopGUI: prices, slots, gui-rows, stack sizes & buy/sell material 100% identical,
        # AND every live button/product lands inside an explicit framed well of matching row height!
        es_orig_cfg = yaml.safe_load((live / "EconomyShopGUI" / "config.yml").read_text(encoding="utf-8"))
        es_new_cfg = yaml.safe_load((patched / "EconomyShopGUI" / "config.yml").read_text(encoding="utf-8"))

        for f in sorted((live / "EconomyShopGUI" / "shops").glob("*.yml")):
            with self.subTest(esgui_shop=f.name):
                orig = yaml.safe_load(f.read_text(encoding="utf-8"))
                pf = patched / "EconomyShopGUI" / "shops" / f.name
                new = yaml.safe_load(pf.read_text(encoding="utf-8")) if pf.is_file() else orig
                self.assertEqual("title" in new, "title" in orig, f"{f.name} tidak boleh disuntikkan title palsu")
                sec_new = yaml.safe_load((patched / "EconomyShopGUI" / "sections" / f.name).read_text(encoding="utf-8"))
                lay = self.layouts[_re.search(r"image_raw_cipi_gui:([a-z0-9_]+)%", sec_new["title"]).group(1)]
                # ESGUI pages.*.gui-rows: 3 = 27 content slots + 1 nav row = 4 total rows (36).
                self.assertEqual(lay.rows, 4, f"{f.name} tinggi layout != 3 konten + 1 nav live")
                for pg, pdoc in orig["pages"].items():
                    n_page = new["pages"][pg]
                    if "gui-rows" in pdoc:
                        self.assertEqual(n_page.get("gui-rows"), pdoc["gui-rows"])
                    else:
                        self.assertEqual(n_page.get("gui-rows"), 3, f"{f.name}:{pg} gui-rows otomatis")
                    cap = n_page["gui-rows"] * 9
                    for iid, o_item in pdoc["items"].items():
                        self.assertLessEqual(o_item["slot"], cap, f"{f.name}:{pg}:{iid} masih out of range")
                        n_item = new["pages"][pg]["items"][iid]
                        for key in ("slot", "buy", "sell", "stack-size"):
                            if key in o_item:
                                self.assertEqual(n_item.get(key), o_item[key], f"{f.name}:{pg}:{iid}:{key}")
                        if str(o_item.get("type", "")).lower() != "dummy":
                            self.assertEqual(n_item["material"], o_item["material"])
                            s0 = o_item["slot"] - 1  # 1-indexed in shops/*.yml
                            self.assertIn((s0 % 9, s0 // 9), lay.slot_accents, f"{f.name}:{pg}:{iid} di luar bingkai {lay.key}")
                            if "name" in o_item:
                                self.assertFalse(has_plain_ascii_letters(n_item["name"]))

        main_lay = self.layouts["shop_sections"]
        self.assertEqual(main_lay.rows, 4)  # main-menu.gui-rows: 3 (27 content) + 1 nav row
        for f in sorted((live / "EconomyShopGUI" / "sections").glob("*.yml")):
            orig = yaml.safe_load(f.read_text(encoding="utf-8"))
            new = yaml.safe_load((patched / "EconomyShopGUI" / "sections" / f.name).read_text(encoding="utf-8"))
            self.assertEqual(new["slot"], orig["slot"])
            self.assertEqual(new["enable"], orig["enable"])
            self.assertEqual(new["fill-item"]["material"], "AIR")
            self.assertIn("shop_category_4", new["title"])
            s0 = orig["slot"] - 1  # 1-indexed on /shop main menu
            self.assertIn((s0 % 9, s0 // 9), main_lay.slot_accents, f"{f.stem} kategori di luar bingkai /shop utama")

        def _check_nav(bar_name: str, lay) -> None:
            for k, entry in es_new_cfg[bar_name]["items"].items():
                o_entry = es_orig_cfg[bar_name]["items"][k]
                omat = str(o_entry.get("material", "")).upper()
                if "STAINED_GLASS_PANE" in omat and "action" not in o_entry:
                    self.assertEqual(entry["material"], "AIR")
                    continue
                if omat == "AIR":
                    continue
                pos1 = entry.get("slot", k)
                self.assertIsInstance(pos1, int)
                self.assertIn(((pos1 - 1) % 9, lay.rows - 1), lay.bar_wells, f"{bar_name}:{k} tanpa bingkai di {lay.key}")

        _check_nav("main-menu-nav-bar", main_lay)
        _check_nav("shops-nav-bar", self.layouts["shop_category_4"])
        _check_nav("sellgui-nav-bar", self.layouts["sellgui"])
        self.assertEqual(es_new_cfg["main-menu"]["fill-item"]["enable"], False)

        conf = self.layouts["confirm"]
        conf_wells = set(conf.slot_accents) | set(conf.bar_wells)
        for scr in ("buy-screen", "sell-screen", "buy-stacks-screen"):
            self.assertEqual(es_new_cfg[scr]["menu-size"], es_orig_cfg[scr]["menu-size"])
            for k, o_entry in es_orig_cfg[scr]["items"].items():
                if _is_pure_esgui_filler(o_entry):
                    self.assertNotIn(k, es_new_cfg[scr]["items"], f"{scr}:{k} filler harus dihapus, bukan AIR")
                    continue
                entry = es_new_cfg[scr]["items"][k]
                self.assertNotEqual(str(entry.get("material", "")).upper(), "AIR", f"{scr}:{k}")
                self.assertEqual(entry.get("slot"), o_entry.get("slot"))
                self.assertEqual(entry.get("action"), o_entry.get("action"))
                self.assertEqual(entry.get("type"), o_entry.get("type"))
                self.assertEqual(entry.get("stack-size"), o_entry.get("stack-size"))
                if not entry.get("action"):
                    continue
                s0 = entry["slot"]  # 0-indexed in buy/sell/stacks screens!
                self.assertIn((s0 % 9, s0 // 9), conf_wells, f"{scr}:{k} slot {s0} tanpa bingkai confirm")
        for k, entry in es_new_cfg["transaction-screens-nav-bar"]["items"].items():
            s0 = 9 * (conf.rows - 1) + (entry["slot"] - 1)  # 1-indexed nav on bottom row -> 21 & 22
            self.assertIn((s0 % 9, s0 // 9), conf.bar_wells)

        lang = yaml.safe_load((patched / "EconomyShopGUI" / "LanguageFiles" / "lang-en.yml").read_text(encoding="utf-8"))
        self.assertIn("%image_raw_cipi_gui:shop_sections%", lang["inventory-main-shop-title"])
        self.assertIn("sellgui", lang["inventory-sellgui-title"])
        self.assertIn("confirm", lang["inventory-howmuchbuy-title"])

    def test_16_reef_overhang_and_missions_finials(self) -> None:
        # Only the store and tall missions scroll intentionally extend beyond the native chest.
        for key in ("menu_store", "missions_6"):
            spec = self.layouts[key]
            self.assertTrue(spec.overhang_reef)
            im = render_gui_frame(spec, 1)
            px = im.load()
            # Reef occupies outer strip x>=176; header finial stays on post (<=179)
            reef_pixels = [(x, y) for y in range(shelf_png_y(spec.rows) + 1) for x in range(176, 214) if px[x, y][3] > 0]
            self.assertGreater(len(reef_pixels), 250)
            # Finial band y=1..9 must never extend past the right post (x<=179) on any layout
            for x in range(180, 214):
                for y in range(1, 9):
                    self.assertEqual(px[x, y][3], 0, f"{key}: header melebar keluar tiang di {(x, y)}")

        hub = render_gui_frame(self.layouts["menu_main"], 0)
        self.assertEqual(hub.size, (182, self.layouts["menu_main"].height))
        for key in ("missions", "missions_6"):
            im = render_gui_frame(self.layouts[key], 0)
            px = im.load()
            # Both gold finials exposed at y=8 (above plaque starting y=10)
            left_gold = sum(1 for x in range(2, 11) if px[x, 8][3] == 255 and px[x, 8][0] > 150)
            right_gold = sum(1 for x in range(171, 180) if px[x, 8][3] == 255 and px[x, 8][0] > 150)
            self.assertGreaterEqual(left_gold, 4, f"{key} finial kiri tertutup")
            self.assertGreaterEqual(right_gold, 4, f"{key} finial kanan tertutup")

    def test_17_hand_placed_icons_have_clean_outlines_and_margins(self) -> None:
        """Anti-'AI-slop' contract: explicit 16x16 pixel grids, no jagged auto-outlines."""
        from collections import deque

        from tools.gui_icons import INK_ICON

        symmetric_f0 = {
            "pearl", "compass", "rtp", "crate", "nether", "spawner", "vote", "discord",
            "coin", "shard", "profile", "shop", "close", "confirm_no", "settings",
            "trophy", "heart", "clock", "skull",
            "anchor", "skill", "mana", "sort",
        }
        for key, spec in ITEM_SPECS.items():
            if key in ("filler", "wave_filler"):
                continue
            for f in range(8):
                with self.subTest(icon=key, frame=f):
                    im = render_item_logical(key, f)
                    px = im.load()
                    opaque = {(x, y) for y in range(16) for x in range(16) if px[x, y][3] == 255}
                    self.assertTrue(opaque, f"{key} f{f} kosong")
                    # 1px safe margin on all four edges (never clipped by 16x16 item frame)
                    for x, y in opaque:
                        self.assertTrue(1 <= x <= 14 and 1 <= y <= 14, f"{key} f{f} keluar margin di {(x, y)}")
                    # Single 4-connected silhouette: zero stray/detached pixels
                    start = next(iter(opaque))
                    seen = {start}
                    q = deque([start])
                    while q:
                        cx, cy = q.popleft()
                        for nb in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                            if nb in opaque and nb not in seen:
                                seen.add(nb)
                                q.append(nb)
                    self.assertEqual(seen, opaque, f"{key} f{f} punya piksel terlepas")
                    # Every pixel orthogonally bordering transparency MUST be dark ink outline
                    for x, y in opaque:
                        if px[x, y][:3] == INK_ICON[:3]:
                            continue
                        for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                            self.assertIn(nb, opaque, f"{key} f{f} outline bocor di {(x, y)}")
                    if f == 0 and key in symmetric_f0:
                        # Geometric symmetry: silhouette & 1px ink outline mirror exactly;
                        # interior shading keeps deliberate top-left light / bottom-right shade.
                        for y in range(16):
                            for x in range(16):
                                m_x = (15 - x, y) in opaque
                                self.assertEqual((x, y) in opaque, m_x, f"{key} siluet asimetris di {(x, y)}")
                                if (x, y) in opaque:
                                    self.assertEqual(
                                        px[x, y][:3] == INK_ICON[:3],
                                        px[15 - x, y][:3] == INK_ICON[:3],
                                        f"{key} outline asimetris di {(x, y)}",
                                    )

    def test_18_full_plugins_zip_unarchives_directly_into_plugins(self) -> None:
        """One-click testing ZIP: root == plugins/, no Live-Patched wrapper, new icons inside."""
        import io
        import zipfile

        zpath = ROOT / "dist" / "CipiSMP-Full-Plugins-Unarchive-v3.9.zip"
        self.assertTrue(zpath.is_file())
        with zipfile.ZipFile(zpath) as zf:
            names = set(zf.namelist())
            tops = {n.split("/")[0] for n in names}
            self.assertEqual(
                tops,
                {
                    "CraftEngine", "DeluxeMenus", "EconomyShopGUI", "AuraSkills", "TAB", "LuckPerms",
                    "Essentials", "Geyser-Spigot", "diagnosa-pack.py", "README-DEPLOY.txt",
                    "MULAI-TESTING.txt",
                },
            )
            for n in names:
                self.assertFalse(n.startswith(("Live-Patched/", "ItemsAdder/")), n)
                self.assertNotIn("skincache.yml", n)
                self.assertNotIn("Essentials/motd.txt", n)
                self.assertNotIn("CraftEngine/config.yml", n)
                self.assertFalse(n.endswith((".db", ".jar")), n)

            # GUI v3.9 pack + Ranks v3.8 pack both directly under CraftEngine/resources/
            items_doc = yaml.safe_load(zf.read("CraftEngine/resources/cipi_gui/configuration/items.yml"))
            images_doc = yaml.safe_load(zf.read("CraftEngine/resources/cipi_gui/configuration/images.yml"))
            self.assertEqual(len(items_doc["items"]), 39)
            self.assertEqual(len(images_doc["images"]), 102)
            self.assertIn(
                "CraftEngine/resources/cipi_ranks/resourcepack/assets/minecraft/font/default.json",
                names,
            )
            self.assertIn("CraftEngine/config.v148.ready.yml", names)

            # The settings icon strip inside the full ZIP is pixel-identical to the new grid renderer
            strip, _ = render_item_texture("settings")
            buf = io.BytesIO()
            strip.save(buf, format="PNG")
            with Image.open(io.BytesIO(buf.getvalue())) as expected, zf.open(
                "CraftEngine/resources/cipi_gui/resourcepack/assets/cipi_gui/textures/item/gui/settings.png"
            ) as actual_f:
                actual = Image.open(actual_f)
                self.assertEqual(actual.size, expected.size)
                self.assertEqual(actual.convert("RGBA").tobytes(), expected.convert("RGBA").tobytes())

            # DeluxeMenus: config registers all 13 menus; every menu uses classic pocket layout
            dm_cfg = yaml.safe_load(zf.read("DeluxeMenus/config.yml"))
            self.assertTrue(dm_cfg["suppress_default_italics"])
            self.assertEqual(len(dm_cfg["gui_menus"]), 13)
            dm_menus = [n for n in names if n.startswith("DeluxeMenus/gui_menus/") and n.endswith(".yml")]
            self.assertEqual(len(dm_menus), 13)
            for n in dm_menus:
                doc = yaml.safe_load(zf.read(n))
                self.assertEqual(doc.get("pocket-layout"), "classic", n)
                title = str(doc.get("menu_title", ""))
                self.assertTrue(
                    title.startswith("&f\uf80a") or title.startswith("&f%shift_raw_-11%%image_raw_cipi_gui:"),
                    f"{n}: {title}",
                )

            # Every pristine live YAML (including non-destructively skipped shops/*.yml) is present
            live_root = ROOT / "live-configs"
            for src in sorted(live_root.rglob("*.yml")):
                arc = src.relative_to(live_root).as_posix()
                self.assertIn(arc, names, f"live config hilang dari full zip: {arc}")
                patched = live_root.parent / "build" / "cipi-gui-pack" / "Live-Patched" / arc
                if not patched.is_file():
                    self.assertEqual(zf.read(arc), src.read_bytes(), arc)
            self.assertEqual(len([n for n in names if n.startswith("EconomyShopGUI/shops/")]), 7)
            self.assertIn("EconomyShopGUI/config.yml", names)
            self.assertIn("EconomyShopGUI/LanguageFiles/lang-en.yml", names)
            self.assertIn("TAB/config.yml", names)
            self.assertIn("TAB/animations.yml", names)
            self.assertIn("LuckPerms/live-update-commands.txt", names)
            self.assertIn("Essentials/motd-cipi-logo.txt", names)
            self.assertIn("Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack", names)

    def test_19_boot_log_regressions_dm_1141_and_esgui_734(self) -> None:
        """Regressions from Paper 26.3 test boot: DM 3/13 menus + ESGUI 7.3.4 disable/NPE."""
        # 1. Inline standalone material table must match ITEM_SPECS & generated CE items.yml 1:1.
        expected_bases = {k: s.base_material.upper() for k, s in ITEM_SPECS.items()}
        self.assertEqual(ICON_BASE_MATERIALS, expected_bases)
        ce_items = yaml.safe_load((CE_GUI / "configuration" / "items.yml").read_text(encoding="utf-8"))["items"]
        self.assertEqual(set(ce_items), {f"cipi_gui:{k}" for k in ITEM_SPECS})
        for cid, body in ce_items.items():
            icon = cid.split(":", 1)[1]
            self.assertEqual(str(body["arguments"]["material"]).upper(), ICON_BASE_MATERIALS[icon])
            self.assertNotEqual(ICON_BASE_MATERIALS[icon], "AIR")

        # 2. Every DM menu in Live-Patched (13 menus): NO 'craftengine-' material prefix;
        # every modeled icon uses valid non-AIR vanilla material + native 'item_model: cipi_gui:<id>'
        # and carries no conflicting model-data / NBT override keys.
        dm_dir = ROOT / "build" / "cipi-gui-pack" / "Live-Patched" / "DeluxeMenus" / "gui_menus"
        dm_files = sorted(dm_dir.glob("*.yml"))
        self.assertEqual(len(dm_files), 13)
        modeled = 0
        for f in dm_files:
            raw = f.read_text(encoding="utf-8")
            self.assertNotIn("craftengine-cipi_gui:", raw, f.name)
            doc = yaml.safe_load(raw)
            for iid, entry in doc["items"].items():
                mat = str(entry.get("material", ""))
                self.assertFalse(mat.lower().startswith("craftengine-"), f"{f.name}:{iid}")
                im = entry.get("item_model")
                if im is None:
                    # Unswapped paid product, decorative label, or preserved player head:
                    # must be a plain Bukkit enum name or a documented DM head/placeholder prefix.
                    self.assertTrue(
                        (_re.fullmatch(r"[A-Z][A-Z0-9_]*", mat) and mat != "AIR")
                        or mat.lower().startswith(("head-", "basehead-", "hdb-", "texture-", "placeholder-")),
                        f"{f.name}:{iid} material {mat} tidak dikenali DM 1.14.1",
                    )
                    continue
                self.assertTrue(str(im).startswith("cipi_gui:"), f"{f.name}:{iid} {im}")
                icon = str(im).split(":", 1)[1]
                self.assertIn(icon, ITEM_SPECS, f"{f.name}:{iid} {im}")
                self.assertEqual(mat, ICON_BASE_MATERIALS[icon], f"{f.name}:{iid}")
                self.assertNotEqual(mat, "AIR", f"{f.name}:{iid} DM return dini pada AIR")
                for mk in MODEL_OVERRIDE_KEYS:
                    if mk not in ("item_model", "item-model"):
                        self.assertNotIn(mk, entry, f"{f.name}:{iid} sisa override {mk}")
                if icon in ("filler", "wave_filler"):
                    self.assertIs(entry.get("hide_tooltip"), True, f"{f.name}:{iid}")
                modeled += 1
        self.assertGreaterEqual(modeled, 80)

        # Idempotent re-patch & automatic migration of old 'craftengine-cipi_gui:*' files.
        from tools.apply_cipi_gui import classify_dm_item, swap_dm_item

        self.assertEqual(classify_dm_item({"material": "WRITTEN_BOOK", "item_model": "cipi_gui:book", "display_name": "&6ʙᴜᴋᴜ"}), "book")
        self.assertEqual(classify_dm_item({"material": "craftengine-cipi_gui:nether", "display_name": "&cɴᴇᴛʜᴇʀ"}), "nether")
        migrated = swap_dm_item({"material": "craftengine-cipi_gui:close", "custom_model_data": 1002, "display_name": "&cTutup"}, "close")
        self.assertEqual(migrated["material"], "BARRIER")
        self.assertEqual(migrated["item_model"], "cipi_gui:close")
        self.assertNotIn("custom_model_data", migrated)

        # 3. ESGUI 7.3.4 Test.yml: all 19 pages fit every item (zero 'page size 18' drops),
        # prices, slots & non-dummy materials byte-for-byte equal in value to live-configs.
        live_es = ROOT / "live-configs" / "EconomyShopGUI"
        pat_es = ROOT / "build" / "cipi-gui-pack" / "Live-Patched" / "EconomyShopGUI"
        t_orig = yaml.safe_load((live_es / "shops" / "Test.yml").read_text(encoding="utf-8"))
        t_new = yaml.safe_load((pat_es / "shops" / "Test.yml").read_text(encoding="utf-8"))
        self.assertEqual(len(t_new["pages"]), 19)
        for pg, pdoc in t_orig["pages"].items():
            np = t_new["pages"][pg]
            self.assertEqual(np["gui-rows"], 3, f"Test:{pg}")
            for iid, oit in pdoc["items"].items():
                nit = np["items"][iid]
                self.assertLessEqual(oit["slot"], np["gui-rows"] * 9, f"Test:{pg}:{iid}")
                self.assertEqual(nit["slot"], oit["slot"])
                if str(oit.get("type", "")).lower() != "dummy":
                    self.assertEqual((nit["buy"], nit["sell"], nit["material"]), (oit["buy"], oit["sell"], oit["material"]))

        # 4. ESGUI transaction screens: no AIR / material-less non-SELECTED_ITEM entry can reach
        # TransactionItem.getPlaceholders (source of 'item is null' NPE at boot).
        es_cfg = yaml.safe_load((pat_es / "config.yml").read_text(encoding="utf-8"))
        for scr in ("buy-screen", "sell-screen", "buy-stacks-screen"):
            self.assertTrue(es_cfg[scr]["items"], scr)
            for k, entry in es_cfg[scr]["items"].items():
                if str(entry.get("type", "")).upper() == "SELECTED_ITEM":
                    continue
                mat = str(entry.get("material", "")).strip().upper()
                self.assertTrue(mat and mat != "AIR", f"{scr}:{k} material {mat!r} berisiko null ItemStack")
        report = json.loads((ROOT / "dist" / "live-patch-report.json").read_text(encoding="utf-8"))
        self.assertFalse([w for w in report["warnings"] if "EconomyShopGUI" in w], report["warnings"])
        self.assertGreaterEqual(report["item_swaps"].get("esgui_gui_rows_added", 0), 19)
        self.assertGreaterEqual(report["item_swaps"].get("esgui_tx_filler_removed", 0), 30)

    def test_20_cipi_crate_warp_and_excellentcrates_features(self) -> None:
        """Explicit v4.0 request: /cipicrate WARP & Kraken auto-teleport to warp crates (never /crates)."""
        import zipfile

        expected = ["[close]", "[player] warp crates", "[sound] ENTITY_ENDERMAN_TELEPORT"]
        for base in (
            ROOT / "build" / "cipi-gui-pack" / "DeluxeMenus" / "gui_menus",
            ROOT / "build" / "cipi-gui-pack" / "Live-Patched" / "DeluxeMenus" / "gui_menus",
        ):
            doc = yaml.safe_load((base / "cipi_nautical_crate.yml").read_text(encoding="utf-8"))
            self.assertEqual(doc["items"]["open_button"]["left_click_commands"], expected)
            self.assertEqual(doc["items"]["btn_13"]["left_click_commands"], expected)
            self.assertEqual(doc["items"]["open_button"]["slots"], [18, 19])
            self.assertEqual(doc["items"]["btn_11"]["left_click_commands"][0], "[openmenu] shopkey")
            key_lore = " ".join(doc["items"]["btn_11"]["lore"])
            for crate_id in ("common", "crimson", "gold", "prime", "amethyst"):
                self.assertIn(f"%excellentcrates_key_balance_{crate_id}%", key_lore)
            for iid, entry in doc["items"].items():
                for cmd in item_commands(entry):
                    self.assertNotRegex(cmd.lower(), r"\[player\]\s*/?crates\b", f"{base.name}:{iid}")
                    self.assertTrue(ascii_only(cmd), cmd)
            # Framed wells exist for every visible button in the Kraken layout
            lay = self.layouts["menu_crate"]
            for s in (11, 13, 15, 24, 26):
                self.assertIn((s % 9, s // 9), lay.slot_accents, s)
        with zipfile.ZipFile(ROOT / "dist" / "CipiSMP-Full-Plugins-Unarchive-v3.9.zip") as zf:
            zdoc = yaml.safe_load(zf.read("DeluxeMenus/gui_menus/cipi_nautical_crate.yml"))
            self.assertEqual(zdoc["items"]["open_button"]["left_click_commands"], expected)
            self.assertEqual(zdoc["items"]["btn_13"]["left_click_commands"], expected)
            hub = yaml.safe_load(zf.read("DeluxeMenus/gui_menus/cipi_nautical_menu.yml"))
            self.assertEqual(hub["items"]["button_14"]["slot"], 14)
            self.assertEqual(hub["items"]["button_16"]["slot"], 16)
            self.assertEqual(hub["items"]["button_14"]["item_model"], "cipi_gui:skill")
            self.assertEqual(hub["items"]["button_16"]["item_model"], "cipi_gui:crate")
            self.assertEqual(hub["items"]["button_53"]["left_click_commands"], ["[close]"])

    def test_21_auraskills_non_destructive_slate_actionbar_and_idempotency(self) -> None:
        from tools.apply_cipi_gui import AURA_MENU_LAYOUTS
        from tools.gui_scenes import AURASKILLS_TRACK

        live = ROOT / "live-configs" / "AuraSkills"
        patched = ROOT / "build" / "cipi-gui-pack" / "Live-Patched" / "AuraSkills"
        before_hashes = {p.relative_to(live).as_posix(): sha256(p) for p in live.rglob("*.yml")}

        o_cfg = yaml.safe_load((live / "config.yml").read_text(encoding="utf-8"))
        n_cfg = yaml.safe_load((patched / "config.yml").read_text(encoding="utf-8"))
        self.assertTrue(o_cfg["commands"]["stats"]["enabled"])
        self.assertIs(n_cfg["commands"]["stats"]["enabled"], False)  # DM owns /stats
        self.assertEqual(n_cfg["commands"]["skills"], o_cfg["commands"]["skills"])
        self.assertEqual(n_cfg["commands"]["mana"], o_cfg["commands"]["mana"])
        self.assertEqual(n_cfg["mana"], o_cfg["mana"])
        self.assertEqual(n_cfg["boss_bar"], o_cfg["boss_bar"])
        self.assertIs(n_cfg["action_bar"]["enabled"], o_cfg["action_bar"]["enabled"])
        self.assertIs(n_cfg["action_bar"]["placeholder_api"], True)
        self.assertIs(n_cfg["menus"]["placeholder_api"], True)

        o_msg = yaml.safe_load((live / "messages" / "global.yml").read_text(encoding="utf-8"))
        n_msg = yaml.safe_load((patched / "messages" / "global.yml").read_text(encoding="utf-8"))
        idle = n_msg["action_bar"]["idle"]
        for tok in (
            "{{action_bar.hp_display}}", "{{action_bar.mana_display}}",
            "%auraskills_power%", "%vault_eco_balance_formatted%",
        ):
            self.assertIn(tok, idle)
        for tok in ("{hp}", "{max_hp}"):
            self.assertIn(tok, n_msg["action_bar"]["hp_display"])
        for tok in ("{mana}", "{max_mana}"):
            self.assertIn(tok, n_msg["action_bar"]["mana_display"])
        for k in ("xp", "maxed", "ability", "boss_bar_xp", "boss_bar_maxed"):
            self.assertEqual(n_msg["action_bar"][k], o_msg["action_bar"][k])

        self.assertEqual(len(AURA_MENU_LAYOUTS), 6)
        for stem, lay_key in AURA_MENU_LAYOUTS.items():
            with self.subTest(aura_menu=stem):
                o = yaml.safe_load((live / "menus" / f"{stem}.yml").read_text(encoding="utf-8"))
                n = yaml.safe_load((patched / "menus" / f"{stem}.yml").read_text(encoding="utf-8"))
                self.assertEqual(n["size"], o["size"])
                self.assertEqual(n["title"], f"%shift_raw_-11%%image_raw_cipi_gui:{lay_key}%")
                self.assertIs(n["options"]["format_title"], False)
                self.assertEqual(self.layouts[lay_key].rows, o["size"])
                if "fill" in o:
                    self.assertIs(n["fill"]["enabled"], False)
                # Dynamic content contracts stay byte-identical in value
                for sec in ("templates", "components", "formats"):
                    if sec in o:
                        self.assertEqual(n[sec], o[sec], f"{stem}:{sec} berubah")
                for ok, ov in o.get("options", {}).items():
                    self.assertEqual(n["options"][ok], ov, f"{stem}:options.{ok}")
                for iid, oe in o["items"].items():
                    ne = n["items"][iid]
                    self.assertEqual(ne.get("pos"), oe.get("pos"), f"{stem}:{iid} pos")
                    self.assertEqual(ne.get("display_name"), oe.get("display_name"), f"{stem}:{iid} name")
                    self.assertEqual(ne.get("lore"), oe.get("lore"), f"{stem}:{iid} lore")
                    if str(oe.get("material", "")).lower() == "player_head" or "skull_meta" in oe:
                        self.assertEqual(ne.get("skull_meta"), oe.get("skull_meta"))
                        self.assertEqual(ne["material"], oe["material"])
                    im = ne.get("item_model")
                    if im is not None:
                        self.assertTrue(im.startswith("cipi_gui:"))
                        icon = im.split(":", 1)[1]
                        self.assertIn(icon, ICON_BASE_MATERIALS)
                        # Original valid non-AIR Slate material is preserved; item_model drives Java art
                        self.assertEqual(ne["material"], str(oe["material"]).lower())
                        self.assertNotIn(ne["material"], ("", "air"))
        # /skills optional hub return at free slot 36 (4,0), no overlap with your_skills(0)/close(44)/stats(8)
        sk = yaml.safe_load((patched / "menus" / "skills.yml").read_text(encoding="utf-8"))
        hub = sk["items"]["cipi_hub"]
        self.assertEqual(hub["pos"], "4,0")
        self.assertEqual(hub["material"], "spectral_arrow")
        self.assertEqual(hub["item_model"], "cipi_gui:back")
        self.assertEqual(hub["on_click"], [{"type": "command", "command": "cipimenu", "executor": "player"}])
        self.assertIn((0, 4), self.layouts["aura_skills"].bar_wells)
        # S-track layout key matches AuraSkills 24-node track exactly
        lp = yaml.safe_load((patched / "menus" / "level_progression.yml").read_text(encoding="utf-8"))
        self.assertEqual(tuple(lp["options"]["track"]), AURASKILLS_TRACK)

        # Idempotency + opt-out + pristine snapshot untouched
        after_hashes = {p.relative_to(live).as_posix(): sha256(p) for p in live.rglob("*.yml")}
        self.assertEqual(before_hashes, after_hashes)
        with tempfile.TemporaryDirectory() as tmp:
            second = Path(tmp) / "second"
            rep2 = patch_plugins(patched.parent, second, install_hub=False, add_rtp_worlds=False)
            self.assertFalse([c for c in rep2.changed_files if c.startswith("AuraSkills/")], rep2.changed_files)
            opt = Path(tmp) / "no_aura"
            patch_plugins(ROOT / "live-configs", opt, auraskills=False)
            self.assertFalse((opt / "AuraSkills").exists())

    def test_22_vanilla_hud_tier_a_exact_sizes_alpha_and_pack_files(self) -> None:
        from tools.hud_v4 import VANILLA_HUD_REL, VANILLA_HUD_SIZES, render_vanilla_hud_sprites

        sprites = render_vanilla_hud_sprites()
        self.assertGreaterEqual(len(sprites), 40)
        self.assertEqual(set(sprites), set(VANILLA_HUD_SIZES))
        hud_dir = CE_GUI / "resourcepack" / VANILLA_HUD_REL
        self.assertEqual(list(hud_dir.rglob("*.mcmeta")), [])  # never clobber vanilla nine-slice metadata
        for rel, size in VANILLA_HUD_SIZES.items():
            im = sprites[rel]
            self.assertEqual(im.size, size, rel)
            self.assertTrue(set(im.getchannel("A").tobytes()).issubset({0, 255}), rel)
            disk = hud_dir / rel
            self.assertTrue(disk.is_file(), rel)
            with Image.open(disk) as dim:
                self.assertEqual(dim.size, size, rel)
        hb = sprites["hotbar.png"].load()
        for i in range(9):
            self.assertEqual(hb[3 + 20 * i + 8, 3 + 8][3], 255)
        sel = sprites["hotbar_selection.png"].load()
        self.assertEqual(sel[12, 11][3], 0)  # open center never dims held item
        self.assertEqual(sel[0, 0][3], 255)
        xp = sprites["experience_bar_progress.png"].load()
        self.assertEqual(xp[0, 2][3], 0)
        self.assertEqual(xp[90, 2][3], 255)

    def test_23_betterhud_addon_valid_references_and_kept_separate(self) -> None:
        import zipfile

        from tools.hud_v4 import betterhud_configs, render_betterhud_assets

        cfgs = betterhud_configs()
        images = cfgs["images/cipi_hud.yml"]
        layouts = cfgs["layouts/cipi_hud.yml"]
        huds = cfgs["huds/cipi_hud.yml"]
        phs = cfgs["placeholders/cipi_papi.yml"]
        snippet = cfgs["config-cipi-snippet.yml"]
        assets = render_betterhud_assets()
        for lname, ldoc in layouts.items():
            for ent in ldoc.get("images", {}).values():
                self.assertIn(ent["name"], images, f"{lname}:{ent['name']}")
            for ent in ldoc.get("texts", {}).values():
                self.assertEqual(ent["name"], "text")  # TextManagerImpl built-in default id
                self.assertIn("pattern", ent)
            for ent in ldoc.get("heads", {}).values():
                self.assertEqual(ent["name"], "player")
        for hname, hdoc in huds.items():
            for ent in hdoc["layouts"].values():
                self.assertIn(ent["name"], layouts, f"{hname}:{ent['name']}")
        vars_declared = {v["variable"] for v in phs.values()}
        for iname, idoc in images.items():
            rel = idoc["file"].removeprefix("cipi/")
            self.assertIn(rel, assets, iname)
            if idoc["type"] == "listener":
                lis = idoc["setting"]["listener"]
                self.assertIn(lis["class"], ("health", "food", "exp", "placeholder"))
                self.assertGreaterEqual(idoc["split"], 2)
                if lis["class"] == "placeholder":
                    for k in ("value", "max"):
                        prefix, var = lis[k].split(":", 1)
                        self.assertEqual(prefix, "number")
                        self.assertIn(var, vars_declared)
        self.assertIs(snippet["enable-self-host"], False)
        self.assertIs(snippet["merge-with-external-resources"], True)
        self.assertIs(snippet["remove-default-hotbar"], False)
        self.assertEqual(snippet["default-hud"], ["cipi_captain", "cipi_bars"])
        for v in phs.values():
            self.assertTrue(ascii_only(v["placeholder"]), v)
        self.assertIn("%auraskills_mana%", phs["cipi_mana"]["placeholder"])
        self.assertIn("%auraskills_mana_max%", phs["cipi_mana_max"]["placeholder"])

        bh_zip = ROOT / "dist" / "CipiSMP-BetterHud-Addon-v4.0.zip"
        with zipfile.ZipFile(bh_zip) as zf:
            names = set(zf.namelist())
            self.assertEqual({n.split("/")[0] for n in names}, {"BetterHud"})
            for rel in list(cfgs) + [f"assets/cipi/{k}" for k in assets] + ["CARA-PAKAI-BETTERHUD.txt"]:
                self.assertIn(f"BetterHud/{rel}", names, rel)
            for n in names:
                if n.endswith(".yml"):
                    yaml.safe_load(zf.read(n))
        # Never bundled into Full-Plugins ZIP or main Nautical ZIP (zero unrequested BetterHud override)
        for main_zip in ("CipiSMP-Full-Plugins-Unarchive-v3.9.zip", "CipiSMP-Nautical-GUI-Pack-v3.9.zip"):
            with zipfile.ZipFile(ROOT / "dist" / main_zip) as zf:
                self.assertFalse([n for n in zf.namelist() if n.startswith("BetterHud/")], main_zip)

    def test_24_merchant_animation_and_hard_well_mask(self) -> None:
        from dataclasses import replace

        for key, spec in self.layouts.items():
            if spec.theme == "merchant":
                self.assertIn(key, generate_gui.ANIMATED_LAYOUTS, key)
                frames = [render_gui_frame(spec, f) for f in range(4)]
                self.assertEqual(len({im.tobytes() for im in frames}), 4, key)
            if not spec.decor:
                continue
            plain = replace(spec, decor="")
            occ = set(spec.slot_accents) | set(spec.bar_wells)
            self.assertTrue(occ, f"{key} decor tanpa occupied wells")
            for f in range(4):
                with_decor = render_gui_frame(spec, f)
                without = render_gui_frame(plain, f)
                wpx, ppx = with_decor.load(), without.load()
                for c, r in occ:
                    cx, cy = 11 + 18 * c, 23 + 18 * r
                    box = (cx, cy, cx + 18, cy + 18)
                    self.assertEqual(
                        with_decor.crop(box).tobytes(), without.crop(box).tobytes(),
                        f"{key} f{f}: dekor menimpa well {(c, r)}",
                    )
                    # Ensure loop actually inspects pixels (guard against empty crop regression)
                    self.assertEqual(ppx[cx + 8, cy + 8][3], 255)


if __name__ == "__main__":
    unittest.main()
