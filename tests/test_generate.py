"""Automated checks for generated CipiSMP Nautical rank packs."""
from __future__ import annotations

import gzip
import hashlib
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
        self.assertTrue(base["layout"]["enabled"], "Base live awalnya memakai layout")
        self.assertFalse(no_logo["layout"]["enabled"], "v3.6: layout default OFF agar tidak penuh 80 slot dummy/ping")
        self.assertFalse(no_logo["playerlist-objective"]["enabled"])
        self.assertEqual(no_logo["placeholders"]["time-format"], "hh:mm a")
        base["layout"]["enabled"] = False
        base["playerlist-objective"]["enabled"] = False
        base["placeholders"]["time-format"] = "hh:mm a"
        self.assertEqual(base, no_logo, "Ada pengaturan lain di TAB config live yang ikut berubah!")

        # Health variant: identical to with-logo config except belowname-objective enabled + '❤' title
        with_logo = yaml.safe_load((sp_tab / "config.yml").read_text(encoding="utf-8"))
        with_hp = yaml.safe_load((sp_tab / "config-with-health.yml").read_text(encoding="utf-8"))
        self.assertFalse(with_logo["layout"]["enabled"])
        self.assertFalse(with_logo["belowname-objective"]["enabled"])
        self.assertTrue(with_hp["belowname-objective"]["enabled"])
        self.assertEqual(with_hp["belowname-objective"]["title"], "&c❤")
        self.assertEqual(with_hp["belowname-objective"]["value"], "%health%")
        bn_a = dict(with_logo["belowname-objective"], enabled=True, title="&c❤")
        self.assertEqual(bn_a, with_hp["belowname-objective"])
        with_hp["belowname-objective"] = with_logo["belowname-objective"]
        self.assertEqual(with_logo, with_hp)

        # Optional 4-column layout variant keeps layout ON but still bossbar-safe & plo OFF
        with_layout = yaml.safe_load((sp_tab / "config-with-layout.yml").read_text(encoding="utf-8"))
        self.assertTrue(with_layout["layout"]["enabled"])
        self.assertFalse(with_layout["playerlist-objective"]["enabled"])

        # v3.6 header: 5 blank lines ABOVE logo (bossbar clearance) + 5 blank lines BELOW logo (40px hang)
        hdr = with_logo["header-footer"]["designs"]["default"]["header"]
        logo_char = next(e["char"] for e in cfg_run["extras"] if e["id"] == "cipi_logo")
        self.assertEqual(hdr[:5], ["", "", "", "", ""])
        self.assertIn(logo_char, hdr[5])
        self.assertEqual(hdr[6:11], ["", "", "", "", ""])
        self.assertEqual(hdr[11], "%animation:Separator_Long%")
        self.assertEqual(hdr[11], with_layout["header-footer"]["designs"]["default"]["header"][11])
        logo_bottom = (7 - 8) + 48  # 47px
        self.assertLess(logo_bottom, 6 * 9)

        # Default scoreboard NOW includes the CIPI SMP logo (13 unique lines, 5 spacers under logo)
        sb_logo = with_logo["scoreboard"]["scoreboards"]["scoreboard-1.20.3+"]
        logo_lines = sb_logo["lines"]
        self.assertEqual(len(logo_lines), 13)
        self.assertIn(logo_char, logo_lines[0])
        self.assertEqual(logo_lines[1:6], ["&0 ", "&1 ", "&2 ", "&3 ", "&4 "])
        self.assertEqual(len(logo_lines), len(set(logo_lines)), "Baris scoreboard berlogo harus unik")
        for doc_lines in (sb_new["lines"], logo_lines):
            self.assertLessEqual(len(doc_lines), 15)
            self.assertEqual(len(doc_lines), len(set(doc_lines)))

        alt = yaml.safe_load((sp_tab / "scoreboard-full-no-logo.yml").read_text(encoding="utf-8"))
        alt_lines = alt["scoreboard-1.20.3+"]["lines"]
        self.assertLessEqual(len(alt_lines), 15)
        self.assertEqual(len(alt_lines), len(set(alt_lines)), "Baris scoreboard alternatif harus unik")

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
                "TAB/config-with-layout.yml",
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
            self.assertEqual(motd_lines[1:6], ["&r"] * 5, "5 spacer '&r' wajib agar teks tidak menimpa logo 48px")
            self.assertIn("{DISPLAYNAME}", motd_lines[7])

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
            self.assertFalse(tab_cfg["layout"]["enabled"])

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


if __name__ == "__main__":
    unittest.main()
