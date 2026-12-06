"""Automated checks for generated CipiSMP Nautical rank packs."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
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
        cls.extras = cls.cfg.get("extras", [])
        cls.page = cls.cfg["unicode_page"].upper()

    def test_01_expected_rank_count_and_store_groups(self) -> None:
        self.assertEqual(len(self.ranks), 21)
        by_group = {r["group"]: r for r in self.ranks}
        # Must match cipismp-website CIPI_RANKS groupName + StaffGroups.java
        for grp in ("vip", "mvp", "elite", "legend"):
            self.assertIn(grp, by_group)
        for grp in (
            "owner", "co-owner", "manager", "sr-admin", "admin",
            "sr-moderator", "moderator", "helper", "trainee", "default", "creator", "freerank",
        ):
            self.assertIn(grp, by_group)
        self.assertNotIn("media", by_group)

        badge_files = {p.name for p in (DIST / "badges").glob("*.png")}
        expected_badges = {f"{r['id']}.png" for r in self.ranks} | {f"{e['id']}.png" for e in self.extras}
        self.assertEqual(badge_files, expected_badges, "Ada PNG badge sisa rank lama di dist/badges/")

    def test_02_itemsadder_zip_symbols_and_dimensions(self) -> None:
        with zipfile.ZipFile(DIST / "CipiSMP-Ranks-ItemsAdder.zip") as zf:
            ns = self.cfg["namespace"]
            yml_name = f"contents/{ns}/configs/{ns}.yml"
            data = yaml.safe_load(zf.read(yml_name).decode("utf-8"))
            self.assertEqual(data["info"]["namespace"], ns)
            font_images = data["font_images"]
            self.assertEqual(len(font_images), len(self.ranks) + len(self.extras))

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
            pack = json.loads(zf.read("pack.mcmeta").decode("utf-8"))["pack"]
            self.assertEqual(pack["pack_format"], 97, "MC 26.3 memakai resource pack format 97.x")
            self.assertEqual(pack["min_format"], 46)
            self.assertEqual(pack["max_format"], 97, "Integer 97 mencakup semua minor 97.x (termasuk 97.1 di 26.3)")
            self.assertEqual(
                pack["supported_formats"],
                {"min_inclusive": 46, "max_inclusive": 97},
                "Major range supported_formats wajib cocok dgn min_format/max_format karena min < 65",
            )
            font = json.loads(zf.read("assets/minecraft/font/default.json").decode("utf-8"))
            providers = font["providers"]
            refs = [p["id"] for p in providers if p["type"] == "reference"]
            self.assertIn("minecraft:include/default", refs)
            self.assertIn("minecraft:include/unifont", refs)

            bitmaps = [p for p in providers if p["type"] == "bitmap"]
            self.assertEqual(len(bitmaps), len(self.ranks) + len(self.extras))
            chars = [p["chars"][0] for p in bitmaps]
            self.assertEqual(len(set(chars)), len(self.ranks) + len(self.extras))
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
                    from generate import load_config, render_extras, spec_for
                    from tools.badge import render_badge_logical

                    cfg_run = load_config(self.cfg["default_style"])
                    logical = render_badge_logical(spec_for(cfg_run["ranks"][idx]))
                    self.assertEqual((x1 - x0, y1 - y0), logical.size)
                    self.assertEqual(cell.crop(bbox).tobytes(), logical.tobytes())

                self.assertEqual(len(heights), 1, f"Tinggi glyph Bedrock tidak seragam: {heights}")

                from generate import render_extras

                extras_lg = render_extras(self.cfg, 1)[0]
                for off, e in enumerate(self.extras):
                    idx = len(self.ranks) + off
                    row, col = divmod(idx, 16)
                    cell = sheet.crop((col * 128, row * 128, (col + 1) * 128, (row + 1) * 128))
                    bbox = cell.getbbox()
                    self.assertIsNotNone(bbox, f"Sel extra {e['id']} kosong")
                    lg = extras_lg[e["id"]]
                    lg_bbox = lg.getbbox()
                    self.assertIsNotNone(lg_bbox)
                    self.assertEqual((bbox[2] - bbox[0], bbox[3] - bbox[1]), (lg_bbox[2] - lg_bbox[0], lg_bbox[3] - lg_bbox[1]))
                    lg_vis = lg.crop(lg_bbox)
                    got_px = cell.crop(bbox).load()
                    exp_px = lg_vis.load()
                    for py in range(lg_vis.height):
                        for px in range(lg_vis.width):
                            if exp_px[px, py][3] > 0:
                                self.assertEqual(got_px[px, py], exp_px[px, py])

                # All cells after our ranks + extras must be fully transparent
                for idx in range(len(self.ranks) + len(self.extras), 256):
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
        freerank = next(r for r in self.ranks if r["group"] == "freerank")
        self.assertGreater(owner["weight"], vip["weight"])
        self.assertGreater(vip["weight"], freerank["weight"])
        self.assertGreater(freerank["weight"], default["weight"])
        self.assertIn(f'lp group owner meta setprefix {owner["weight"]} "&r\ue700 &r"', lp)
        self.assertTrue(lp.rstrip().endswith("lp sync"))

    def test_07_ready_tab_config_preserves_everything_else(self) -> None:
        from generate import load_config, sorted_tab_ranks

        cfg_run = load_config("compact")
        sp_tab = ROOT / "build" / "server-pack" / "TAB"
        no_logo = yaml.safe_load((sp_tab / "config-no-logo.yml").read_text(encoding="utf-8"))
        base = yaml.safe_load((ROOT / "templates" / "live" / "TAB-config.base.yml").read_text(encoding="utf-8"))

        expected_groups = [r["group"] for r in sorted_tab_ranks(cfg_run)]
        self.assertEqual(expected_groups[0], "owner")
        self.assertLess(expected_groups.index("vip"), expected_groups.index("freerank"))
        self.assertLess(expected_groups.index("freerank"), expected_groups.index("default"))

        for doc in (no_logo, base):
            self.assertEqual(doc["config-version"], 7)

        self.assertEqual(no_logo["primary-group-finding-list"], expected_groups)
        self.assertEqual(
            no_logo["scoreboard-teams"]["sorting-types"][0],
            "GROUPS:" + ",".join(expected_groups),
        )

        # Normalize ONLY the intentionally patched fields, then everything else must match live 100%
        base["primary-group-finding-list"] = no_logo["primary-group-finding-list"]
        base["scoreboard-teams"]["sorting-types"] = no_logo["scoreboard-teams"]["sorting-types"]
        sb_new = no_logo["scoreboard"]["scoreboards"]["scoreboard-1.20.3+"]
        base["scoreboard"]["scoreboards"]["scoreboard-1.20.3+"] = sb_new
        base["header-footer"]["designs"]["default"]["header"] = no_logo["header-footer"]["designs"]["default"]["header"]
        base["header-footer"]["designs"]["default"]["footer"] = no_logo["header-footer"]["designs"]["default"]["footer"]
        self.assertTrue(base["layout"]["enabled"], "Base live awalnya memakai layout")
        self.assertFalse(no_logo["layout"]["enabled"], "config-no-logo: layout OFF (mode paling ringkas)")
        self.assertFalse(no_logo["playerlist-objective"]["enabled"])
        self.assertEqual(no_logo["placeholders"]["time-format"], "HH:mm")
        self.assertEqual(no_logo["placeholders"]["date-format"], "dd/MM/yy")
        base["layout"] = no_logo["layout"]
        base["playerlist-objective"]["enabled"] = False
        base["placeholders"]["time-format"] = "HH:mm"
        base["placeholders"]["date-format"] = "dd/MM/yy"
        self.assertEqual(base, no_logo, "Ada pengaturan lain di TAB config live yang ikut berubah!")

        # Default v3.8: Nautical 3-column layout ON
        with_logo = yaml.safe_load((sp_tab / "config.yml").read_text(encoding="utf-8"))
        compact = yaml.safe_load((sp_tab / "config-compact.yml").read_text(encoding="utf-8"))
        with_hp = yaml.safe_load((sp_tab / "config-with-health.yml").read_text(encoding="utf-8"))
        self.assertTrue(with_logo["layout"]["enabled"], "v3.8 default: Nautical 3-kolom layout AKTIF")
        self.assertFalse(compact["layout"]["enabled"], "config-compact: layout OFF")
        compact_norm = yaml.safe_load((sp_tab / "config-compact.yml").read_text(encoding="utf-8"))
        compact_norm["layout"]["enabled"] = True
        self.assertEqual(compact_norm, with_logo, "config-compact harus identik dgn default selain layout.enabled")

        # Health variant: identical to default except belowname-objective enabled + '❤' title
        self.assertFalse(with_logo["belowname-objective"]["enabled"])
        self.assertTrue(with_hp["belowname-objective"]["enabled"])
        self.assertEqual(with_hp["belowname-objective"]["title"], "&c❤")
        self.assertEqual(with_hp["belowname-objective"]["value"], "%health%")
        bn_a = dict(with_logo["belowname-objective"], enabled=True, title="&c❤")
        self.assertEqual(bn_a, with_hp["belowname-objective"])
        with_hp["belowname-objective"] = with_logo["belowname-objective"]
        self.assertEqual(with_logo, with_hp)

        # Nautical layout invariants (TAB 6.2.1 FakeEntryLayout semantics)
        lay = with_logo["layout"]
        self.assertFalse(with_logo["playerlist-objective"]["enabled"], "PLO wajib OFF saat Layout aktif")
        self.assertEqual(lay["direction"], "COLUMNS")
        self.assertEqual(lay["empty-slot-ping-value"], 1000, "1000+ -> ping_1 (transparan di pack v3.8)")
        self.assertEqual(lay["default-skin"], "mineskin:37e93c8e12cd426cb28fce31969e0674", "Pakai skin yg sudah tercache di live")
        self.assertIn("%s", lay["remaining-players-text"])
        lay_def = lay["layouts"]["default"]
        self.assertEqual(lay_def["slot-count"], 60, "3 kolom x 20 baris (bukan 80 slot / 4 kolom)")
        self.assertEqual(lay_def["groups"], {"players": {"slots": ["3-20"]}})
        fixed = lay_def["fixed-slots"]
        self.assertEqual(len(fixed), 22)
        seen_slots = set()
        cached_skins = {
            "texture:879e54cbe87867d14b2fbdf3f1870894352048dfecd962846dea893b2154c85",
            "texture:8a6d2f471b54047148b355255c7f556e2187fd4e8338b111dbf3adcd2850c498",
            "texture:b0f10e85418e334f82673eb4940b208ecaee0c95c287685e9eaf24751a315bfa",
            "texture:6d7f5e2e5235b679f8db9c42e859c88aa7827b1fb5182c07703c456e9125cf5f",
            "texture:3fdfd1d694c2b4368fec021b954f2e899c6c5d308e402a6a197bf4057d6da50",
        }
        by_slot = {}
        for entry in fixed:
            parts = entry.split("|")
            self.assertIn(len(parts), (2, 3), f"Format SLOT|TEXT[|SKIN] rusak: {entry}")
            slot = int(parts[0])
            self.assertNotIn(slot, seen_slots)
            seen_slots.add(slot)
            self.assertTrue(1 <= slot <= 60)
            self.assertFalse(3 <= slot <= 20, f"Fixed-slot {slot} menimpa slot pemain 3-20!")
            if len(parts) == 3:
                self.assertIn(parts[2], cached_skins, "Skin baru memicu download MineSkin di live!")
            by_slot[slot] = parts[1]
        self.assertIn("%luckperms_prefix%", by_slot[23], "Kolom Profil Kamu wajib menampilkan badge rank penonton")
        self.assertIn("%online%", by_slot[2])
        self.assertIn("/freerank", by_slot[52])

        # v3.8 header: 3 blank lines ABOVE 80x52 logo (2-bossbar clearance) + 5 blank lines BELOW (51px hang)
        hdr = with_logo["header-footer"]["designs"]["default"]["header"]
        logo_extra = next(e for e in cfg_run["extras"] if e["id"] == "cipi_logo")
        logo_char = logo_extra["char"]
        wordmark_char = next(e["char"] for e in cfg_run["extras"] if e["id"] == "cipi_wordmark")
        self.assertEqual(hdr[:3], ["", "", ""])
        self.assertIn(logo_char, hdr[3])
        self.assertEqual(hdr[4:9], ["", "", "", "", ""])
        self.assertIn("ᴄɪᴘɪsᴍᴘ.ᴍʏ.ɪᴅ", hdr[9])
        self.assertIn("#F472B6", hdr[9])
        self.assertEqual(len(hdr), 11)
        self.assertEqual(hdr[10], "&r")
        self.assertEqual(hdr, compact["header-footer"]["designs"]["default"]["header"])
        logo_bottom = (7 - logo_extra["ascent"]) + logo_extra["height"]  # 51px from logo line top
        self.assertLess(logo_bottom, (1 + 5) * 9, "Dasar logo 80x52 harus berhenti sebelum baris tagline IP")
        ftr = with_logo["header-footer"]["designs"]["default"]["footer"]

        # Default scoreboard v3.8: chained Bedrock (%bedrock%=true) then Java (%bedrock%=false), 8 rows each
        sbs = with_logo["scoreboard"]["scoreboards"]
        self.assertEqual(list(sbs.keys()), ["scoreboard-bedrock", "scoreboard-1.20.3+"], "Bedrock chain harus SEBELUM fallback Java")
        sb_bed = sbs["scoreboard-bedrock"]
        sb_logo = sbs["scoreboard-1.20.3+"]
        self.assertEqual(sb_bed["display-condition"], "%bedrock%=true")
        self.assertEqual(sb_logo["display-condition"], "%bedrock%=false")
        self.assertEqual(sb_logo["title"], "%animation:SB_Kicker%")
        self.assertEqual(sb_bed["title"], "%animation:SB_Kicker%")
        logo_lines = sb_logo["lines"]
        bed_lines = sb_bed["lines"]
        self.assertEqual(len(logo_lines), 8)
        self.assertEqual(len(bed_lines), 8)
        self.assertEqual(logo_lines[0], f"&r{wordmark_char}&r", "Java: wordmark TANPA spasi (centering dari PNG 118px simetris)")
        self.assertEqual(bed_lines[0], f"&r{' ' * 9}{wordmark_char}{' ' * 9}&r", "Bedrock: 9 spasi kiri = 9 spasi kanan agar kursor di tengah")
        self.assertEqual(bed_lines[1:], logo_lines[1:], "Baris 1..7 Java & Bedrock harus identik")
        self.assertTrue(all(line.strip() for line in logo_lines + bed_lines), "Tidak boleh ada baris kosong di scoreboard v3.8")
        for line in logo_lines + bed_lines:
            self.assertTrue(any(0xE715 <= ord(ch) <= 0xE720 for ch in line), f"Baris tanpa ikon PUA: {line}")
        self.assertIn("%luckperms_prefix%", logo_lines[2])
        for doc_lines in (sb_new["lines"], logo_lines, bed_lines):
            self.assertLessEqual(len(doc_lines), 15)
            self.assertEqual(len(doc_lines), len(set(doc_lines)))

        alt = yaml.safe_load((sp_tab / "scoreboard-full-no-logo.yml").read_text(encoding="utf-8"))
        alt_lines = alt["scoreboard-1.20.3+"]["lines"]
        self.assertEqual(len(alt_lines), 9)
        self.assertEqual(len(alt_lines), len(set(alt_lines)), "Baris scoreboard alternatif harus unik")
        self.assertTrue(any("%statistic_player_kills%" in l for l in alt_lines))
        self.assertTrue(any("griefprevention" in l for l in alt_lines))

        # Zero line/bar glyphs & zero Separator refs anywhere in UI (bossbar plugin config excluded)
        forbidden_lines = ("─", "━", "┃", "│", "▰", "▱", "┄", "╌", "﹘", "﹣")
        forbidden_refs = ("Separator", "%animation:Bullet%", "%animation:Clock%")
        for blob in (hdr, ftr, logo_lines, bed_lines, alt_lines, sb_new["lines"], fixed):
            joined = "\n".join(blob)
            for bad in forbidden_lines + forbidden_refs:
                self.assertNotIn(bad, joined)
            plain = re.sub(r"<[^>]*>", "", joined)
            for cmd in re.findall(r"/[^\s&%'\"]+", plain):
                self.assertRegex(cmd, r"^/[A-Za-z0-9_]+$", f"Slash command di TAB wajib ASCII murni: {cmd}")

        # animations.yml: Nautical palette, line-free UI, bossbar untouched, no dangling %animation:X%
        anim_raw = (sp_tab / "animations.yml").read_text(encoding="utf-8")
        anims = yaml.safe_load(anim_raw)
        base_anims = yaml.safe_load((ROOT / "templates" / "live" / "TAB-animations.base.yml").read_text(encoding="utf-8"))
        self.assertEqual(anims, base_anims)
        self.assertIn("SB_Kicker", anims)
        self.assertNotIn("Separator", anims)
        self.assertNotIn("Separator_Long", anims)
        self.assertNotIn("Separator_Bottom", anims)
        orig_anim_raw = subprocess.run(
            ["git", "show", "HEAD:templates/live/TAB-animations.base.yml"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
        orig_anims = yaml.safe_load(orig_anim_raw)
        for bb_key in ("BossbarText", "BossbarSlot", "BB_Text_Brand", "BB_Text_Info", "BB_Text_Sparkle"):
            self.assertEqual(anims[bb_key], orig_anims[bb_key], f"Animasi bossbar live {bb_key} tidak boleh berubah")
        for hex_col in ("#F472B6", "#C084FC", "#7DD3FC", "#FDE047"):
            self.assertIn(hex_col.upper(), anim_raw.upper())
        ui_anim_raw = json.dumps(
            {k: v for k, v in anims.items() if not k.startswith(("BB_", "Bossbar"))}, ensure_ascii=False
        )
        for bad in forbidden_lines + ("—",):
            self.assertNotIn(bad, ui_anim_raw, f"UI animation masih punya elemen bergaris: {bad!r}")
        for m in re.finditer(r"^\s*change-interval:\s*(\d+)", anim_raw, re.MULTILINE):
            self.assertEqual(int(m.group(1)) % 50, 0, f"change-interval {m.group(1)} harus kelipatan 50 (aturan TAB)")
        ui_anim_json = ui_anim_raw.upper()
        for stale_hex in ("#7DB7E5", "#AED3F1", "#5FA8DC", "#5CFC76"):
            self.assertNotIn(stale_hex.upper(), ui_anim_json, "Sisa palet Ice Blue lama di UI animations")
            for doc in (with_logo, compact, no_logo):
                self.assertNotIn(stale_hex.upper(), json.dumps(doc, ensure_ascii=False).upper())
        for cfg_name in ("config.yml", "config-compact.yml", "config-no-logo.yml", "config-with-health.yml"):
            text = (sp_tab / cfg_name).read_text(encoding="utf-8")
            for anim_name in set(re.findall(r"%animation:([A-Za-z0-9_]+)%", text)):
                self.assertIn(anim_name, anims, f"{cfg_name} memakai animasi yg tidak ada di animations.yml: {anim_name}")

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
            "preview-live-tab-scoreboard.png",
            "preview-welcome-chat.png",
        ):
            p = DIST / name
            self.assertTrue(p.is_file() and p.stat().st_size > 5000, f"Preview hilang/kecil: {name}")
        nt_doc = ROOT / "docs" / "nametag-explained.png"
        self.assertTrue(nt_doc.is_file() and nt_doc.stat().st_size > 5000)
        logo_4k = DIST / "CIPI-SMP-Logo-HD-3840x1920.png"
        self.assertTrue(logo_4k.is_file() and logo_4k.stat().st_size > 15_000)
        with Image.open(logo_4k) as im4k:
            self.assertEqual(im4k.size, (3840, 1920))
            self.assertEqual(im4k.mode, "RGBA")

    def test_10_server_pack_zip_and_luckperms_preservation(self) -> None:
        from generate import load_config

        cfg_run = load_config("compact")
        by_group = {r["group"]: r for r in cfg_run["ranks"]}
        sp_zip = DIST / "CipiSMP-Server-Pack.zip"
        self.assertTrue(sp_zip.is_file())

        with zipfile.ZipFile(sp_zip) as zf:
            names = set(zf.namelist())
            for required in (
                "ItemsAdder/contents/cipi_ranks/configs/cipi_ranks.yml",
                "Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack",
                "TAB/config.yml",
                "TAB/config-no-logo.yml",
                "TAB/groups.yml",
                "TAB/animations.yml",
                "TAB/scoreboard-full-no-logo.yml",
                "TAB/config-compact.yml",
                "TAB/config-with-health.yml",
                "Essentials/motd-cipi-logo.txt",
                "LuckPerms/live-update-commands.txt",
                "LuckPerms/cipismp-badges-export.json.gz",
                "README-DEPLOY.txt",
            ):
                self.assertIn(required, names)
            self.assertNotIn("Essentials/motd.txt", names, "Jangan menimpa motd.txt live secara otomatis")
            for forbidden in (".mv.db", ".trace.db", "skincache.yml", "users.yml", "playerdata.yml", ".jar"):
                self.assertFalse(any(n.endswith(forbidden) for n in names), f"File sensitif/live ikut terzip: {forbidden}")

            orig = json.loads(
                gzip.open(ROOT / "templates" / "live" / "LuckPerms-export.base.json.gz", "rt", encoding="utf-8").read()
            )
            patched = json.loads(gzip.decompress(zf.read("LuckPerms/cipismp-badges-export.json.gz")).decode("utf-8"))

            # 1) All users & tracks preserved byte-for-byte
            self.assertEqual(orig["users"], patched["users"])
            self.assertEqual(orig["tracks"], patched["tracks"])

            # 2) Every non-prefix node on every original group is preserved in exact order
            for gname, gdata in orig["groups"].items():
                old_non_prefix = [n for n in gdata["nodes"] if n.get("type") != "prefix"]
                new_non_prefix = [n for n in patched["groups"][gname]["nodes"] if n.get("type") != "prefix"]
                self.assertEqual(old_non_prefix, new_non_prefix, f"Permission/weight grup {gname} berubah!")
                new_prefixes = [n for n in patched["groups"][gname]["nodes"] if n.get("type") == "prefix"]
                self.assertEqual(len(new_prefixes), 1)
                r = by_group[gname]
                self.assertEqual(new_prefixes[0]["key"], f"prefix.{r['weight']}.&r{r['char']} &r")

            # 3) Newly created groups (creator, etc.) inherit default and carry their badge
            self.assertEqual(set(patched["groups"]) - set(orig["groups"]), set(by_group) - set(orig["groups"]))

            cmds = zf.read("LuckPerms/live-update-commands.txt").decode("utf-8")
            self.assertIn("lp group co-owner meta unsetprefix 101", cmds)
            self.assertIn("lp group freerank meta unsetprefix 67", cmds)
            self.assertIn("lp creategroup creator", cmds)
            cmd_lines = [ln for ln in cmds.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
            self.assertFalse(any(ln.startswith("lp import") for ln in cmd_lines))
            self.assertTrue(cmds.rstrip().endswith("lp sync"))

            groups_yml = yaml.safe_load(zf.read("TAB/groups.yml").decode("utf-8"))
            self.assertNotIn("Player", groups_yml)
            self.assertNotIn("per-world", groups_yml)
            for r in cfg_run["ranks"]:
                self.assertEqual(groups_yml[r["group"]]["tabprefix"], f"&r{r['char']} &r")
                self.assertEqual(groups_yml[r["group"]]["tagprefix"], f"&r{r['char']} &r")

            motd_raw = zf.read("Essentials/motd-cipi-logo.txt").decode("utf-8").splitlines()
            motd_lines = [ln for ln in motd_raw if ln and not ln.startswith("#")]
            self.assertEqual(len(motd_lines), 11)
            logo_char = next(e["char"] for e in cfg_run["extras"] if e["id"] == "cipi_logo")
            self.assertIn(logo_char, motd_lines[0])
            self.assertEqual(motd_lines[1:6], ["&r"] * 5, "5 spacer '&r' wajib agar teks tidak menimpa logo voxel 52px")
            self.assertIn("{DISPLAYNAME}", motd_lines[7])
            for cmd in re.findall(r"(?<!<)/[^\s&]+", "\n".join(motd_lines)):
                self.assertRegex(cmd, r"^/[A-Za-z0-9_]+$", f"Slash command di MOTD wajib ASCII murni: {cmd}")

    def test_11_vanilla_server_pack_no_itemsadder(self) -> None:
        vp_zip = DIST / "CipiSMP-Vanilla-Server-Pack.zip"
        self.assertTrue(vp_zip.is_file())
        vanilla_bytes = (DIST / "CipiSMP-Ranks-Java-Vanilla.zip").read_bytes()
        expected_sha1 = hashlib.sha1(vanilla_bytes).hexdigest()

        with zipfile.ZipFile(vp_zip) as zf:
            names = set(zf.namelist())
            self.assertFalse(any(n.startswith("ItemsAdder/") for n in names), "Paket Vanilla tidak boleh berisi ItemsAdder")
            for required in (
                "TAB/config.yml",
                "TAB/config-with-health.yml",
                "TAB/config-no-logo.yml",
                "TAB/groups.yml",
                "Essentials/motd-cipi-logo.txt",
                "LuckPerms/live-update-commands.txt",
                "Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack",
                "_UPLOAD-KE-HOSTING/CipiSMP-Ranks-Java-Vanilla.zip",
                "_UPLOAD-KE-HOSTING/SHA1.txt",
                "README-DEPLOY.txt",
            ):
                self.assertIn(required, names)
            self.assertEqual(zf.read("_UPLOAD-KE-HOSTING/CipiSMP-Ranks-Java-Vanilla.zip"), vanilla_bytes)
            self.assertEqual(zf.read("_UPLOAD-KE-HOSTING/SHA1.txt").decode("utf-8").strip(), expected_sha1)
            tab_cfg = yaml.safe_load(zf.read("TAB/config.yml").decode("utf-8"))
            self.assertFalse(tab_cfg["playerlist-objective"]["enabled"])
            self.assertTrue(tab_cfg["layout"]["enabled"])
            self.assertEqual(tab_cfg["layout"]["layouts"]["default"]["slot-count"], 60)

    def test_12_craftengine_server_pack_preserves_font_and_codepoints(self) -> None:
        ce_zip = DIST / "CipiSMP-CraftEngine-Server-Pack.zip"
        self.assertTrue(ce_zip.is_file())
        base = "CraftEngine/resources/cipi_ranks"
        with zipfile.ZipFile(ce_zip) as zf:
            names = set(zf.namelist())
            self.assertFalse(any(n.startswith("ItemsAdder/") for n in names))
            self.assertNotIn("CraftEngine/config.yml", names, "Jangan menimpa config.yml CraftEngine (___version___ sensitif)")
            self.assertIn("CraftEngine/config-cipi-patch.yml", names)
            self.assertIn("CraftEngine/config.v148.ready.yml", names)
            ce_cfg = yaml.safe_load(zf.read("CraftEngine/config.v148.ready.yml").decode("utf-8"))
            self.assertEqual(str(ce_cfg["___version___"]), "148")
            rp = ce_cfg["resource-pack"]
            self.assertEqual(rp["packs"]["default"]["type"], "mcpacks")
            self.assertEqual(rp["supported-version"]["min"], "1.21.4")
            self.assertTrue(rp["override-uniform-font"])
            self.assertFalse(rp["delivery"]["kick-if-declined"])
            self.assertFalse(rp["delivery"]["strict-player-uuid-validation"])
            self.assertFalse(rp["cache-resource-files"], "Cache CE harus OFF agar logo lama tidak nyangkut")
            self.assertEqual(ce_cfg["bedrock"]["font"]["exclude"], ["^minecraft:default$"])
            self.assertEqual(ce_cfg["image"]["offset-characters"][-256], chr(92) + 'uf814')  # CE menyimpan escape mentah & decode via CharacterUtils.convertIfUnicode
            self.assertEqual(ce_cfg["image"]["offset-characters"][256], chr(92) + 'uf844')
            self.assertIn(f"{base}/configuration/images.yml", names)
            self.assertIn("Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack", names)

            font = json.loads(zf.read(f"{base}/resourcepack/assets/minecraft/font/default.json").decode("utf-8"))
            self.assertEqual(
                [p["id"] for p in font["providers"]],
                ["minecraft:include/space", "minecraft:include/default", "minecraft:include/unifont"],
                "Font vanilla wajib utuh agar CraftEngine append, bukan hapus teks",
            )

            images = yaml.safe_load(zf.read(f"{base}/configuration/images.yml").decode("utf-8"))["images"]
            page_base = int(self.page, 16) << 8
            expected = {r["id"]: chr(page_base + i) for i, r in enumerate(self.ranks)}
            expected.update({e["id"]: chr(page_base + len(self.ranks) + i) for i, e in enumerate(self.extras)})
            self.assertEqual(len(images), len(expected))
            for img_id, char in expected.items():
                entry = images[f"cipi_ranks:{img_id}"]
                self.assertEqual(entry["char"], char)
                self.assertEqual(entry["font"], "minecraft:default")
                self.assertGreaterEqual(entry["height"], entry["ascent"])
                tex_path = f"{base}/resourcepack/assets/{entry['file'].replace(':', '/textures/', 1)}"
                self.assertIn(tex_path, names)

    def test_13_hd_logo_and_nautical_ping_sprites(self) -> None:
        """v3.8: 640x416 (8x of 80x52) crisp 3D voxel logo, 118x9 symmetric wordmark, 9 UI icons + ping sprites."""
        ns = self.cfg["namespace"]
        targets = [
            (DIST / "CipiSMP-Ranks-Java-Vanilla.zip", f"assets/{ns}/textures/font/rank/", "assets/minecraft/textures/gui/sprites/icon/"),
            (DIST / "CipiSMP-Ranks-ItemsAdder.zip", f"contents/{ns}/resourcepack/assets/{ns}/textures/font/rank/", f"contents/{ns}/resourcepack/assets/minecraft/textures/gui/sprites/icon/"),
            (
                DIST / "CipiSMP-CraftEngine-Server-Pack.zip",
                f"CraftEngine/resources/cipi_ranks/resourcepack/assets/{ns}/textures/font/v38_big/",
                "CraftEngine/resources/cipi_ranks/resourcepack/assets/minecraft/textures/gui/sprites/icon/",
            ),
        ]
        ui_ids = ("ui_clock", "ui_star", "ui_coin", "ui_shard", "ui_players", "ui_signal", "ui_globe", "ui_sword", "ui_shield")
        extras_by_id = {e["id"]: e for e in self.cfg["extras"]}
        for zip_path, rank_prefix, icon_prefix in targets:
            with zipfile.ZipFile(zip_path) as zf:
                with Image.open(io.BytesIO(zf.read(rank_prefix + "cipi_logo.png"))) as logo:
                    logo = logo.convert("RGBA")
                    self.assertEqual(logo.size, (640, 416), f"{zip_path.name}: logo bukan 8x voxel 640x416 (80x52)")
                    alpha = logo.getchannel("A")
                    bbox = alpha.getbbox()
                    self.assertIsNotNone(bbox)
                    x0, y0, x1, y1 = bbox  # type: ignore[misc]
                    self.assertGreaterEqual(x0, 8, "Outline kiri menyentuh tepi tekstur (terpotong)")
                    self.assertLessEqual(x1, 632, "Twinkle kanan menyentuh tepi tekstur (terpotong)")
                    self.assertGreaterEqual(y0, 8)
                    self.assertLessEqual(y1, 408)
                    hist = alpha.histogram()
                    self.assertGreater(hist[255], 10_000, "Bodi logo voxel harus solid opaque")
                    self.assertEqual(sum(hist[1:255]), 0, "Voxel 8x NEAREST harus tajam 100% (tanpa alpha tepi blur)")
                with Image.open(io.BytesIO(zf.read(rank_prefix + "cipi_wordmark.png"))) as wm:
                    wm = wm.convert("RGBA")
                    self.assertEqual(wm.size, (944, 72), f"{zip_path.name}: wordmark bukan 8x 944x72 (118x9)")
                    wbb = wm.getchannel("A").getbbox()
                    self.assertIsNotNone(wbb)
                    left_pad = wbb[0]  # type: ignore[index]
                    right_pad = wm.width - wbb[2]  # type: ignore[index]
                    self.assertEqual(left_pad, right_pad, f"Wordmark TIDAK simetris: kiri {left_pad} != kanan {right_pad}")
                    self.assertEqual(left_pad, 280, "Padding transparan harus tepat 35px logis (280px @8x) di tiap sisi")
                for uid in ui_ids:
                    ex = extras_by_id[uid]
                    up = ex.get("upscale", self.cfg.get("upscale", 4))
                    expected = (ex["width"] * up, ex["height"] * up)
                    with Image.open(io.BytesIO(zf.read(f"{rank_prefix}{uid}.png"))) as uim:
                        self.assertEqual(uim.size, expected, f"{zip_path.name}: {uid} bukan {expected}")
                        self.assertIsNotNone(uim.convert("RGBA").getbbox(), f"{uid} kosong/transparan")
                for name in ("ping_1.png", "ping_2.png", "ping_3.png", "ping_4.png", "ping_5.png", "ping_unknown.png"):
                    self.assertIn(icon_prefix + name, zf.namelist(), f"{zip_path.name} kurang sprite {name}")
                with Image.open(io.BytesIO(zf.read(icon_prefix + "ping_1.png"))) as p1:
                    self.assertIsNone(p1.convert("RGBA").getbbox(), "ping_1 (slot dummy @1000ms) harus transparan penuh")
                with Image.open(io.BytesIO(zf.read(icon_prefix + "ping_5.png"))) as p5:
                    p5 = p5.convert("RGBA")
                    self.assertEqual(p5.size, (40, 32), "Sprite ping 4x HD dari 10x8 vanilla")
                    raw = p5.tobytes()
                    opaque = [(raw[i], raw[i + 1], raw[i + 2]) for i in range(0, len(raw), 4) if raw[i + 3] > 200]
                    self.assertTrue(any(b > r + 40 for r, g, b in opaque), "ping_5 harus punya sisi sky/lilac")
                    self.assertTrue(any(r > g + 60 for r, g, b in opaque), "ping_5 harus punya sisi pink Nautical")
                    self.assertFalse(
                        any(g > 220 and r < 120 and b < 120 for r, g, b in opaque),
                        "Masih ada hijau neon vanilla pada ping_5",
                    )
        ce_only = DIST / "CipiSMP-CE-ResourcePack-v3.8.zip"
        self.assertTrue(ce_only.is_file(), "ZIP 1-klik khusus CraftEngine wajib ada")
        with zipfile.ZipFile(ce_only) as zf:
            names = zf.namelist()
            self.assertIn("cipi_ranks/configuration/images.yml", names)
            self.assertIn("cipi_ranks/CE-FIX-CEPAT.txt", names)
            im_yml = zf.read("cipi_ranks/configuration/images.yml").decode("utf-8")
            self.assertIn(f"file: {ns}:font/v38_big/cipi_logo.png", im_yml)
            self.assertNotIn("font/rank/", im_yml, "Path lama font/rank/ berisiko kena cache CE")
            self.assertNotIn("font/v38_final/", im_yml, "Path v38_final lama tidak boleh dipakai lagi")
            logo_p = f"cipi_ranks/resourcepack/assets/{ns}/textures/font/v38_big/cipi_logo.png"
            with Image.open(io.BytesIO(zf.read(logo_p))) as lg:
                self.assertEqual(lg.size, (640, 416))
        logo4k = DIST / "CIPI-SMP-Logo-HD-3840x1920.png"
        self.assertTrue(logo4k.is_file())
        with Image.open(logo4k) as l4:
            self.assertEqual(l4.size, (3840, 1920))


if __name__ == "__main__":
    unittest.main()
