# CipiSMP Nautical Ranks (Java + Geyser/Bedrock)

Badge rank tekstur bergaya **Nautical Ranks** yang dibuat khusus untuk **CipiSMP** (`cipismp.my.id`) — lengkap dengan konfigurasi **ItemsAdder**, **resource pack Java murni**, **pack Geyser/Bedrock (`.mcpack`)**, **LuckPerms**, dan **TAB**.

![Preview Chat & TAB](dist/preview-ingame.png)

## Penyelarasan Config Live CipiSMP (v3.6)

Seluruh file plugin di **`CipiSMP-Server-Pack.zip`** dibangun langsung di atas config asli dari arsip `main` (`templates/live/`):
- **TAB (`config-version: 7`):** logo **CIPI SMP** (`96×48` logis, transparan) di header TAB, ikon paw di judul scoreboard, jarak baris `ʀᴀɴᴋ` dirapikan, separator bawah scoreboard dibuat unik (`&1` tak terlihat), serta `sorting-types` & `primary-group-finding-list` diurutkan sesuai bobot LuckPerms live. `bossbar`, `layout` (80 slot), `footer`, dan `animations.yml` dipertahankan utuh. Tersedia juga `config-no-logo.yml` (header teks asli), `config-with-health.yml` (nametag 2 baris: badge + `20 ❤` di bawah nama, Java & Bedrock), dan `scoreboard-with-logo.yml` (varian logo besar ala MRJAY, pas 15 baris).
- **EssentialsX (`Essentials/motd-cipi-logo.txt`):** welcome message berlogo CIPI SMP + badge rank pemain (`{DISPLAYNAME}`) di chat saat join — tampil di **Java & Bedrock/HP**, hanya dikirim ke pemain yang baru masuk (tidak spam broadcast). Dinamai `motd-cipi-logo.txt` agar ekstraksi ZIP tidak pernah menimpa `Essentials/motd.txt` live.

![Preview Welcome Chat](dist/preview-welcome-chat.png)

### Nametag di Atas Kepala (Java & Bedrock)

`tagprefix` di `TAB/groups.yml` menampilkan `[BADGE] Nama` melayang di atas karakter saat bertemu di dunia. Di Bedrock/Geyser, awalan Floodgate (`.`/`_`) tetap tampil pada nama; nametag hilang saat pemain jongkok (sneak) dan hanya terlihat dari jarak dekat (aturan bawaan klien Bedrock). Menu Pause / player list Bedrock (Ore UI) tetap hanya menampilkan gamertag Xbox asli tanpa badge/header.

![Ilustrasi Nametag](docs/nametag-explained.png)
- **LuckPerms:** `LuckPerms/live-update-commands.txt` membersihkan semua node `prefix` lama (termasuk bobot `1`, `101`, `99`, `97`, `93`, `92`, `67`) lalu memasang prefix badge tanpa menyentuh permission, parent, weight, atau data 5 pemain. `LuckPerms/config.yml` tidak perlu diubah (`meta-formatting.prefix.format` sudah `["highest"]`).
- **`freerank` (GE CIPI):** bobot `100`, berada tepat di bawah `vip` (`110`) dan di atas `default` (`10`).

![Preview TAB & Scoreboard Live](dist/preview-live-tab-scoreboard.png)

## Daftar 21 Badge + 2 Glyph Tambahan

Sesuai grup LuckPerms live (`owner` s/d `trainee`, `legend`/`elite`/`mvp`/`vip`, `freerank`, `default`) ditambah 6 grup konten/tambahan (`youtube`, `twitch`, `creator`, `builder`, `developer`, `event`), plus **`cipi_logo`** (`U+E715`) dan **`cipi_paw`** (`U+E716`).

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

Semua badge memakai **karakter Unicode PUA yang dikunci** di halaman **`U+E700`–`U+E716`** (`U+E700`–`U+E714` untuk 21 rank, `U+E715` logo CIPI SMP, `U+E716` ikon paw):
- **Java** membaca karakter tersebut lewat `font_images` ItemsAdder (atau `assets/minecraft/font/default.json` pada pack vanilla).
- **Bedrock/HP (via Geyser)** membaca **karakter yang sama** lewat `font/glyph_E7.png` di dalam `.mcpack` yang dikirim Geyser.
- Karena LuckPerms & TAB menyimpan **karakter Unicode aslinya** (`&r &r`), badge otomatis tampil di chat, TAB list, hologram, dan plugin lain **tanpa perlu menerjemahkan `:placeholder:` untuk Bedrock**.
- Semua PNG diskalakan dengan **kelipatan bulat (integer)** sehingga tidak ada piksel yang hilang/blur saat diperkecil Minecraft.

---

## File Siap Pakai (`dist/`)

> 📁 **Google Drive:** paket siap pasang juga sudah di-upload ke folder **[CipiSMP-Nautical-Ranks](https://drive.google.com/drive/folders/1pQKiAdI7eS1CUog2Yc0QvPXbGH3Hmya6)** (berisi zip ItemsAdder, `.mcpack` Geyser, zip Configs, `CARA-PAKAI.txt`, dan preview).

| File | Fungsi |
|---|---|
| `CipiSMP-Vanilla-Server-Pack.zip` | **Rekomendasi utama untuk Paper 26.3 (100% gratis, TANPA ItemsAdder).** Relatif ke `plugins/` berisi `Geyser-Spigot/packs/`, `TAB/` (logo + `config-with-health.yml` + `config-no-logo.yml` + `playerlist-objective` off agar bebas warning TAB 6.2.1), `Essentials/motd-cipi-logo.txt`, `LuckPerms/live-update-commands.txt`, plus `_UPLOAD-KE-HOSTING/` (resource pack Java format `97.1` + `SHA1.txt` untuk `server.properties`). |
| `CipiSMP-CraftEngine-Server-Pack.zip` | Alternatif gratis untuk **CraftEngine Community Edition** (support MC 26.3). Berisi `CraftEngine/resources/cipi_ranks/` (`images.yml` dengan kode `U+E700..E716` tetap + `default.json` berisi referensi font vanilla agar CraftEngine *append* dan tidak menghapus teks vanilla), `CraftEngine/config-cipi-patch.yml` (referensi `mcpacks`, `min: 1.21.4`, `strict-player-uuid-validation: false` — `config.yml` asli tidak ditimpa), serta `TAB/`, `LuckPerms/`, `Essentials/`, dan `Geyser-Spigot/packs/`. |
| `CipiSMP-Server-Pack.zip` | Alternatif **hanya jika sudah memakai ItemsAdder versi baru yang support MC 26.3** (`4.0.18` hanya support ≤ `26.2`). Berisi tambahan `ItemsAdder/contents/cipi_ranks/`. Tidak menyertakan `.mv.db`, `users.yml`, `playerdata.yml`, `skincache.yml`, atau `Essentials/motd.txt`. |
| `CipiSMP-Ranks-ItemsAdder.zip` | Berisi `contents/cipi_ranks/...` untuk diekstrak ke `plugins/ItemsAdder/`. Style default `compact` (9px, tidak menumpuk antar-baris chat/TAB). |
| `CipiSMP-Ranks-Bedrock.mcpack` | Taruh di `plugins/Geyser-Spigot/packs/` agar pemain HP/Bedrock melihat badge yang sama (1× piksel logis di tengah sel 128×128, sama seperti pack Nautical asli). |
| `CipiSMP-Ranks-Java-Vanilla.zip` | Alternatif **tanpa ItemsAdder** (resource pack Java mandiri). Jangan dipakai bersamaan dengan pack ItemsAdder. |
| `CipiSMP-Ranks-*-chunky.*` | Varian `chunky` (**11px**, bingkai ganda + celah 1px persis proporsi gambar referensi). Cocok untuk **GUI/scoreboard/menu/hologram** — jangan dipakai untuk chat/TAB 9px karena barisnya akan saling meniban 2px. |
| `CipiSMP-Ranks-Configs.zip` | Semua file di `configs/` + `glyph-map.md` dalam satu unduhan. |
| `CARA-PAKAI.txt` | Panduan singkat 5 langkah (juga tersedia di folder Google Drive). |
| `configs/luckperms-commands.txt` | Perintah `lp group ... meta setprefix` siap tempel di konsol. |
| `configs/TAB-groups.yml` | Drop-in `plugins/TAB/groups.yml` (prefix semua grup + fallback `_DEFAULT_`). |
| `configs/TAB-config-ready.yml` | `plugins/TAB/config.yml` dari arsip `main` (`config-version: 7`) dengan urutan grup, judul scoreboard, dan baris rank yang diperbarui (header teks asli dipertahankan). |
| `configs/TAB-config-snippet.yml` | Cuplikan 2 bagian saja kalau kamu ingin menyalin manual ke `config.yml`. |
| `configs/EssentialsX-chat-snippet.yml` | Contoh format chat EssentialsX. |

---

## Panduan Pasang di Server CipiSMP

> **Backup dulu** `plugins/LuckPerms/`, `plugins/TAB/`, dan `plugins/ItemsAdder/` sebelum mengubah apa pun.

### Jalur A — Pakai ItemsAdder (Sesuai Setup CipiSMP Sekarang)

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
   - Dari `CipiSMP-Server-Pack.zip`: `TAB/config.yml` memakai header logo CIPI SMP; jika ingin header teks asli, ganti dengan `TAB/config-no-logo.yml`; jika ingin **`20 ❤` di bawah nametag** (seperti contoh screenshot HP), rename `TAB/config-with-health.yml` menjadi `config.yml`. `TAB/groups.yml` sudah bersih dari grup palsu `Player`/`world1`. Jika ingin logo besar di scoreboard kanan ala MRJAY, ganti blok `scoreboard-1.20.3+:` dengan isi `TAB/scoreboard-with-logo.yml`.
   - Jika memasang manual ke config yang sudah kamu edit lagi setelah arsip `main`, cukup salin `sorting-types` dan `primary-group-finding-list` dari `dist/configs/TAB-config-snippet.yml` dan ganti `groups.yml` dengan `dist/configs/TAB-groups.yml`.
   - Jalankan `/tab reload`.

5. **(Opsional) Welcome logo di chat saat join — tampil di Java & HP**
   - Backup `plugins/Essentials/motd.txt` lama, lalu salin 11 baris tanpa `#` dari `Essentials/motd-cipi-logo.txt` ke dalamnya (pertahankan 5 baris `&r` sebagai ruang kosong logo 48px).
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
- **Glyph tambahan (`extras`):** `cipi_logo` diambil dari `assets/cipi-logo.png` (384×192, di-resize LANCZOS menjadi 96×48 logis dengan ambang alpha agar tajam) dan `cipi_paw` (9×9 logis). Keduanya memakai `ascent: 8`; karena logo setinggi 48px memakan ±6 baris teks di header TAB, generator otomatis menyisipkan 5 baris kosong setelahnya agar garis pemisah tidak menimpa logo.
- **Jangan ubah `unicode_page` (`E7`) atau UUID Bedrock** setelah dipasang kecuali kamu tahu konsekuensinya: urutan array `ranks` menentukan kode `U+E700`, `U+E701`, dst. Menyisipkan rank baru **paling aman di akhir array** agar kode rank lama tidak bergeser.

### Regenerate

```bash
python3 -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Build varian chunky dulu, lalu default (compact) terakhir agar dist/configs sesuai default
python generate.py --style chunky
python generate.py

# Jalankan 12 pengujian otomatis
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

- ✅ **Sudah diverifikasi otomatis (12 unit test + CI):** validitas JSON/YAML, kecocokan 23 kode Unicode (21 rank + logo + paw) di ItemsAdder ↔ Vanilla Java ↔ Bedrock `.mcpack`, **kesamaan piksel 1:1 antara glyph logis Java dan sel Bedrock `glyph_E7.png`**, dimensi PNG kelipatan bulat, pelestarian font vanilla (`include/default` & `unifont`), **21 gradasi isi & border unik tanpa piksel hitam pekat / latar gelap**, bobot prefix LuckPerms, bukti bahwa `config-no-logo.yml` identik 100% dengan `TAB/config.yml` live di luar 4 field yang di-patch, ruang header logo tanpa tumpang tindih, batas 15 baris scoreboard unik, serta bukti bahwa patch LuckPerms mempertahankan 100% user, track, dan seluruh node non-prefix.
- ⏳ **Belum dites langsung di klien Minecraft 26.3 & HP Bedrock live:** setelah dipasang, cek dengan 1 akun Java dan 1 akun Bedrock/Geyser. Kalau ada pergeseran vertikal 1px di klien nyata, cukup sesuaikan `y_position`/`ascent`.
