from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml
from PIL import Image

import generate_gui
from tools.apply_cipi_gui import ascii_only, pick_dm_layout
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


class TestNauticalGuiV39(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        generate_gui.main()
        cls.layouts = build_layouts()

    def test_01_canvas_dimensions_and_ascent(self) -> None:
        self.assertEqual(len(self.layouts), 14)
        for key, spec in self.layouts.items():
            with self.subTest(layout=key):
                self.assertEqual(spec.width, 182)
                self.assertEqual(spec.height, 32 + 18 * spec.rows)
                self.assertGreaterEqual(spec.height, 18)
                self.assertLessEqual(spec.height, 256)
                img = render_gui_frame(spec, 0)
                self.assertEqual(img.size, (182, 32 + 18 * spec.rows))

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
        self.assertEqual(len(cps), 35)
        self.assertEqual(len(cps), len(set(cps)))
        self.assertEqual(cps[0], 0xF000)
        self.assertEqual(cps[-1], 0xF022)
        ranks = json.loads((ROOT / "ranks.json").read_text(encoding="utf-8"))
        base_cp = int(ranks["unicode_page"], 16) << 8
        total = len(ranks["ranks"]) + len(ranks.get("extras", []))
        used_existing = {base_cp + i for i in range(total)}
        self.assertIn(0xE720, used_existing)
        self.assertTrue(used_existing.isdisjoint(set(cps)))
        for cp in cps:
            self.assertFalse(0xE000 <= cp <= 0xEFFF)
            self.assertFalse(0xF800 <= cp <= 0xFFFF)
        self.assertEqual(generate_gui.SHIFT_NEG_11_RAW, "\uf808\uf802")

    def test_06_animated_item_strips_and_mcmeta_crisp_alpha(self) -> None:
        self.assertEqual(len(ITEM_SPECS), 23)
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
        self.assertEqual(len(images), 35)
        for img_id, cfg in images.items():
            with self.subTest(image=img_id):
                self.assertEqual(cfg["font"], "minecraft:default")
                self.assertEqual(cfg["ascent"], 18)
                self.assertGreaterEqual(cfg["height"], cfg["ascent"])
                self.assertTrue(cfg["bedrock"]["ui_image"])
                rel = cfg["file"].split(":", 1)[1]
                self.assertTrue(rel.startswith("font/gui_v39c/"))
                png = CE_GUI / "resourcepack" / "assets" / "cipi_gui" / "textures" / rel
                self.assertTrue(png.is_file())
                with Image.open(png) as im:
                    self.assertEqual(im.size, (182, cfg["height"]))

        items_doc = yaml.safe_load((CE_GUI / "configuration" / "items.yml").read_text(encoding="utf-8"))
        self.assertEqual(len(items_doc["items"]), 23)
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
        doc = yaml.safe_load(raw)
        self.assertEqual(doc["open_command"], commands)
        self.assertNotIn("menu", commands)
        self.assertEqual(doc["size"], size)
        self.assertTrue(doc["menu_title"].startswith(f"&f\uf808\uf802{cp}"))
        claimed: dict[int, str] = {}
        for item_id, entry in doc["items"].items():
            self.assertTrue(entry["material"].startswith("craftengine-cipi_gui:"))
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

    def test_09_deluxemenus_demos_disjoint_slots_ascii_commands(self) -> None:
        p = ROOT / "build" / "cipi-gui-pack" / "DeluxeMenus" / "gui_menus" / "cipi_nautical_menu.yml"
        doc = self._assert_dm_menu(p, ["cipimenu", "menum"], 54, "\uf000")
        for card in ("card_warps", "card_rtp", "card_vote", "card_spawner", "card_store"):
            self.assertEqual(doc["items"][card]["material"], "craftengine-cipi_gui:filler")
            self.assertTrue(doc["items"][card]["hide_tooltip"])
            self.assertTrue(doc["items"][card]["left_click_commands"])
        self.assertIn("[player] buy", doc["items"]["card_store"]["left_click_commands"])

        crate_p = ROOT / "build" / "cipi-gui-pack" / "DeluxeMenus" / "gui_menus" / "cipi_nautical_crate.yml"
        crate = self._assert_dm_menu(crate_p, ["cipicrate"], 27, "\uf004")
        self.assertEqual(crate["items"]["open_button"]["slots"], [22])
        self.assertIn("[player] crates", crate["items"]["open_button"]["left_click_commands"])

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
            self.assertEqual(patched_dm["items"]["bg"]["material"], "craftengine-cipi_gui:filler")
            self.assertNotIn("custom_model_data", patched_dm["items"]["bg"])
            self.assertTrue(patched_dm["items"]["bg"]["hide_tooltip"])
            self.assertEqual(patched_dm["items"]["nether"]["material"], "craftengine-cipi_gui:nether")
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
            self.assertEqual(patched_dm["items"]["exit"]["material"], "craftengine-cipi_gui:close")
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

    def test_12_deterministic_rebuild_bit_identical(self) -> None:
        artifacts = [
            ROOT / "dist" / "CipiSMP-Nautical-GUI-Pack-v3.9.zip",
            ROOT / "dist" / "CipiSMP-CE-GUI-Only-v3.9.zip",
            ROOT / "dist" / "preview-gui-main-menu.png",
            ROOT / "dist" / "preview-gui-crate.png",
            ROOT / "dist" / "preview-gui-shop.png",
            ROOT / "dist" / "preview-gui-store.png",
            ROOT / "dist" / "preview-gui-animated.gif",
            ROOT / "dist" / "gui-codepoints.md",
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


if __name__ == "__main__":
    unittest.main()
