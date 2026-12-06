"""Automated checks for generated CipiSMP Nautical rank packs."""
from __future__ import annotations

import io
import json
import subprocess
import sys
import unittest
import uuid
import zipfile
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


class RankPackTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Default style last so dist/configs matches the canonical default archives.
        for style in ("chunky", "compact"):
            proc = subprocess.run(
                [sys.executable, str(ROOT / "generate.py"), "--style", style],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"generate.py --style {style} gagal:\n{proc.stdout}\n{proc.stderr}")
            if "PERINGATAN" in proc.stdout:
                raise AssertionError(f"Ada peringatan skala Bedrock:\n{proc.stdout}")

        cls.cfg = json.loads((ROOT / "ranks.json").read_text(encoding="utf-8"))
        cls.ranks = cls.cfg["ranks"]
        cls.page = cls.cfg["unicode_page"].upper()

    def test_01_expected_rank_count_and_store_groups(self) -> None:
        self.assertEqual(len(self.ranks), 20)
        by_group = {r["group"]: r for r in self.ranks}
        # Must match cipismp-website CIPI_RANKS groupName + StaffGroups.java
        for grp in ("vip", "mvp", "elite", "legend"):
            self.assertIn(grp, by_group)
        for grp in (
            "owner", "co-owner", "manager", "sr-admin", "admin",
            "sr-moderator", "moderator", "helper", "trainee", "default", "creator",
        ):
            self.assertIn(grp, by_group)
        self.assertNotIn("media", by_group)

        badge_files = {p.name for p in (DIST / "badges").glob("*.png")}
        expected_badges = {f"{r['id']}.png" for r in self.ranks}
        self.assertEqual(badge_files, expected_badges, "Ada PNG badge sisa rank lama di dist/badges/")

    def test_02_itemsadder_zip_symbols_and_dimensions(self) -> None:
        with zipfile.ZipFile(DIST / "CipiSMP-Ranks-ItemsAdder.zip") as zf:
            ns = self.cfg["namespace"]
            yml_name = f"contents/{ns}/configs/{ns}.yml"
            data = yaml.safe_load(zf.read(yml_name).decode("utf-8"))
            self.assertEqual(data["info"]["namespace"], ns)
            font_images = data["font_images"]
            self.assertEqual(len(font_images), len(self.ranks))

            page_base = int(self.page, 16) << 8
            for idx, r in enumerate(self.ranks):
                entry = font_images[f"rank_{r['id']}"]
                self.assertNotIn("permission", entry, "Semua pemain harus bisa melihat badge")
                self.assertEqual(ord(entry["symbol"]), page_base + idx)
                self.assertLessEqual(entry["y_position"], entry["scale_ratio"])
                png_path = f"contents/{ns}/resourcepack/assets/{ns}/textures/{entry['path']}"
                with Image.open(io.BytesIO(zf.read(png_path))) as im:
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.height % entry["scale_ratio"], 0)
                    self.assertGreaterEqual(im.height // entry["scale_ratio"], 2)

    def test_03_vanilla_zip_preserves_default_font(self) -> None:
        with zipfile.ZipFile(DIST / "CipiSMP-Ranks-Java-Vanilla.zip") as zf:
            self.assertIn("pack.mcmeta", zf.namelist())
            self.assertIn("pack.png", zf.namelist())
            font = json.loads(zf.read("assets/minecraft/font/default.json").decode("utf-8"))
            providers = font["providers"]
            refs = [p["id"] for p in providers if p["type"] == "reference"]
            self.assertIn("minecraft:include/default", refs)
            self.assertIn("minecraft:include/unifont", refs)

            bitmaps = [p for p in providers if p["type"] == "bitmap"]
            self.assertEqual(len(bitmaps), len(self.ranks))
            chars = [p["chars"][0] for p in bitmaps]
            self.assertEqual(len(set(chars)), len(self.ranks))
            for p in bitmaps:
                self.assertNotIn("filter", p, "Badge harus tetap tampil saat Force Unicode Font aktif")
                self.assertEqual(len(p["chars"]), 1)
                self.assertEqual(len(p["chars"][0]), 1)

    def test_04_bedrock_mcpack_uniform_cell_heights_no_bleed(self) -> None:
        with zipfile.ZipFile(DIST / "CipiSMP-Ranks-Bedrock.mcpack") as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            uuid.UUID(manifest["header"]["uuid"])
            uuid.UUID(manifest["modules"][0]["uuid"])
            with Image.open(io.BytesIO(zf.read("pack_icon.png"))) as icon:
                self.assertEqual(icon.size, (256, 256))
            with Image.open(io.BytesIO(zf.read(f"font/glyph_{self.page}.png"))) as sheet:
                sheet = sheet.convert("RGBA")
                self.assertEqual(sheet.size, (2048, 2048))

                heights = set()
                for idx in range(len(self.ranks)):
                    row, col = divmod(idx, 16)
                    cell = sheet.crop((col * 128, row * 128, (col + 1) * 128, (row + 1) * 128))
                    bbox = cell.getbbox()
                    self.assertIsNotNone(bbox, f"Sel glyph ke-{idx} kosong")
                    x0, y0, x1, y1 = bbox
                    self.assertGreaterEqual(x0, 1)
                    self.assertLessEqual(x1, 127, "Glyph menyentuh tepi kanan sel (risiko bleed)")
                    self.assertGreaterEqual(y0, 1)
                    self.assertLessEqual(y1, 127)
                    # Vertically & horizontally centered within +-1 px
                    self.assertLessEqual(abs((y0 + y1) - 128), 2)
                    self.assertLessEqual(abs((x0 + x1) - 128), 2)
                    heights.add(y1 - y0)

                    # 1:1 pixel parity with Java logical badge (Bedrock HD sheet = 1 tex px per GUI px)
                    from generate import load_config, spec_for
                    from tools.badge import render_badge_logical

                    cfg_run = load_config(self.cfg["default_style"])
                    logical = render_badge_logical(spec_for(cfg_run["ranks"][idx]))
                    self.assertEqual((x1 - x0, y1 - y0), logical.size)
                    self.assertEqual(cell.crop(bbox).tobytes(), logical.tobytes())

                self.assertEqual(len(heights), 1, f"Tinggi glyph Bedrock tidak seragam: {heights}")

                # All cells after our ranks must be fully transparent
                for idx in range(len(self.ranks), 256):
                    row, col = divmod(idx, 16)
                    cell = sheet.crop((col * 128, row * 128, (col + 1) * 128, (row + 1) * 128))
                    self.assertIsNone(cell.getbbox(), f"Sel kosong ke-{idx} berisi piksel liar")

    def test_05_same_codepoints_across_java_and_bedrock(self) -> None:
        with zipfile.ZipFile(DIST / "CipiSMP-Ranks-ItemsAdder.zip") as ia_zf, zipfile.ZipFile(
            DIST / "CipiSMP-Ranks-Java-Vanilla.zip"
        ) as va_zf:
            ns = self.cfg["namespace"]
            ia = yaml.safe_load(ia_zf.read(f"contents/{ns}/configs/{ns}.yml").decode("utf-8"))
            va = json.loads(va_zf.read("assets/minecraft/font/default.json").decode("utf-8"))
            va_chars = {
                p["chars"][0]: (p["height"], p["ascent"])
                for p in va["providers"]
                if p["type"] == "bitmap"
            }
            for name, entry in ia["font_images"].items():
                sym = entry["symbol"]
                self.assertIn(sym, va_chars)
                self.assertEqual(va_chars[sym], (entry["scale_ratio"], entry["y_position"]))

    def test_06_plugin_snippets(self) -> None:
        groups_yml = yaml.safe_load((DIST / "configs" / "TAB-groups.yml").read_text(encoding="utf-8"))
        self.assertIn("_DEFAULT_", groups_yml)
        page_base = int(self.page, 16) << 8
        for idx, r in enumerate(self.ranks):
            self.assertIn(r["group"], groups_yml)
            expected_prefix = f"&r{chr(page_base + idx)} &r"
            self.assertEqual(groups_yml[r["group"]]["tabprefix"], expected_prefix)
            self.assertEqual(groups_yml[r["group"]]["tagprefix"], expected_prefix)

        lp = (DIST / "configs" / "luckperms-commands.txt").read_text(encoding="utf-8")
        owner = next(r for r in self.ranks if r["group"] == "owner")
        vip = next(r for r in self.ranks if r["group"] == "vip")
        default = next(r for r in self.ranks if r["group"] == "default")
        self.assertGreater(owner["weight"], vip["weight"])
        self.assertGreater(vip["weight"], default["weight"])
        self.assertIn(f'lp group owner meta setprefix {owner["weight"]} "&r\ue700 &r"', lp)
        self.assertTrue(lp.rstrip().endswith("lp sync"))

    def test_07_ready_tab_config_preserves_everything_else(self) -> None:
        ready_path = DIST / "configs" / "TAB-config-ready.yml"
        self.assertTrue(ready_path.is_file())
        base = yaml.safe_load((ROOT / "templates" / "TAB-config.base.yml").read_text(encoding="utf-8"))
        ready = yaml.safe_load(ready_path.read_text(encoding="utf-8"))

        expected_groups = [r["group"] for r in self.ranks if r.get("tab_sort")]
        self.assertEqual(ready["primary-group-finding-list"], expected_groups)
        self.assertEqual(
            ready["scoreboard-teams"]["sorting-types"][0],
            "GROUPS:" + ",".join(expected_groups),
        )

        base["primary-group-finding-list"] = expected_groups
        base["scoreboard-teams"]["sorting-types"][0] = "GROUPS:" + ",".join(expected_groups)
        self.assertEqual(base, ready, "Ada pengaturan lain di TAB config yang ikut berubah!")

    def test_08_unique_gradients_and_bright_fills(self) -> None:
        from generate import load_config, spec_for
        from tools.badge import render_badge_logical

        fill_pairs = [(r["color"].upper(), r["color_to"].upper()) for r in self.ranks]
        rim_pairs = [(r["rim"].upper(), r["rim_to"].upper()) for r in self.ranks]
        self.assertEqual(len(set(fill_pairs)), len(self.ranks), "Ada gradasi isi yang kembar antar rank!")
        self.assertEqual(len(set(rim_pairs)), len(self.ranks), "Ada gradasi border yang kembar antar rank!")

        cfg_run = load_config("compact")
        for r in cfg_run["ranks"]:
            lg = render_badge_logical(spec_for(r)).convert("RGB")
            pixels = list(lg.tobytes()[i:i+3] for i in range(0, len(lg.tobytes()), 3))
            self.assertFalse(
                any(max(px) < 12 for px in pixels),
                f"{r['id']}: masih ada piksel hampir hitam pekat pada badge",
            )
            # Interior rows (y=2..6), excluding 1px outer border on left/right
            interior = [lg.getpixel((x, y)) for y in range(2, 7) for x in range(1, lg.width - 1)]
            avg_lum = sum(0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2] for p in interior) / len(interior)
            self.assertGreater(avg_lum, 55, f"{r['id']}: bagian dalam badge terlalu gelap (lum={avg_lum:.1f})")

        member = next(r for r in self.ranks if r["group"] == "default")
        self.assertEqual(member["label"], "MEMBER CIPI")
        self.assertEqual(member["icon_left"], "star")

    def test_09_previews_exist(self) -> None:
        for name in (
            "preview-ingame.png",
            "preview-badges.png",
            "preview-ingame-chunky.png",
            "preview-badges-chunky.png",
        ):
            p = DIST / name
            self.assertTrue(p.is_file() and p.stat().st_size > 5000, f"Preview hilang/kecil: {name}")


if __name__ == "__main__":
    unittest.main()
