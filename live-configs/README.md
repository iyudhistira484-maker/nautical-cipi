# Live Configs Snapshot (DeluxeMenus + EconomyShopGUI)

Sumber: upload pengguna di `origin/main` commit **`3b822b5`** (`archive-2026-12-07T043104Z.tar.gz`, 2026-12-07 11:31 WIB).

Hanya file **YAML konfigurasi** yang disimpan di sini:
- `DeluxeMenus/config.yml` + `DeluxeMenus/gui_menus/*.yml` (11 menu live)
- `EconomyShopGUI/config.yml`, `sections/*.yml`, `shops/*.yml`, `LanguageFiles/lang-en.yml`

Tidak ada database (`.db`), cache skull/texture, log transaksi, UUID pemain, atau file `.jar`/arsip.
Sudah diverifikasi tidak mengandung webhook/token/password/API key.

`generate_gui.py` menjalankan `tools/apply_cipi_gui.py` terhadap snapshot ini secara deterministik
untuk menghasilkan `build/cipi-gui-pack/Live-Patched/` + `dist/CipiSMP-Live-Configs-Patched-v3.9.zip`
(harga, slot, permission & command produk dijaga 100%; diuji di `tests/test_gui.py::test_15`).
Satu-satunya perubahan command yang disetujui pengguna adalah wiring navigasi hub:
tombol `back` di 8 submenu → `[openmenu] cipimenu`, link `warps`/`rtp`/`discord` di `/guide` → `[openmenu]`,
dan alias `/menu` pada hub (opt-out: `--no-hub-nav` dan `--no-menu-alias`).

Jika konfigurasi di server berubah lagi nanti, jalankan patcher langsung ke folder `plugins/` terbaru:
```bash
python3 dist/apply-cipi-gui.py --plugins /path/to/plugins --out /path/to/plugins-patched --install-hub --add-rtp-worlds
```
