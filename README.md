# CipiSMP Nautical Ranks (Java + Geyser/Bedrock)

Badge rank tekstur bergaya **Nautical Ranks** yang dibuat khusus untuk **CipiSMP** (`cipismp.my.id`) — lengkap dengan konfigurasi **ItemsAdder**, **resource pack Java murni**, **pack Geyser/Bedrock (`.mcpack`)**, **LuckPerms**, dan **TAB**.

![Preview Chat & TAB](dist/preview-ingame.png)

## Daftar 20 Badge

Sesuai grup LuckPerms di toko CipiSMP (`vip`, `mvp`, `elite`, `legend`) dan daftar staff (`owner` s/d `trainee`), ditambah rank kreator/tambahan.

![Galeri Badge](dist/preview-badges.png)

Tabel lengkap karakter Unicode & placeholder: **[`dist/glyph-map.md`](dist/glyph-map.md)**.

---

## Desain v3 — Full Gradasi (Sesuai Referensi)

- **Tanpa latar hitam & tanpa cap samping:** seluruh isi badge adalah **gradasi warna kiri → kanan** yang cerah, dengan **border 1px terang sewarna gradasi** di keempat sisinya + *inner bevel* halus.
- **20 rank = 20 gradasi unik:** setiap rank punya pasangan warna isi (`color` → `color_to`) dan border (`rim` → `rim_to`) yang berbeda satu sama lain — diuji otomatis agar tidak ada yang kembar.
- **Ikon 7×7 per rank:** mahkota, petir, berlian, pedang, perisai, bintang emas (dengan kilau putih seperti referensi `MEMBER CIPI`), hati, tombol play YouTube, bubble chat Twitch, kamera, palu, dan kode `<>`.
- **Font piksel 5×5 gaya Nautical:** huruf putih bersih dengan bayangan 1px sewarna gelap (bukan blok hitam).

---

## Cara Kerja (Kenapa Bisa Sama di Java & HP/Bedrock)

Semua badge memakai **karakter Unicode PUA yang dikunci** di halaman **`U+E700`–`U+E713`**:
- **Java** membaca karakter tersebut lewat `font_images` ItemsAdder (atau `assets/minecraft/font/default.json` pada pack vanilla).
- **Bedrock/HP (via Geyser)** membaca **karakter yang sama** lewat `font/glyph_E7.png` di dalam `.mcpack` yang dikirim Geyser.
- Karena LuckPerms & TAB menyimpan **karakter Unicode aslinya** (`&r &r`), badge otomatis tampil di chat, TAB list, hologram, dan plugin lain **tanpa perlu menerjemahkan `:placeholder:` untuk Bedrock**.
- Semua PNG diskalakan dengan **kelipatan bulat (integer)** sehingga tidak ada piksel yang hilang/blur saat diperkecil Minecraft.

---

## File Siap Pakai (`dist/`)

> 📁 **Google Drive:** paket siap pasang juga sudah di-upload ke folder **[CipiSMP-Nautical-Ranks](https://drive.google.com/drive/folders/1pQKiAdI7eS1CUog2Yc0QvPXbGH3Hmya6)** (berisi zip ItemsAdder, `.mcpack` Geyser, zip Configs, `CARA-PAKAI.txt`, dan preview).

| File | Fungsi |
|---|---|
| `CipiSMP-Ranks-ItemsAdder.zip` | **Direkomendasikan.** Berisi `contents/cipi_ranks/...` untuk diekstrak ke `plugins/ItemsAdder/`. Style default `compact` (9px, tidak menumpuk antar-baris chat/TAB). |
| `CipiSMP-Ranks-Bedrock.mcpack` | Taruh di `plugins/Geyser-Spigot/packs/` agar pemain HP/Bedrock melihat badge yang sama (1× piksel logis di tengah sel 128×128, sama seperti pack Nautical asli). |
| `CipiSMP-Ranks-Java-Vanilla.zip` | Alternatif **tanpa ItemsAdder** (resource pack Java mandiri). Jangan dipakai bersamaan dengan pack ItemsAdder. |
| `CipiSMP-Ranks-*-chunky.*` | Varian `chunky` (**11px**, bingkai ganda + celah 1px persis proporsi gambar referensi). Cocok untuk **GUI/scoreboard/menu/hologram** — jangan dipakai untuk chat/TAB 9px karena barisnya akan saling meniban 2px. |
| `CipiSMP-Ranks-Configs.zip` | Semua file di `configs/` + `glyph-map.md` dalam satu unduhan. |
| `CARA-PAKAI.txt` | Panduan singkat 5 langkah (juga tersedia di folder Google Drive). |
| `configs/luckperms-commands.txt` | Perintah `lp group ... meta setprefix` siap tempel di konsol. |
| `configs/TAB-groups.yml` | Drop-in `plugins/TAB/groups.yml` (prefix semua grup + fallback `_DEFAULT_`). |
| `configs/TAB-config-ready.yml` | `plugins/TAB/config.yml` versi CipiSMP (17 Nov) yang **hanya** diperbarui `sorting-types` & `primary-group-finding-list`-nya. |
| `configs/TAB-config-snippet.yml` | Cuplikan 2 bagian saja kalau `config.yml` di servermu lebih baru dari 17 Nov. |
| `configs/EssentialsX-chat-snippet.yml` | Contoh format chat EssentialsX. |

---

## Panduan Pasang di Server CipiSMP

> **Backup dulu** `plugins/LuckPerms/`, `plugins/TAB/`, dan `plugins/ItemsAdder/` sebelum mengubah apa pun.

### Jalur A — Pakai ItemsAdder (Sesuai Setup CipiSMP Sekarang)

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
   - **Cara 1 (konsol):** jalankan baris-baris di `dist/configs/luckperms-commands.txt` satu per satu **tanpa tanda `/`** dari konsol Pterodactyl. Hapus tanda `#` pada `lp creategroup ...` hanya untuk grup yang memang belum ada.
   - **Cara 2 (web editor `/lp editor` — paling aman dari masalah paste konsol):** buka grup terkait, salin karakter dari kolom **Karakter** di [`dist/glyph-map.md`](dist/glyph-map.md), lalu tambahkan permission:
     ```text
     prefix.<berat>.&r<karakter> &r
     ```
     Contoh untuk grup `owner`: `prefix.1000.&r &r` → klik **+ Add** → **Save** → jalankan perintah apply yang diberikan web editor.
   - Bobot sudah diatur agar **staff selalu menang di atas rank donasi** (misal `admin` = 600 > `legend` = 140 > `default` = 10).

4. **Sinkronkan TAB**
   - Buka `plugins/TAB/config.yml`:
     - Jika config live-mu masih sama dengan versi 17 Nov di Drive, kamu bisa memakai `dist/configs/TAB-config-ready.yml` (cek dulu komentar di atas file).
     - Jika sudah banyak berubah sejak 17 Nov, cukup salin 2 blok dari `dist/configs/TAB-config-snippet.yml` (`sorting-types` dan `primary-group-finding-list`).
   - Backup `plugins/TAB/groups.yml` lama, lalu ganti dengan `dist/configs/TAB-groups.yml`.
   - Jalankan `/tab reload`.

5. **Restart server**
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
- **Ikon (`icon_left` / `icon_right`):** `""` (kosong), `"star"`, `"crown"`, `"bolt"`, `"gem"`, `"heart"`, `"sparkle"`, `"shield"`, `"sword"`, `"play"`, `"chat"`, `"camera"`, `"hammer"`, `"code"`, `"cross"`.
- **Tema warna ikon (`icon_theme`):** `"gold"` (emas ala referensi), `"cream"` (emas-putih untuk latar hangat), `"ice"` (putih-perak), `"rose"` (pink lembut), `"mint"` (hijau mint), `"lilac"` (ungu muda).
- **Style:**
  - `compact` (default, **9px**, `ascent: 8`) — pas 1 baris chat/TAB tanpa meniban baris lain.
  - `chunky` (**11px**, `ascent: 9`) — bingkai ganda + celah 1px persis proporsi referensi; gunakan untuk GUI/menu/scoreboard/hologram dengan jarak baris ≥ 12px.
- **Batas lebar:** maksimal **124px logis** agar muat di sel Bedrock 128×128 tanpa menyentuh tepi (terlebar saat ini: `MEMBER CIPI` = 75px).
- **Jangan ubah `unicode_page` (`E7`) atau UUID Bedrock** setelah dipasang kecuali kamu tahu konsekuensinya: urutan array `ranks` menentukan kode `U+E700`, `U+E701`, dst. Menyisipkan rank baru **paling aman di akhir array** agar kode rank lama tidak bergeser.

### Regenerate

```bash
python3 -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Build varian chunky dulu, lalu default (compact) terakhir agar dist/configs sesuai default
python generate.py --style chunky
python generate.py

# Jalankan 9 pengujian otomatis
python -m unittest discover -s tests -v
```

---

## Troubleshooting & Catatan Penting

- **Badge terlihat kotak `□` / karakter aneh di Discord atau panel konsol:** normal. Font Discord/terminal tidak punya tekstur Minecraft. Yang penting tampilannya di dalam game.
- **Pemain Bedrock melihat kotak kosong:** pastikan `CipiSMP-Ranks-Bedrock.mcpack` ada di `plugins/Geyser-Spigot/packs/`, server sudah di-restart, dan klien Bedrock mengizinkan unduhan resource pack dari server. Jika kamu sebelumnya memasang pack Nautical Ranks bawaan secara manual di HP, nonaktifkan pack lama itu agar tidak terjadi konflik cache UUID/font.
- **Badge berwarna aneh (ketint merah/abu):** prefix di generator sudah dibungkus `&r<glyph> &r`. Pastikan tidak ada kode warna MiniMessage/legacy lain yang menimpa prefix setelahnya.
- **Posisi badge terlalu naik/turun 1px di chat:** ubah `y_position` (ItemsAdder) atau `ascent` (vanilla) sebesar `+1`/`-1`, dengan syarat `y_position <= scale_ratio`.
- **Warning soal `shadow` di ItemsAdder lama:** opsi `shadow.enabled: false` membutuhkan ItemsAdder 4.0.12+ & MC 1.21.4+ (server CipiSMP 26.3 sudah memenuhi syarat MC). Jika versi ItemsAdder kamu lebih lama dan memprotes kunci `shadow`, hapus 2 baris `shadow:` di `cipi_ranks.yml`; badge tetap jalan, hanya bayangan chat bawaan yang ikut tergambar.
- **Nametag di atas kepala:** secara default `tagprefix` juga memakai badge. Jika kamu lebih suka teks berwarna di atas kepala, di `TAB-groups.yml` sudah disediakan baris komentar `tagprefix: "<gradient:#HEX1:#HEX2><b>NAMA</b></gradient> <r>"` untuk tiap grup.

## Status Verifikasi

- ✅ **Sudah diverifikasi otomatis (9 unit test + CI):** validitas JSON/YAML, kecocokan 20 kode Unicode di ItemsAdder ↔ Vanilla Java ↔ Bedrock `.mcpack`, **kesamaan piksel 1:1 antara badge logis Java dan sel Bedrock `glyph_E7.png`**, dimensi PNG kelipatan bulat, pelestarian font vanilla (`include/default` & `unifont`), **20 gradasi isi & border unik tanpa piksel hitam pekat / latar gelap**, bobot prefix LuckPerms, serta `TAB-config-ready.yml` yang terbukti hanya mengubah 2 daftar grup.
- ⏳ **Belum dites langsung di klien Minecraft 26.3 & HP Bedrock live:** setelah dipasang, cek dengan 1 akun Java dan 1 akun Bedrock/Geyser. Kalau ada pergeseran vertikal 1px di klien nyata, cukup sesuaikan `y_position`/`ascent`.
