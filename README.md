# CipiSMP Nautical Ranks (Java + Geyser/Bedrock)

Badge rank tekstur bergaya **Nautical Ranks** yang dibuat khusus untuk **CipiSMP** (`cipismp.my.id`) — lengkap dengan konfigurasi **ItemsAdder**, **resource pack Java murni**, **pack Geyser/Bedrock (`.mcpack`)**, **LuckPerms**, dan **TAB**.

![Preview Chat & TAB](dist/preview-ingame.png)

## Nautical Animated GUI Kit (v3.9 — Gaya Ginko Studio)

Modul tambahan mandiri **`generate_gui.py` + `tools/nautical_gui.py`** (tidak menimpa `cipi_ranks`, TAB, LuckPerms, atau Essentials) untuk mereskin **DeluxeMenus 1.14.1** & **EconomyShopGUI 7.3.4** dengan gaya panel pixel-art penuh ala Ginko Studio dalam palet Nautical CipiSMP:

![Preview Main Menu GUI](dist/preview-gui-main-menu.png)
![Preview EconomyShopGUI](dist/preview-gui-shop.png)
![Preview Store & Submenu 4 Baris](dist/preview-gui-store.png)
![Preview Animasi GUI](dist/preview-gui-animated.gif)

- **13 desain panel chest (1 s/d 6 baris, `size` 9..54):** `menu_main` (6), `menu_sub` (4), `menu_store` (4), `shop_sections` (4), `shop_sections_3` (3), `shop_section` (6 = 45 produk + nav bar), `confirm` (3), dan `generic_1..6`. Setiap panel punya plaque judul emas/lilac dengan finial jangkar/mutiara/koin, lampu laut berdenyut, tali tambang, kartu kategori ber-pita ombak, *slot well* cekung, bracket tombol beraksen, serta keel kuningan.
- **31 glyph GUI dipatenkan di `U+F000..U+F01E`** (`minecraft:default`, `ascent: 18`, `height: 32 + 18*rows`, offset `<shift:-11>` = raw `\uf808\uf802`) — bebas tabrakan dengan rank `E700..E720`, spacer CE `E200+`, emoji `E000+`, dan offset `F800..F81D`. Enam desain utama punya **4 frame border** (`_f0.._f3`) untuk gelombang, lampu laut & kilau rivet. Path tekstur baru `cipi_gui:font/gui_v39/` sehingga kebal cache lama.
- **Interior slot 16×16 dicat navy opaque** (`alpha=255`), diverifikasi terhadap `internal:item_browser.png` milik CraftEngine 26.11: menutup background abu-abu vanilla `generic_54`, sementara item, angka stack, durability & hover tetap tergambar di stratum lebih tinggi. Margin atas (di luar finial) dan bawah keel tetap transparan agar inventory pemain tidak pernah tertutup.
- **23 ikon GUI CraftEngine (HD `64×64`, upscale 4× NEAREST dari pixel art `16×16`):** 21 di antaranya **animasi `.png.mcmeta` 8 frame** (`frametime: 2`, `interpolate: false` → loop 0,8 detik tajam tanpa blur): mutiara berkilau, kompas berayun, portal air berputar (`rtp`), peti harta terbuka (`crate`), kunci berkilau (`key`), api nether (`nether`), kurungan soul (`spawner`), bintang vote (`vote`), bubble chat mengetik (`discord`), koin berputar (`coin`), kristal melayang (`shard`), helm penyelam ber-gelembung (`profile`), permata shop (`shop`), panah `next`/`prev`/`back` berdenyut, tombol `close`/`confirm_yes`/`confirm_no`, dan **`wave_filler`** (riak air laut lembut di slot kosong). Dua sisanya statis: `next_off`/`prev_off` & `filler` (transparan + `hide_tooltip`).
  - **Kenapa animasi utama di item `.mcmeta`?** Font bitmap Java dijahit ke atlas statis (`.mcmeta` di `textures/font/` tidak beranimasi). Reopen/paksa ganti title tiap 0,4 detik membuat hover lore kedip & mereset kursor. Animasi di atlas item berjalan mulus **0 lag, 0 flicker, Java + Bedrock**.
  - Semua item memakai **base material vanilla yang tematik** (`heart_of_the_sea`, `compass`, `barrel`, `tripwire_hook`, `magma_cream`, `iron_bars`, `nether_star`, `feather`, `gold_ingot`, `amethyst_shard`, `golden_helmet`, `emerald`, `arrow`, `spectral_arrow`, `barrier`, `lime_dye`, `red_dye`, glass pane) sehingga Bedrock tanpa CE Geyser extension tetap rapi (bukan `paper` polos).
- **Kompatibilitas terverifikasi dari source:**
  - **DeluxeMenus 1.14.1** mem-parse legacy `&`/`&#RRGGBB` + PlaceholderAPI (**bukan MiniMessage**). Gunakan title `'&f%shift_raw_-11%%image_raw_cipi_gui:menu_main%'` (atau karakter raw seperti di `cipi_nautical_menu.yml`). Hook item CraftEngine di DeluxeMenus memakai prefix **`craftengine-`** → `material: craftengine-cipi_gui:pearl` (bukan `craftengine:`). `suppress_default_italics: true` sudah default aktif.
  - **Bedrock/HP:** setiap glyph GUI memakai `bedrock.ui_image: true` + `bedrock.container.pocket-layout: classic` (sudah aktif di `CraftEngine-config-v148-SIAP-PAKAI.yml`). Agar panel background juga tergambar di Bedrock, pastikan CraftEngine Geyser Extension terpasang di `plugins/Geyser-Spigot/extensions/craftengine*.jar`.
- **Isi `dist/CipiSMP-Nautical-GUI-Pack-v3.9.zip`:** `CraftEngine/resources/cipi_gui/`, demo aman `DeluxeMenus/gui_menus/cipi_nautical_menu.yml` (**`/cipimenu`**, tidak membajak `/menu` live), `EconomyShopGUI/cipi-esgui-snippet.yml` (varian title `size` 27/36/54 + `item-model`), dan `CARA-PAKAI-GUI.txt`. Varian `dist/CipiSMP-CE-GUI-Only-v3.9.zip` hanya berisi folder `cipi_gui/` untuk `plugins/CraftEngine/resources/`.
- **Auto-patcher non-destruktif `tools/apply_cipi_gui.py`:** memetakan setiap menu DeluxeMenus & EconomyShopGUI ke panel sesuai `size`, mengganti filler kaca & tombol nav/fitur menjadi ikon animasi sambil **mempertahankan 100% `open_command`, `*_commands` (ASCII murni), `*_requirement`, harga, halaman, dan item shop**. Juga mendeteksi penyebab warning out-of-range shop `Test` (slot ≥ `size`). Default menulis ke folder output baru; `--in-place` membuat backup `*.bak-cipi`.

## Penyelarasan Config Live CipiSMP (v3.8 — Clean Scoreboard + Voxel 3D Logo)

Seluruh file plugin di **`CipiSMP-CraftEngine-Server-Pack.zip`** (serta varian Vanilla & ItemsAdder) dibangun langsung di atas config asli dari arsip `main` (`templates/live/`), menyatu sebagai **satu UI kit dengan badge rank & logo voxel CIPI SMP** (Pink `#F472B6` → Lilac `#C084FC` → Sky `#7DD3FC` + highlight Ice `#F5F3FF` + aksen Gold `#FDE047`):
- **Logo CIPI SMP Voxel 3D (`tools/voxel_logo.py`):** tipografi chunky 3D prosedural di grid piksel integer — outline tinta gelap `#0B0A1A`, *extrude* 3px kanan-bawah, bevel atas es, rongga huruf terbuka, dan *twinkle* emas 4-titik. `CIPI` memakai gradasi es→sky→lilac, `SMP` pink pucat→pink→ungu. Emblem stacked **`80×52` logis** (**2× lebih besar dari master `40×27`**, dirender **8× NEAREST `640×416`**, tajam 100% tanpa blur anti-alias, margin transparan di keempat sisi) + wordmark 1-baris **`118×9` logis** (`944×72` @8×, tinta `48px` di tengah dengan **35px transparan kiri = 35px kanan**) + PNG transparan **`CIPI-SMP-Logo-HD-3840x1920.png`**. Ukuran CraftEngine pack turun dari ±387 KB menjadi **±105 KB**.
- **Clean Scoreboard Kanan (8 baris unik, NOL garis & NOL baris kosong):** judul `✦ ꜱᴛᴀᴛɪꜱᴛɪᴋ ✦` + wordmark voxel `CIPI SMP` 1 baris + 7 baris berikon pixel 7×7 (`ui_clock` `HH:mm · dd/MM/yy`, `ui_star` rank badge, `ui_coin` balance, `ui_shard` shards, `ui_players` online, `ui_signal` ping `ᴍѕ`, `ui_globe` IP). Tanpa `───`, `┃`, `▰▱`, tanpa logo 48px yang menutupi judul, dan tanpa 5 spacer kosong. Tampilan full small-caps; **semua slash command tetap ASCII murni** (`/discord`, `/buy`, `/freerank`, `/onlinestaff`, `/help`, `/menu`).
- **TAB Layout Nautical 3 kolom (`layout` aktif default, `slot-count: 60`):** kolom 1 = `✦ ᴘᴇᴍᴀɪɴ ᴏɴʟɪɴᴇ` + pemain asli ber-badge (slot `3-20`); kolom 2 = `✦ ᴘʀᴏꜰɪʟ ᴋᴀᴍᴜ` (termasuk **badge rank penonton** `%luckperms_prefix%`) + `✦ ᴅᴏᴍᴘᴇᴛ & ꜱᴛᴀᴛ`; kolom 3 = `✦ ɪɴꜰᴏ ꜱᴇʀᴠᴇʀ`, `★ ꜱᴛᴏʀᴇ ᴄɪᴘɪ`, `✦ ᴋᴏᴍᴜɴɪᴛᴀѕ`. Semua skin memakai hash yang **sudah tercache di `skincache.yml` live**. `empty-slot-ping-value: 1000` + `gui/sprites/icon/ping_1.png` transparan → slot dummy tanpa bar hijau; `ping_2..5.png` (`40×32`, 4×) gradasi Nautical. `playerlist-objective` tetap `false`.
- **Header & Footer TAB tanpa garis:** header turun **3 baris** di bawah 2 bossbar + emblem voxel **80×52** + **5 baris** ruang tumpahan (3px clearance ke tagline IP) — total header 11 baris.
- **Scoreboard terpusat di Java & Bedrock (chained via `%bedrock%` bawaan TAB/Floodgate):** `scoreboard-bedrock` (`display-condition: "%bedrock%=true"`) memakai **9 spasi kiri = 9 spasi kanan** karena Bedrock memusatkan glyph HD pada kursor teks (mengabaikan padding transparan PNG); `scoreboard-1.20.3+` (`display-condition: "%bedrock%=false"`) memakai PNG `118×9` tanpa spasi sehingga lebar kotak Java terkunci `118px` untuk semua rank/saldo. Footer bebas `Separator_Long`/`Separator_Slimmer`.
- **`animations.yml` Nautical:** animasi UI bebas karakter garis (`Separator*`, `Bullet`, `Clock` dihapus); rotasi footer 4 tahap sinkron; **animasi bossbar live dipertahankan 100% identik**. Varian: `config-compact.yml` (tanpa layout), `config-with-health.yml` (`20 ❤`), `config-no-logo.yml` & `scoreboard-full-no-logo.yml` (9 baris: tambah `ui_sword` kills/deaths & `ui_shield` klaim).
- **EssentialsX (`Essentials/motd-cipi-logo.txt`):** emblem voxel `80×52` + **5 baris `&r`** (11 baris total) + badge rank `{DISPLAYNAME}` di chat saat join (Java & Bedrock/HP), hanya untuk pemain yang baru masuk. Dinamai `motd-cipi-logo.txt` agar ZIP tidak pernah menimpa `Essentials/motd.txt` live.

![Preview Welcome Chat](dist/preview-welcome-chat.png)

### Nametag di Atas Kepala (Java & Bedrock)

`tagprefix` di `TAB/groups.yml` menampilkan `[BADGE] Nama` melayang di atas karakter saat bertemu di dunia. Di Bedrock/Geyser, awalan Floodgate (`.`/`_`) tetap tampil pada nama; nametag hilang saat pemain jongkok (sneak) dan hanya terlihat dari jarak dekat (aturan bawaan klien Bedrock). Menu Pause / player list Bedrock (Ore UI) tetap hanya menampilkan gamertag Xbox asli tanpa badge/header.

![Ilustrasi Nametag](docs/nametag-explained.png)
- **LuckPerms:** `LuckPerms/live-update-commands.txt` membersihkan semua node `prefix` lama (termasuk bobot `1`, `101`, `99`, `97`, `93`, `92`, `67`) lalu memasang prefix badge tanpa menyentuh permission, parent, weight, atau data 5 pemain. `LuckPerms/config.yml` tidak perlu diubah (`meta-formatting.prefix.format` sudah `["highest"]`).
- **`freerank` (GE CIPI):** bobot `100`, berada tepat di bawah `vip` (`110`) dan di atas `default` (`10`).

![Preview TAB & Scoreboard Live](dist/preview-live-tab-scoreboard.png)

## Daftar 21 Badge + 12 Glyph UI & Logo

Sesuai grup LuckPerms live (`owner` s/d `trainee`, `legend`/`elite`/`mvp`/`vip`, `freerank`, `default`) ditambah 6 grup konten/tambahan (`youtube`, `twitch`, `creator`, `builder`, `developer`, `event`), plus **12 glyph tambahan**: `cipi_logo` (`U+E715`), `cipi_paw` (`U+E716`), `cipi_wordmark` (`U+E717`), dan 9 ikon UI `ui_clock`..`ui_shield` (`U+E718`..`U+E720`).

![Galeri Badge](dist/preview-badges.png)

Tabel lengkap karakter Unicode & placeholder: **[`dist/glyph-map.md`](dist/glyph-map.md)**.

---

## Desain v3 — Full Gradasi (Sesuai Referensi)

- **Tanpa latar hitam & tanpa cap samping:** seluruh isi badge adalah **gradasi warna kiri → kanan** yang cerah, dengan **border 1px terang sewarna gradasi** di keempat sisinya + *inner bevel* halus.
- **21 rank = 21 gradasi unik:** setiap rank punya pasangan warna isi (`color` → `color_to`) dan border (`rim` → `rim_to`) yang berbeda satu sama lain — diuji otomatis agar tidak ada yang kembar.
- **Ikon 7×7 per rank:** mahkota, petir, berlian, pedang, perisai, bintang emas (dengan kilau putih seperti referensi `MEMBER CIPI`), hati, tombol play YouTube, bubble chat Twitch, kamera, palu, kode `<>`, kilau, dan jejak kaki kucing (`paw`).
- **Font piksel 5×5 gaya Nautical:** huruf putih bersih dengan bayangan 1px sewarna gelap (bukan blok hitam).

---

## Cara Kerja (Kenapa Bisa Sama di Java & HP/Bedrock)

Semua badge memakai **karakter Unicode PUA yang dikunci** di halaman **`U+E700`–`U+E720`** (`U+E700`–`U+E714` untuk 21 rank, `U+E715`–`U+E720` untuk logo & ikon UI):
- **Java** membaca karakter tersebut lewat `font_images` ItemsAdder (atau `assets/minecraft/font/default.json` pada pack vanilla).
- **Bedrock/HP (via Geyser)** membaca **karakter yang sama** lewat `font/glyph_E7.png` di dalam `.mcpack` yang dikirim Geyser.
- Karena LuckPerms & TAB menyimpan **karakter Unicode aslinya** (`&r &r`), badge otomatis tampil di chat, TAB list, hologram, dan plugin lain **tanpa perlu menerjemahkan `:placeholder:` untuk Bedrock**.
- Semua PNG badge & ikon UI diskalakan dengan **kelipatan bulat (integer)** (`upscale: 4`), sedangkan emblem voxel & wordmark memakai **`upscale: 8` NEAREST** (`640×416` & `944×72`, alpha murni `0`/`255` tanpa blur) dari generator prosedural `tools/voxel_logo.py` — plus sprite ping Nautical `gui/sprites/icon/ping_*.png` di ketiga pack Java.

---

## File Siap Pakai (`dist/`)

> 📁 **Google Drive:** paket siap pasang juga sudah di-upload ke folder **[CipiSMP-Nautical-Ranks](https://drive.google.com/drive/folders/1pQKiAdI7eS1CUog2Yc0QvPXbGH3Hmya6)** (berisi zip ItemsAdder, `.mcpack` Geyser, zip Configs, `CARA-PAKAI.txt`, dan preview).

| File | Fungsi |
|---|---|
| `CipiSMP-Vanilla-Server-Pack.zip` | **Rekomendasi utama untuk Paper 26.3 (100% gratis, TANPA ItemsAdder).** Relatif ke `plugins/` berisi `Geyser-Spigot/packs/`, `TAB/` (logo + `config-with-health.yml` + `config-no-logo.yml` + `playerlist-objective` off agar bebas warning TAB 6.2.1), `Essentials/motd-cipi-logo.txt`, `LuckPerms/live-update-commands.txt`, plus `_UPLOAD-KE-HOSTING/` (resource pack Java format `97.1` + `SHA1.txt` untuk `server.properties`). |
| `CipiSMP-CraftEngine-Server-Pack.zip` | Alternatif gratis untuk **CraftEngine Community Edition** (support MC 26.3). Berisi `CraftEngine/resources/cipi_ranks/` (`images.yml` dengan kode `U+E700..E720` (21 rank + 12 glyph UI/logo) + `default.json` berisi referensi font vanilla agar CraftEngine *append* dan tidak menghapus teks vanilla), `CraftEngine/config-cipi-patch.yml` (referensi `mcpacks`, `min: 1.21.4`, `strict-player-uuid-validation: false` — `config.yml` asli tidak ditimpa), serta `TAB/`, `LuckPerms/`, `Essentials/`, dan `Geyser-Spigot/packs/`. |
| `CipiSMP-Server-Pack.zip` | Alternatif **hanya jika sudah memakai ItemsAdder versi baru yang support MC 26.3** (`4.0.18` hanya support ≤ `26.2`). Berisi tambahan `ItemsAdder/contents/cipi_ranks/`. Tidak menyertakan `.mv.db`, `users.yml`, `playerdata.yml`, `skincache.yml`, atau `Essentials/motd.txt`. |
| `CipiSMP-Ranks-ItemsAdder.zip` | Berisi `contents/cipi_ranks/...` untuk diekstrak ke `plugins/ItemsAdder/`. Style default `compact` (9px, tidak menumpuk antar-baris chat/TAB). |
| `CipiSMP-Ranks-Bedrock.mcpack` | Taruh di `plugins/Geyser-Spigot/packs/` agar pemain HP/Bedrock melihat badge yang sama (1× piksel logis di tengah sel 128×128, sama seperti pack Nautical asli). |
| `CipiSMP-Ranks-Java-Vanilla.zip` | Alternatif **tanpa ItemsAdder** (resource pack Java mandiri). Jangan dipakai bersamaan dengan pack ItemsAdder. |
| `CipiSMP-Ranks-*-chunky.*` | Varian `chunky` (**11px**, bingkai ganda + celah 1px persis proporsi gambar referensi). Cocok untuk **GUI/scoreboard/menu/hologram** — jangan dipakai untuk chat/TAB 9px karena barisnya akan saling meniban 2px. |
| `CipiSMP-CE-ResourcePack-v3.8.zip` | **ZIP 1-klik khusus CraftEngine:** hapus `plugins/CraftEngine/resources/cipi_ranks/` lama, lalu ekstrak ini ke `plugins/CraftEngine/resources/` (path `font/v38_big/` anti-cache + `CE-FIX-CEPAT.txt`). **Wajib:** setelah server `Done`, jalankan `ce reload all` di konsol — restart saja TIDAK meng-upload pack baru (CE membaca `cache/mcpacks_default.json` lama saat startup). Server-Pack juga membawa `diagnosa-pack.py` (`python3 diagnosa-pack.py` di root server) untuk mendeteksi JAR korup & cache mcpacks basi. |
| `TAB-config-v3.8-SIAP-PAKAI.yml` | Siap timpa ke `plugins/TAB/config.yml` (Layout Nautical 3 kolom + clean scoreboard 8 baris berikon). |
| `TAB-animations-v3.8-SIAP-PAKAI.yml` | **Wajib ditimpa bersama config** ke `plugins/TAB/animations.yml` (palet Nautical tanpa garis). |
| `TAB-config-compact-v3.8.yml` / `TAB-config-with-health-v3.8.yml` | Varian `config.yml`: tanpa kolom info / dengan `20 ❤` di bawah nametag. |
| `CIPI-SMP-Logo-HD-3840x1920.png` | Logo CIPI SMP voxel 3D transparan **4K (`3840×1920`)** untuk thumbnail, banner, & Discord. |
| `CipiSMP-Ranks-Configs.zip` | Semua file di `configs/` + `glyph-map.md` dalam satu unduhan. |
| `CARA-PAKAI.txt` | Panduan singkat v3.8 + langkah upgrade dari v3.7 (juga di Google Drive). |
| `configs/luckperms-commands.txt` | Perintah `lp group ... meta setprefix` siap tempel di konsol. |
| `configs/TAB-groups.yml` | Drop-in `plugins/TAB/groups.yml` (prefix semua grup + fallback `_DEFAULT_`). |
| `configs/TAB-config-ready.yml` | Varian Nautical tanpa logo (header teks Nautical + clean scoreboard 8 baris, layout off). |
| `configs/TAB-config-snippet.yml` | Cuplikan 2 bagian saja kalau kamu ingin menyalin manual ke `config.yml`. |
| `configs/EssentialsX-chat-snippet.yml` | Contoh format chat EssentialsX. |

---

## Panduan Pasang di Server CipiSMP

> **Backup dulu** `plugins/LuckPerms/`, `plugins/TAB/`, dan `plugins/ItemsAdder/` sebelum mengubah apa pun.

### Jalur Utama — CraftEngine 26.11 (Setup Live CipiSMP Saat Ini)

1. Timpa `plugins/TAB/config.yml` dengan `dist/TAB-config-v3.8-SIAP-PAKAI.yml` **dan** `plugins/TAB/animations.yml` dengan `dist/TAB-animations-v3.8-SIAP-PAKAI.yml` (jangan hapus `skincache.yml`).
2. **Hapus** folder lama `plugins/CraftEngine/resources/cipi_ranks/`, lalu ekstrak **`dist/CipiSMP-CE-ResourcePack-v3.8.zip`** ke `plugins/CraftEngine/resources/` (berisi emblem voxel `640×416`, wordmark, 9 ikon `ui_*`, & sprite ping Nautical di path anti-cache `font/v38_big/`). Pastikan `resource-pack=` & `resource-pack-sha1=` di `server.properties` **kosong** dan `resource-pack.cache-resource-files: false` di `CraftEngine/config.yml` agar pack lama tidak menimpa/ter-cache. LuckPerms tidak berubah (prefix rank `E700..E714` tetap).
3. Jalankan di konsol (tanpa `/`): `tab reload` lalu `ce reload all`. Tunggu upload pack baru ke `mcpacks.dev` selesai.
4. **Wajib rejoin & Accept resource pack** (atau `F3+T` di Java) karena tekstur & SHA1 pack berubah — `tab reload` saja tidak memperbarui logo/ping. Jika `Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack` ikut diganti, lakukan restart penuh.

### Jalur A — Pakai ItemsAdder (Alternatif)

> **Jalan pintas:** ekstrak `dist/CipiSMP-Server-Pack.zip` langsung di dalam `plugins/`, jalankan isi `LuckPerms/live-update-commands.txt` dari konsol, `/iazip` (lalu upload `generated.zip` ke Dropbox), `/tab reload`, lalu **restart penuh**. Langkah 1–4 di bawah menjelaskan isi per bagian jika ingin memasang manual.

1. **Pasang konten ItemsAdder**
   - Ekstrak `dist/CipiSMP-Ranks-ItemsAdder.zip` ke dalam folder `plugins/ItemsAdder/`.
   - Pastikan hasilnya menjadi:
     ```
     plugins/ItemsAdder/contents/cipi_ranks/configs/cipi_ranks.yml
     plugins/ItemsAdder/contents/cipi_ranks/resourcepack/assets/cipi_ranks/textures/font/rank/*.png
     ```
   - Jalankan `/iazip` dari konsol/game.
   - Di `ItemsAdder/config.yml` kamu saat ini memakai **`external-host` (Dropbox)**. Setelah `/iazip` selesai, upload ulang `generated.zip` yang baru ke hosting/Dropbox kamu dan perbarui `resource-pack.hosting.external-host.url` bila link-nya berubah.

2. **Pasang pack Bedrock di Geyser**
   - Salin `dist/CipiSMP-Ranks-Bedrock.mcpack` ke `plugins/Geyser-Spigot/packs/`.
   - Geyser akan mengirim pack ini otomatis ke pemain Bedrock saat masuk. **Jangan** beri nama/UUID yang sama dengan pack Nautical bawaan orang lain — UUID pack ini sudah unik untuk CipiSMP.

3. **Pasang prefix di LuckPerms**
   - **Cara 1 (konsol — direkomendasikan untuk server live):** jalankan semua baris di `build/server-pack/LuckPerms/live-update-commands.txt` (di dalam `CipiSMP-Server-Pack.zip`) **tanpa tanda `/`** dari konsol Pterodactyl. File ini otomatis menjalankan `meta unsetprefix` untuk bobot lama (`1`, `101`, `99`, `97`, `93`, `92`, `67`) agar prefix teks lama tidak ikut terpilih, lalu memasang prefix badge. **Jangan** menjalankan `/lp import` pada server live karena akan menimpa seluruh database LP dengan snapshot 22 Nov 2026.
   - **Cara 2 (web editor `/lp editor` — paling aman dari masalah paste konsol):** buka grup terkait, salin karakter dari kolom **Karakter** di [`dist/glyph-map.md`](dist/glyph-map.md), lalu tambahkan permission:
     ```text
     prefix.<berat>.&r<karakter> &r
     ```
     Contoh untuk grup `owner`: `prefix.1000.&r &r` → klik **+ Add** → **Save** → jalankan perintah apply yang diberikan web editor.
   - Bobot sudah diatur agar **staff selalu menang di atas rank donasi** (misal `admin` = 600 > `legend` = 140 > `default` = 10).

4. **Sinkronkan TAB**
   - Dari `CipiSMP-Server-Pack.zip`: `TAB/config.yml` memakai Layout Nautical 3 kolom + clean scoreboard 8 baris berikon, dan **`TAB/animations.yml` wajib ikut ditimpa**. Pilihan lain: `TAB/config-compact.yml` (tanpa kolom info), `TAB/config-no-logo.yml` (tanpa logo, 8 baris berikon), atau `TAB/config-with-health.yml` (**`20 ❤` di bawah nametag**). `TAB/groups.yml` sudah bersih dari grup palsu `Player`/`world1`.
   - Jika memasang manual ke config yang sudah kamu edit lagi setelah arsip `main`, cukup salin `sorting-types` dan `primary-group-finding-list` dari `dist/configs/TAB-config-snippet.yml` dan ganti `groups.yml` dengan `dist/configs/TAB-groups.yml`.
   - Jalankan `/tab reload`.

5. **(Opsional) Welcome logo di chat saat join — tampil di Java & HP**
   - Backup `plugins/Essentials/motd.txt` lama, lalu salin 11 baris tanpa `#` dari `Essentials/motd-cipi-logo.txt` ke dalamnya (pertahankan 5 baris `&r` sebagai ruang kosong logo voxel 52px).
   - Jalankan `/ess reload`. Jangan taruh logo di `custom-join-message` karena akan di-broadcast ke semua pemain.

6. **Restart server**
   - **Wajib restart penuh** (bukan `/reload`) supaya Geyser memuat `.mcpack` baru dan semua pemain mengunduh ulang resource pack Java.

### Jalur B — Tanpa ItemsAdder (Vanilla Java Pack)

1. Upload `dist/CipiSMP-Ranks-Java-Vanilla.zip` ke direct-link hosting, lalu isi `resource-pack=<url>` dan `resource-pack-sha1=<sha1>` di `server.properties`.
2. Salin `dist/CipiSMP-Ranks-Bedrock.mcpack` ke `plugins/Geyser-Spigot/packs/`.
3. Lanjut langkah 3–5 di atas.
4. **Penting:** jangan memaksa dua server resource pack Java sekaligus. Pack vanilla ini sudah mempertahankan font bawaan Minecraft (`minecraft:include/default` & `unifont`), tetapi pack lain yang menimpa `assets/minecraft/font/default.json` tanpa penggabungan tetap bisa saling menimpa.

---

## Kustomisasi (Ganti Nama / Warna / Ikon)

Semua definisi rank ada di **`ranks.json`**:

```json
{
  "id": "member",
  "group": "default",
  "label": "MEMBER CIPI",
  "color": "#7E22CE",
  "color_to": "#DB2777",
  "rim": "#C084FC",
  "rim_to": "#F472B6",
  "icon_left": "star",
  "icon_theme": "gold",
  "weight": 10,
  "category": "member",
  "tab_sort": true
}
```

- **Warna gradasi:**
  - `color` → `color_to`: gradasi isi badge dari kiri ke kanan (pilih warna menengah agar teks putih tetap kontras).
  - `rim` → `rim_to`: gradasi border terang dari kiri ke kanan.
  - Jika `color_to`/`rim`/`rim_to` dikosongkan, renderer otomatis membuat gradasi dari `color`. Pastikan tiap rank tetap punya kombinasi unik.
- **Ikon (`icon_left` / `icon_right`):** `""` (kosong), `"star"`, `"crown"`, `"bolt"`, `"gem"`, `"heart"`, `"sparkle"`, `"shield"`, `"sword"`, `"play"`, `"chat"`, `"camera"`, `"hammer"`, `"code"`, `"cross"`, `"paw"`.
- **Tema warna ikon (`icon_theme`):** `"gold"` (emas ala referensi), `"cream"` (emas-putih untuk latar hangat), `"ice"` (putih-perak), `"rose"` (pink lembut), `"mint"` (hijau mint), `"lilac"` (ungu muda).
- **Style:**
  - `compact` (default, **9px**, `ascent: 8`) — pas 1 baris chat/TAB tanpa meniban baris lain.
  - `chunky` (**11px**, `ascent: 9`) — bingkai ganda + celah 1px persis proporsi referensi; gunakan untuk GUI/menu/scoreboard/hologram dengan jarak baris ≥ 12px.
- **Batas lebar:** maksimal **124px logis** agar muat di sel Bedrock 128×128 tanpa menyentuh tepi (terlebar saat ini: `MEMBER CIPI` = 73px).
- **Glyph tambahan (`extras`, 12 glyph `E715..E720`):** `cipi_logo` (`voxel_stacked`, `80×52` logis → `640×416` @8× NEAREST) & `cipi_wordmark` (`voxel_wordmark`, `118×9` logis → `944×72` @8×, simetris 35px kiri-kanan) dirender prosedural oleh `tools/voxel_logo.py`; `cipi_paw` + 9 ikon UI 7×7 (`ui_clock`, `ui_star`, `ui_coin`, `ui_shard`, `ui_players`, `ui_signal`, `ui_globe`, `ui_sword`, `ui_shield`) pada kanvas `9×9` (`36×36` @4×). Semuanya `ascent: 8`. Emblem 52px membutuhkan **5 baris** ruang tumpahan di header TAB & MOTD; wordmark `118×9` pas 1 baris scoreboard, mengunci lebar sidebar Java di `118px`, sementara varian Bedrock memakai 9 spasi simetris via `%bedrock%`.
- **Jangan ubah `unicode_page` (`E7`) atau UUID Bedrock** setelah dipasang kecuali kamu tahu konsekuensinya: urutan array `ranks` menentukan kode `U+E700`, `U+E701`, dst. Menyisipkan rank baru **paling aman di akhir array** agar kode rank lama tidak bergeser.

### Regenerate

```bash
python3 -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Build varian chunky dulu, lalu default (compact) terakhir agar dist/configs sesuai default
python generate.py --style chunky
python generate.py

# Build Nautical Animated GUI Kit v3.9 (CraftEngine + DeluxeMenus + EconomyShopGUI)
python generate_gui.py

# Patch config live (non-destruktif -> folder plugins-cipi-patched/)
python tools/apply_cipi_gui.py --plugins /path/to/plugins --out /path/to/plugins-cipi-patched

# Jalankan 25 pengujian otomatis (gunakan 'set -o pipefail' bila dipipe ke tail!)
python -m unittest discover -s tests -v
```

---

## Troubleshooting & Catatan Penting

- **Badge terlihat kotak `□` / karakter aneh di Discord atau panel konsol:** normal. Font Discord/terminal tidak punya tekstur Minecraft. Yang penting tampilannya di dalam game.
- **Pemain Bedrock melihat kotak kosong:** pastikan `CipiSMP-Ranks-Bedrock.mcpack` ada di `plugins/Geyser-Spigot/packs/`, server sudah di-restart, dan klien Bedrock mengizinkan unduhan resource pack dari server. Jika kamu sebelumnya memasang pack Nautical Ranks bawaan secara manual di HP, nonaktifkan pack lama itu agar tidak terjadi konflik cache UUID/font.
- **Header TAB / logo tidak muncul di player list HP (Bedrock Ore UI):** itu batasan protokol & klien Bedrock — `PlayerListPacket` Bedrock hanya membawa gamertag Xbox (tanpa prefix/header/footer), dan Ore UI tidak merender `glyph_E7.png`. Di Bedrock, badge & logo tetap tampil di **chat (termasuk welcome `motd.txt`), scoreboard kanan, dan nametag atas kepala**.
- **Badge berwarna aneh (ketint merah/abu):** prefix di generator sudah dibungkus `&r<glyph> &r`. Pastikan tidak ada kode warna MiniMessage/legacy lain yang menimpa prefix setelahnya.
- **Posisi badge terlalu naik/turun 1px di chat:** ubah `y_position` (ItemsAdder) atau `ascent` (vanilla) sebesar `+1`/`-1`, dengan syarat `y_position <= scale_ratio`.
- **Kompatibilitas Minecraft 26.3 dengan ItemsAdder:** rilis stabil **ItemsAdder 4.0.18 resmi hanya mendukung s/d MC 26.2** (di 26.3 plugin bisa *disabled* / `NoSuchMethodError`). Untuk MC **26.3**, gunakan rilis resmi ItemsAdder terbaru yang menyatakan dukungan 26.3 (seri `4.1.0`/`5.0.0` + **NativePackets** & **LoneLibs** terbaru dari halaman resmi LoneDev) — atau, jika ItemsAdder di servermu sekarang sudah aktif normal di `/plugins`, kamu tidak perlu mengganti JAR sama sekali karena paket ini hanya menambah `contents/cipi_ranks/`. Jika tidak ingin memakai ItemsAdder, gunakan **Jalur B (`CipiSMP-Ranks-Java-Vanilla.zip`)**; semua badge/logo di chat, TAB, nametag, scoreboard, welcome MOTD, dan Bedrock tetap berfungsi.
- **Warning soal `shadow` di ItemsAdder lama:** opsi `shadow.enabled: false` membutuhkan ItemsAdder 4.0.12+ & MC 1.21.4+. Jika build ItemsAdder kamu memprotes kunci `shadow` di log, hapus 2 baris `shadow:` di `cipi_ranks.yml`; badge tetap jalan, hanya bayangan chat bawaan yang ikut tergambar.
- **Nametag di atas kepala di HP hilang saat jongkok / dari jauh:** itu perilaku bawaan Minecraft Bedrock untuk semua nametag (bukan bug pack). Jika ingin menambahkan `20 ❤` di bawah nama, gunakan `TAB/config-with-health.yml`. Jika kamu lebih suka teks berwarna ramping di atas kepala tanpa gambar badge, di `TAB-groups.yml` sudah disediakan baris komentar `tagprefix: "<gradient:#HEX1:#HEX2><b>NAMA</b></gradient> <r>"` untuk tiap grup.

## Status Verifikasi

- ✅ **Sudah diverifikasi otomatis (25 unit test + CI — 13 rank/TAB v3.8 + 12 GUI v3.9):** untuk GUI v3.9 diverifikasi dimensi kanvas `182×(32+18R)` untuk seluruh 13 layout, **interior 16×16 semua slot opaque `alpha=255`** (nol rembesan `generic_54` abu-abu) & margin bawah/atas transparan (inventory pemain tak tertutup), codepoint `U+F000..U+F01E` bebas tabrakan, strip animasi `.mcmeta` `64×512` 8 frame valid & benar-benar berubah antar-frame, YAML CraftEngine valid (31 images + 23 items), demo DeluxeMenus memakai prefix `craftengine-` tanpa MiniMessage & semua command ASCII murni dengan cakupan slot `0..53` tanpa tumpang tindih, patcher menjaga 100% command/requirement/harga + mendeteksi overflow `Test.yml`, serta rebuild 2× menghasilkan ZIP/PNG/GIF bit-identik. Untuk v3.8: validitas JSON/YAML, kecocokan 33 kode Unicode (21 rank + 12 glyph logo/UI) di ItemsAdder ↔ Vanilla Java ↔ CraftEngine ↔ Bedrock `.mcpack`, **kesamaan piksel 1:1 antara glyph logis Java dan sel Bedrock `glyph_E7.png`**, **logo voxel `640×416` tidak terpotong di keempat sisi + wordmark simetris piksel kiri=kanan + urutan chain scoreboard Bedrock→Java + alpha murni 0/255 (NEAREST 8×) + PNG 4K `3840×1920`**, **nol elemen bergaris (`─`, `┃`, `▰`, dsb.) di scoreboard/header/footer/animasi UI & semua slash command ASCII murni**, **sprite ping Nautical di ketiga pack Java (`ping_1` transparan penuh, `ping_5` tanpa hijau neon)**, pelestarian font vanilla (`include/default` & `unifont`), **21 gradasi isi & border unik**, bobot prefix LuckPerms, pelestarian 100% setting live di luar field yang di-patch, invariant layout 60 slot (fixed-slot tak menimpa `3-20`, skin hanya dari cache live), semua `%animation:...%` terdaftar & bossbar live identik, scoreboard 8 baris unik tanpa baris kosong, serta pelestarian 100% user, track, dan node non-prefix LuckPerms.
- ✅ **Sudah berjalan di live Paper 26.3 (CraftEngine 26.11 v148 + TAB 6.2.1 + Geyser):** badge rank, bossbar, & format font `reference` terkonfirmasi tampil di game; v3.8 mengganti scoreboard 14 baris berlogo besar menjadi clean scoreboard 8 baris berikon + logo voxel 3D sesuai referensi. Setelah update v3.8, jalankan `tab reload` + `ce reload all`, lalu rejoin & accept pack (disarankan GUI Scale 2–3).
