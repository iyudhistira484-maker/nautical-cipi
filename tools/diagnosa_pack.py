#!/usr/bin/env python3
"""Diagnosa cepat server CipiSMP (Pterodactyl / VPS) — stdlib saja, tanpa install apa pun.

Jalankan dari root server (folder yang berisi server.properties & plugins/):
    python3 diagnosa-pack.py
Tidak mengubah/menghapus file apa pun (read-only).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path.cwd()
PLUGINS = ROOT / "plugins"


def fmt_time(p: Path) -> str:
    return dt.datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")


def main() -> int:
    print("=" * 64)
    print(f" DIAGNOSA PACK CIPI SMP — {ROOT}")
    print("=" * 64)

    # 1. Cari JAR/ZIP korup di plugins/ (penyebab 'zip END header not found')
    print("\n[1] CEK FILE JAR/ZIP KORUP DI plugins/ (penyebab 'zip END header not found')")
    corrupt: list[str] = []
    candidates = [p for p in PLUGINS.rglob("*") if p.is_file() and p.suffix.lower() in (".jar", ".zip")]
    for p in sorted(candidates):
        try:
            with zipfile.ZipFile(p) as zf:
                zf.infolist()
        except Exception as exc:  # BadZipFile / EOFError / OSError
            corrupt.append(f"  RUSAK: {p.relative_to(ROOT)} ({p.stat().st_size} bytes) -> {exc}")
    if corrupt:
        print("\n".join(corrupt))
        print("  -> Pindahkan file di atas keluar dari plugins/ lalu upload ulang dari sumber resmi!")
    else:
        print(f"  OK: {len(candidates)} file .jar/.zip valid (tidak ada yang korup).")

    # 2. server.properties
    print("\n[2] CEK server.properties")
    props = ROOT / "server.properties"
    if props.is_file():
        for key in ("resource-pack", "resource-pack-sha1", "require-resource-pack"):
            val = ""
            for line in props.read_text(encoding="utf-8", errors="replace").splitlines():
                if line.startswith(key + "="):
                    val = line.split("=", 1)[1].strip()
                    break
            if key in ("resource-pack", "resource-pack-sha1"):
                print(f"  {'OK (kosong)' if not val else 'BAHAYA (harus KOSONG!)'}: {key}={val!r}")
            else:
                print(f"  INFO: {key}={val!r}")
    else:
        print("  server.properties tidak ditemukan — jalankan script ini di root server!")

    # 3. Cache URL mcpacks CraftEngine vs cipi_ranks/images.yml
    print("\n[3] CEK CACHE UPLOAD CRAFTENGINE vs FILE cipi_ranks")
    cache_file = PLUGINS / "CraftEngine" / "cache" / "mcpacks_default.json"
    images_yml = PLUGINS / "CraftEngine" / "resources" / "cipi_ranks" / "configuration" / "images.yml"
    logo_new = PLUGINS / "CraftEngine" / "resources" / "cipi_ranks" / "resourcepack" / "assets" / "cipi_ranks" / "textures" / "font" / "v38_final" / "cipi_logo.png"
    print(f"  Tekstur voxel v38_final (60x38) ada? {'YA' if logo_new.is_file() else 'TIDAK — ekstrak ulang pack v3.8 final!'}")
    if images_yml.is_file():
        txt = images_yml.read_text(encoding="utf-8", errors="replace")
        print(f"  images.yml menunjuk font/v38_final/? {'YA' if 'font/v38_final/' in txt else 'TIDAK (masih versi lama!)'}")
        print(f"  images.yml mtime : {fmt_time(images_yml)}")
    else:
        print("  images.yml TIDAK ADA — cipi_ranks belum diekstrak ke plugins/CraftEngine/resources/!")
    if cache_file.is_file():
        print(f"  mcpacks_default.json mtime : {fmt_time(cache_file)}")
        try:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            print(f"  URL aktif : {data.get('url')}")
            print(f"  SHA1 aktif: {data.get('sha1')}")
        except Exception as exc:
            print(f"  Gagal baca cache JSON: {exc}")
        if images_yml.is_file() and cache_file.stat().st_mtime < images_yml.stat().st_mtime:
            print("  >>> MASALAH DITEMUKAN: cache URL LEBIH TUA dari images.yml!")
            print("      Restart server TIDAK meng-upload pack baru. Jalankan 'ce reload all' di konsol!")
    else:
        print("  mcpacks_default.json BELUM ADA -> CraftEngine belum pernah upload pack. Jalankan 'ce reload all'!")

    # 4. Geyser .mcpack Bedrock
    print("\n[4] CEK GEYSER BEDROCK .mcpack")
    packs_dir = PLUGINS / "Geyser-Spigot" / "packs"
    mcpacks = list(packs_dir.glob("*.mcpack")) if packs_dir.is_dir() else []
    if not mcpacks:
        print("  TIDAK ADA .mcpack di plugins/Geyser-Spigot/packs/ (pemain HP tidak akan melihat badge/ikon).")
    for p in sorted(mcpacks):
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        is_v38 = sha.startswith("40685067be27f5da")
        print(f"  {'OK v3.8' if is_v38 else 'BEDA/VERSI LAIN'}: {p.name} ({p.stat().st_size} bytes, sha256={sha[:16]}...)")
    print("\nSelesai. Jika [3] menunjuk cache lebih tua, jalankan di KONSOL server:")
    print("    ce reload all")
    print("lalu tunggu 'host.upload_finished' / pesan sukses reload pack, baru rejoin & Accept.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
