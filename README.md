# CipiSMP Nautical Ranks (Java + Geyser/Bedrock)

Badge rank tekstur bergaya **Nautical Ranks** yang dibuat khusus untuk **CipiSMP** (`cipismp.my.id`) — lengkap dengan konfigurasi **ItemsAdder**, **resource pack Java murni**, **pack Geyser/Bedrock (`.mcpack`)**, **LuckPerms**, dan **TAB**.

![Preview Chat & TAB](dist/preview-ingame.png)

## Nautical GUI + HUD Kit (v4.1 — Captain's Chart Table + v4.0 Merchant/AuraSkills/HUD)

Modul mandiri **`generate_gui.py` + `tools/nautical_gui.py` + `tools/gui_scenes.py` + `tools/gui_palette.py`** (tidak menimpa `cipi_ranks`, TAB, LuckPerms, atau Essentials) untuk mereskin **DeluxeMenus 1.14.1** & **EconomyShopGUI 7.3.4** mengikuti referensi **Jinno Studio / AquariaMC** dalam aksen Nautical CipiSMP. Seluruh elemen memakai **flat pixel-art 3–4 nada + outline 1px tegas + alpha murni 0/255** (nol gradasi per-piksel, nol glow buram, nol bracket neon acak):

![Preview Main Menu GUI](dist/preview-gui-main-menu.png)
![Preview Kraken Crate GUI](dist/preview-gui-crate.png)
![Preview EconomyShopGUI](dist/preview-gui-shop.png)
![Preview Store & Submenu 4 Baris](dist/preview-gui-store.png)
![Preview Animasi GUI](dist/preview-gui-animated.gif)

![Preview AuraSkills /skills](dist/preview-gui-auraskills.png)
![Preview Peta Pelabuhan /warps](dist/preview-gui-warps.png)
![Preview Survival HUD & BetterHud Captain Card](dist/preview-hud-captain.png)
![Showcase 39 Ikon Pixel-Grid](dist/preview-gui-icons.png)

> **Rilis GUI v4.1 (`gui_v39f`):** `/menu` mendapat redesign Meja Peta Nahkoda; 4 arsip `dist/*-v3.9.zip` tetap memakai **nama file lama** demi kompatibilitas tautan/CI, tetapi kontennya mengikuti commit terbaru. BetterHud tetap addon opsional terpisah **`dist/CipiSMP-BetterHud-Addon-v4.0.zip`**.
>
> - **Tema Merchant Harbor (`shop_sections`, `shop_sections_3`, `shop_category_3`, `shop_category_4`, `confirm`):** papan walnut hangat + trim kuningan berpaku + pilin tali + peta laut kartografis di latar (rose kompas, garis kontur & jaring jalur pelayaran), **2 bendera swallowtail merah/teal** yang berayun berlawanan fase (`(f+1)%4` di kanan → 4 frame benar-benar unik), serta **lambang jangkar kuningan** di header (pengganti mahkota). Dekor digambar di bawah lapisan konten lalu **semua well item terisi (`slot_accents` ∪ `bar_wells`) ditutup mask keras piksel-per-piksel** (`test_24` membuktikan isi well identik 100% dengan panel tanpa dekor).
> - **Dekor nautikal khusus Warps & RTP:** `/warps` menjadi peta pelabuhan dengan 4 kartu destinasi (dermaga `CRATES`, arena `PVP`, kabin lentera `AFK`, mercusuar `TOP`) + plaque dermaga berjarak presisi; `/rtp` mendapat 3 kartu dimensi nautikal (`NETHER`, `OVERWORLD`, `THE END`) + kompas penunjuk pusat.
> - **6 ikon baru (total 39; 36 animasi 8-frame + 3 statis):** `anchor` (lodestone), `skill` (experience bottle), `mana` (light blue dye), `food` (cooked cod), `map` (filled map), `sort` (hopper) — semuanya pixel-grid 16×16 eksplisit dengan outline tinta 1px tanpa bocor diagonal (`test_17`).
> - **Redesain `/menu` — Meja Peta Nahkoda:** lebar native `182px`, latar peta laut pudar dengan kontur pantai tangan, kompas tinta & medali jangkar; 16 tombol vanilla sungguhan pada slot tunggal, dengan nama dan fungsi terlihat saat hover. Susunan 4-3-4-3 yang lapang; tak ada kartu kolase, item melayang, tooltip tersembunyi, atau area klik yang saling silang. Baris 1: WARPS/RTP/SKILLS/CRATES; baris 2: PASAR/CIPI STORE/SPAWNER; baris 3: VOTE/PANDUAN/ATURAN/DISCORD; baris 4: PROFIL/PENGATURAN/SHARDS; rel bawah: DOMPET — jangkar — TUTUP.
> - **`/cipicrate`:** tombol tengah & `open_button` (slot 18–19) menjalankan **`[close]` → `[player] warp crates` → `[sound] ENTITY_ENDERMAN_TELEPORT`** (bukan selector `/crates`); saldo lima key ExcellentCrates tetap ditampilkan di lore kartu keyshop (`%excellentcrates_key_balance_<common|crimson|gold|prime|amethyst>%`).
> - **Integrasi penuh AuraSkills (Slate) — 6 menu + Action Bar:** `skills`, `stats`, `level_progression`, `abilities`, `sources`, `stat_info` memakai judul CE `aura_*` (`options.format_title: false` + `%shift_raw_-11%%image_raw_cipi_gui:aura_*%`), `fill.enabled: false`, `item_model: cipi_gui:<ikon>` pada item nav non-head dengan **material vanilla asli non-AIR dipertahankan**, serta tombol `KEMBALI KE MENU` opsional di slot kosong `4,0` (`skills.yml` → `cipimenu`). `/skills` menampilkan 3 jalur keluarga skill (`TEMPUR`, `PANEN`, `MISTIK`) + rel `POWER`/`NAIK LEVEL`; `level_progression` mengikuti S-track 24 node asli; semua `{internal}`, `{{menus.*}}`, `contexts`, `templates`, `components`, `formats`, `skull_meta`, lore & trigger click asli dipertahankan utuh (`test_21`, idempoten & bisa dilewati via `--no-auraskills`). `commands.stats.enabled: false` agar `/stats` tetap milik DeluxeMenus. Action bar idle (PAPI aktif, `update_period: 4`) membingkai `HP {hp}/{max_hp} | MP {mana}/{max_mana} | PWR %auraskills_power% | $%vault_eco_balance_formatted%` tanpa mengubah pesan XP/maxed/ability/boss bar.
> - **Survival HUD 2 tingkat + container tambahan:**
>   - **Tier A (langsung di pack CE):** **43 sprite vanilla `textures/gui/sprites/hud/` berukuran persis vanilla** (hotbar `182×22`, selection `24×23`, offhand `29×24`, XP `182×5`, hati/armor/lapar/gelembung `9×9` penuh/setengah/kontainer) — alpha `{0,255}`, **tanpa `.mcmeta` nine-slice** (`test_22`). Ditambah reskin `crafting_table.png` & `furnace` / `blast_furnace` / `smoker` ber-UV slot presisi.
>   - **Tier B (opsional, ZIP terpisah `CipiSMP-BetterHud-Addon-v4.0.zip`, tidak pernah dibundel di Full-Plugins/Nautical ZIP):** `BetterHud/{huds,layouts,images,placeholders}/cipi_hud.yml` + 8 aset `assets/cipi/*.png` + `config-cipi-snippet.yml` + `CARA-PAKAI-BETTERHUD.txt`. **Captain Card** (head pemain `standard` 8×8 ×2 + Power `%auraskills_power%` + balance Vault) & **Harbor Watch** (bar segmented HP / Food / Armor / Air / XP / MP AuraSkills) dibangun di atas jembatan `placeholders/*.yml` PAPI (`[number:var]`/`[string:var]`). `enable-self-host: false` + `merge-with-external-resources: true` memanfaatkan hook `CraftEngineCompatibility` BetterHud agar pack tetap di-host CraftEngine; `remove-default-hotbar: false`. **`BetterHud/` di Full-Plugins ZIP tidak pernah ditimpa** kecuali admin memasang addon ini secara sadar (`test_23`).

- **Full Small Font 5×5 di seluruh teks PNG + Full Unicode Small-Caps di seluruh YAML:** plaque judul kayu/metal, label kartu, tombol `OPEN`, angka stack, dan header preview semuanya memakai **`FONT_5X5`** (font besar `5×7` dihapus total dari pipeline GUI). Seluruh `display_name` & `lore` di `items.yml`, demo `/cipimenu` & `/cipicrate`, serta output `apply_cipi_gui.py` dikonversi otomatis oleh `tools/small_text.py` ke **small-caps penuh** (`ᴄɪᴘɪ ꜱᴛᴏʀᴇ`, `ᴋʟɪᴋ ᴜɴᴛᴜᴋ ᴍᴇᴍʙᴜᴋᴀ!`) sambil melindungi 100% kode warna `&#RRGGBB`/`&l` & placeholder `%vault_...%` (patcher punya opsi `--keep-case`).
- **Panel Scroll Kayu + Parchment (gaya Server Selector & Island Missions):** papan nama kayu cokelat dengan teks putih pixel + drop-shadow 1px, rol parchment krem dengan **bola finial emas** (glint berpindah tiap fase), tiang kayu hangat yang sejajar presisi ke tiang inventory bawah, dan grid slot **parchment krem berlapis** agar item vanilla maupun custom sangat kontras.
- **Meja Peta Nahkoda (`/menu` / `/cipimenu` / `/menum`, 6 baris):** satu permukaan peta berwarna parchment yang tenang, garis pantai digambar tangan dan dicerminkan, kompas sebagai pusat judul, serta jangkar kuningan di rel dermaga. Enam belas item berada tepat pada satu slot masing-masing—bukan gambar kartu dekoratif atau lapisan klik tak terlihat—dengan pola 4-3-4-3 yang berimbang dan dua tombol di rel. Semua tombol menampilkan nama, keterangan singkat dan tujuan saat di-hover; lebar panel `182px` sejajar dengan inventory vanilla.
- **Wiring navigasi 2 arah (hub ↔ submenu live):** `/menu` terdaftar sebagai alias hub (memenuhi MOTD *"Ketik /menu untuk mulai!"*; otomatis dilewati DeluxeMenus bila sudah dipakai plugin lain, atau matikan via `--no-menu-alias`). Tombol `back` di 8 submenu (`guide`, `warps`, `rtp`, `rules`, `settings`, `stats`, `vote`, `socials`) berubah dari `✖ [close]` menjadi **panah `← KEMBALI KE MENU` → `[openmenu] cipimenu`**; 3 toko berbayar (`shopkey`, `shopneth`, `shopspawner`) tetap `✖ TUTUP`. Di `/guide`, tombol `warps`/`rtp`/`discord` memakai `[openmenu]` langsung tanpa spam chat. Semua target `[openmenu]` diverifikasi terdaftar di `DeluxeMenus/config.yml`.
- **Panel Kraken Crate (`/cipicrate`, 3 baris / size 27):** interior plum gelap dibingkai **4 lengan tentakel lilac meruncing dengan sucker pink** + **tentakel lantai di bibir bawah**, rumput laut hijau, karang tabung biru, tombol ungu **`OPEN` di kiri-bawah** yang aktif diklik (slot **18–19**), dan **gelembung yang naik 2px tiap fase** (`_f0.._f3`).
- **Karang & rumput laut keluar bingkai kanan (`menu_store`, `missions_6`):** dibakar langsung pada kanvas `214px` mulai container `x≥173` (di luar semua interior slot) → nol piksel menutupi item, tetap `1 glyph` sehingga aman untuk `bedrock.ui_image` CraftEngine. Hub `/menu` sengaja memakai lebar vanilla `182px` tanpa overhang.
- **Island Missions scroll vertikal (`missions` 4 baris & `missions_6` 6 baris):** rol parchment berdiri di kiri & kanan, **finial emas terlihat penuh di puncak kedua tiang**, dan plaque kayu kecil tergantung tepat di bawah finial kanan (sesuai referensi Jinno).
- **Reskin inventory pemain & hotbar ASLI (Java + Bedrock):** `assets/minecraft/textures/gui/container/generic_54.png` & `inventory.png` (tombol `E`) + single-key lang merge `en_us.json` / `id_id.json` (`"container.inventory": ""`). Rak kayu pemisah + grid inventory 9×3 **kaca air cyan** dengan caustic bervariasi + **tray hotbar cyan menyala**. `BedrockGuiGenerator` CraftEngine otomatis membaca `generic_54.png` ini menjadi `container_1..6.png` untuk HP/Bedrock. (Hapus folder `resourcepack/assets/minecraft/` bila tidak ingin chest vanilla ikut berubah.)
- **36 layout / 102 glyph dipatenkan di `U+F000..U+F065`** (`minecraft:default`, `ascent: 18`, `height: 32 + 18*rows`, offset `<shift:-11>` = raw **`\uf80a`** — **fix bug 1px** dari `\uf808\uf802` yang ternyata `-9 + -3 = -12`; tekstur `cipi_gui:font/gui_v39f/`): **22 layout animasi 4 fase** (`menu_main` tetap `U+F000`, `menu_crate` tetap `U+F004`, `menu_sub`, `menu_store`, `shop_sections`, `shop_sections_3`, `shop_section`, `shop_category_3`, `shop_category_4`, `confirm`, `sellgui`, `menu_warps`, `menu_rtp`, `menu_shopkey`, `menu_shopneth`, `menu_shopspawner`, `aura_skills`, `aura_stats`, `aura_progression`, `aura_abilities`, `aura_sources`, `aura_stat_info`) + **14 layout statis** (`missions`, `missions_6`, `generic_1..6`, `menu_guide`, `menu_rules`, `menu_settings`, `menu_socials`, `menu_stats`, `menu_vote`).
- **EconomyShopGUI v7 presisi ukuran & indeks slot live:**
  - Aturan resmi ESGUI: **`gui-rows: N` = N baris konten + 1 baris nav-bar** (maks 54 slot); `menu-size` di layar beli/jual = total baris.
  - `/shop` utama (`main-menu.gui-rows: 3` = 27 konten + 9 nav = **36 slot / 4 baris**) → `shop_sections`: 7 kategori di baris 1 kolom 1..7 (`slot` 11–17, 1-indexed) + 5 nav di baris 3 kolom 0,2,4,6,8 (`gui-rows: 2` / 27 total → `shop_sections_3`).
  - Semua 7 kategori live (`Farming`, `Food`, `Miscellaneous`, `MobsDrop`, `Ores`, `Tools`, `Test` — `pages.*.gui-rows: 3` = 27 konten + 9 nav = **36 slot / 4 baris**) → `shop_category_4` (`gui-rows: 2` / 27 total → `shop_category_3`). **Fix ESGUI `7.3.4`:** `Test.yml` yang awalnya tanpa `gui-rows` dihitung 18 slot sehingga 152 item `deco-*` di slot 20–27 ditolak → patcher menambahkan `gui-rows: 3` di 19 halaman tanpa mengubah harga/slot/material. **Fix NPE `TransactionItem`:** 51 filler kaca polos di `buy-screen`/`sell-screen`/`buy-stacks-screen` dihapus dari `items` (bukan diubah ke `material: AIR` yang menghasilkan `item == null`); `SELECTED_ITEM`, `CONFIRM` & semua tombol action utuh. `shops/*.yml` tidak disuntikkan `title` palsu; 6 shop yang tidak berubah tidak ditulis ulang.
  - Layar beli/jual/beli-per-stack (3 baris, **0-indexed**) → `confirm`: `4` stacks/jual-semua, `9–11` `-32/-16/-1` (stack-size lilin dipertahankan), `13` item terpilih, `15–17` `+1/+8/+16`, rel bawah `21` Kembali, `22` Ganti Beli/Jual, `23` Konfirmasi.
  - `/sellgui` (6 baris) → `sellgui`: baris 0–4 polos untuk barang pemain + rel bawah dengan bingkai tengah. Ikon nav memakai `item-model: cipi_gui:<ikon>` (ID item CE → `assets/cipi_gui/items/<ikon>.json`).
- **39 ikon GUI CraftEngine — digambar penuh sebagai pixel-grid 16×16 buatan tangan (`tools/gui_icons.py`, HD `64×64`, upscale 4× NEAREST):** seluruh ikon prosedural lama dihapus total. Kini tiap ikon dibangun dari grid karakter 16×16 eksplisit dengan **outline tinta 1px tertanam di grid**, **siluet & outline simetris matematis** (mirror 2-arah / kuadran 4-arah untuk gear `settings` 8 gigi, kompas, jam saku, bintang `vote`, hati, piala, permata, shard, tengkorak, jangkar `anchor`, botol `skill`, tetes `mana` & corong `sort`), **0 piksel terlepas / 0 outline bocor / margin 1px aman di keempat sisi pada semua 8 frame** (dikunci `test_17`), dan ramp datar 3–4 nada (alpha murni `0`/`255`). **36 animasi `.png.mcmeta` 8 frame** (`frametime: 2`, `interpolate: false` → loop 0,8 detik; 3 statis: `next_off`, `prev_off`, `filler`) hanya menggerakkan kilau interior/jarum/putaran yang tajam tanpa melubangi siluet. Lihat perbandingan frame 0 vs frame 2 semua ikon di **`dist/preview-gui-icons.png`**.
- **Sintaks terverifikasi dari source (`HelpChat/DeluxeMenus` & `Xiao-MoMi/craft-engine`):** DeluxeMenus 1.14.1 memakai legacy `&` + PAPI (**bukan MiniMessage**) → `menu_title: '&f%shift_raw_-11%%image_raw_cipi_gui:menu_main%'`. Item ikon memakai **`material: <VANILLA_NON_AIR>` + `item_model: cipi_gui:<id>`** (tabel pasangan di `dist/gui-codepoints.md`), **bukan** `material: craftengine-cipi_gui:<id>`: di `1.14.1-Release` hook `craftengine-` tidak aktif (hook baru hadir di `1.14.2-DEV+` dan DM juga load sebelum item CE siap → `Material ... is not valid!` & menu diskip sehingga hanya 3/13 termuat). `MenuItem` memanggil `ItemMeta#setItemModel(NamespacedKey)` & `setHideTooltip` murni via API Bukkit/Paper (**tanpa NMS**, jadi warning `Could not setup a NMS hook` hanya mematikan `nbt_*`), dan me-return `Material.AIR` lebih awal sebelum `setItemModel`. CraftEngine menjadikan `item_model = id` item secara default → `assets/cipi_gui/items/<id>.json`. Bedrock memerlukan `pocket-layout: classic` + CraftEngine Geyser Extension di `plugins/Geyser-Spigot/extensions/`.
- **🚀 Tes cepat di server testing — `dist/CipiSMP-Full-Plugins-Unarchive-v3.9.zip` (isi v4.0; 1-klik langsung ekstrak ke `plugins/`):** berisi gabungan `CraftEngine/resources/cipi_gui` (termasuk 43 sprite HUD Tier-A + 6 container) + `cipi_ranks`, `DeluxeMenus/` (13 menu, semuanya otomatis **`pocket-layout: classic`** agar HP/Bedrock memakai chest UI ber-texture, bukan form bawaan), `EconomyShopGUI/`, **`AuraSkills/` (6 menu Slate + `config.yml` + `messages/global.yml` ter-patch non-destruktif)**, `TAB/`, `LuckPerms/live-update-commands.txt`, `Essentials/motd-cipi-logo.txt`, `Geyser-Spigot/packs/CipiSMP-Ranks-Bedrock.mcpack`, `CraftEngine/config.v148.ready.yml` (tidak menimpa `config.yml`/`motd.txt`/`skincache.yml` otomatis), dan panduan `MULAI-TESTING.txt`. Tanpa `ItemsAdder/`, tanpa `BetterHud/` (addon terpisah), tanpa `.jar`, tanpa database.
- **Isi `dist/CipiSMP-Nautical-GUI-Pack-v3.9.zip`:** `CraftEngine/resources/cipi_gui/`, **`Live-Patched/` (DeluxeMenus + EconomyShopGUI live yang sudah dipatch & siap timpa)**, hub `/menu` (`/cipimenu`) & `/cipicrate`, `EconomyShopGUI/cipi-esgui-snippet.yml`, dan `CARA-PAKAI-GUI.txt`. Tersedia juga ZIP terpisah **`dist/CipiSMP-Live-Configs-Patched-v3.9.zip`** + laporan `dist/live-patch-report.json`.
- **Auto-patcher non-destruktif `tools/apply_cipi_gui.py`:** menjaga 100% `open_command` menu live, `*_requirement`, harga & halaman shop serta semua `*_commands` kecuali wiring hub yang disetujui (bisa dimatikan via `--no-hub-nav`); mengenali **semua warna stained glass** sebagai filler; selalu menulis `suppress_default_italics: true` (sebelumnya absen di `DeluxeMenus/config.yml` live); mem-patch struktur **EconomyShopGUI v7 asli** (`sections/*.yml`, `LanguageFiles/lang-en.yml`, `*-nav-bar` di `config.yml` dengan filler `AIR` agar parchment bersih di Java & Bedrock); mendukung `--install-hub` (mendaftarkan `/cipimenu` & `/cipicrate` tanpa menimpa ID lain) & `--add-rtp-worlds` (menambah Nether slot 11 & The End slot 15 sesuai `BetterRTP` live, Overworld slot 13 utuh).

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

# Jalankan 27 pengujian otomatis (gunakan 'set -o pipefail' bila dipipe ke tail!)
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

- ✅ **Sudah diverifikasi otomatis (37 unit test + CI — 13 rank/TAB v3.8 + 24 GUI/HUD/AuraSkills v4.1):** untuk v4.1 `test_09` mengunci 16 tombol `/menu` single-slot, tooltip hidup, lebar vanilla 182px & tanpa overlay; `test_20` mengunci warp crate + saldo kunci ExcellentCrates, `test_21` (6 menu Slate + action bar non-destruktif, `format_title: false`, material asli terjaga, `cipi_hub` di `4,0`, idempoten & `--no-auraskills`), `test_22` (43 sprite HUD Tier-A ukuran persis vanilla + alpha `{0,255}` + nol `.mcmeta`), `test_23` (referensi silang YAML BetterHud `images`/`layouts`/`huds`/`placeholders` + `enable-self-host: false` + terpisah dari ZIP utama), `test_24` (semua layout Merchant punya 4 frame unik & isi well berdekor identik piksel-per-piksel dengan panel polos); selain itu `test_13` juga mengaudit UV slot `crafting_table` & `furnace`/`blast_furnace`/`smoker`. Untuk fondasi GUI diverifikasi 36 layout kanvas `182/214×(32+18R)`, **interior 16×16 semua slot opaque `alpha=255`**, **alpha murni `{0,255}` pada seluruh frame GUI & tekstur item (nol glow buram)**, margin bawah rak transparan, codepoint `U+F000..U+F065` bebas tabrakan, **shift `\uf80a` = `-11` persis dari tabel `offset-characters` v148**, 22 layout × 4 fase benar-benar beranimasi, strip `.mcmeta` `64×512` 8 frame valid (f0 ≠ f2 di semua ikon animasi), YAML CraftEngine valid (102 images + 39 items), semua glyph teks PNG ≤5px (full small font 5×5) & subjudul preview tidak pernah terpotong, **100% `display_name` & `lore` full small-caps dengan kode warna & PAPI utuh**, karang samping hanya di `x≥176` (finial header tetap di tiang `x≤179`) & kedua finial Missions tidak tertutup plaque, demo `/cipimenu` (54 slot) & `/cipicrate` (27 slot, `OPEN` di 18–19) tanpa slot ganda & command 100% ASCII murni, geometri `generic_54.png` & `inventory.png` presisi tanpa rembesan vanilla, serta **audit `Live-Patched/` terhadap `live-configs/` (upload `main` `3b822b5`)**: ke-11 menu DM mempertahankan 100% `size`, `open_command`, `click_requirement`, slot item, material produk berbayar & semua `*_commands` di luar wiring hub yang disetujui (tombol `back` → `[openmenu] cipimenu` & link `[openmenu]` di `/guide`), semua target `[openmenu]` valid terhadap `config.yml`, tanpa tabrakan slot; ke-7 shop ESGUI mempertahankan 100% `buy`, `sell`, `slot`, `gui-rows` eksplisit, `stack-size` & material produk, **tinggi tiap layout ESGUI = `gui-rows` konten + 1 baris nav (`gui-rows: 3` → 4 baris / 36 slot untuk `/shop` utama & ke-7 kategori live)**, ke-19 halaman `Test.yml` diberi `gui-rows: 3` sehingga nol item melebihi kapasitas halaman, layar transaksi bebas entri `material: AIR` pemicu NPE `TransactionItem`, seluruh ikon DM di 13 menu memakai `material` vanilla non-AIR + `item_model: cipi_gui:<id>` yang cocok 1:1 dengan `ITEM_SPECS` & `items.yml` CE tanpa sisa `craftengine-` prefix (regresi log boot Paper 26.3 + DM 1.14.1 + ESGUI 7.3.4), dan setiap produk/tombol nav/tombol layar beli-jual (1-indexed & 0-indexed) terbukti berada di dalam bingkai `slot_accents`/`bar_wells`; serta rebuild 2× bit-identik. Untuk v3.8: validitas JSON/YAML, kecocokan 33 kode Unicode (21 rank + 12 glyph logo/UI) di ItemsAdder ↔ Vanilla Java ↔ CraftEngine ↔ Bedrock `.mcpack`, **kesamaan piksel 1:1 antara glyph logis Java dan sel Bedrock `glyph_E7.png`**, **logo voxel `640×416` tidak terpotong di keempat sisi + wordmark simetris piksel kiri=kanan + urutan chain scoreboard Bedrock→Java + alpha murni 0/255 (NEAREST 8×) + PNG 4K `3840×1920`**, **nol elemen bergaris (`─`, `┃`, `▰`, dsb.) di scoreboard/header/footer/animasi UI & semua slash command ASCII murni**, **sprite ping Nautical di ketiga pack Java (`ping_1` transparan penuh, `ping_5` tanpa hijau neon)**, pelestarian font vanilla (`include/default` & `unifont`), **21 gradasi isi & border unik**, bobot prefix LuckPerms, pelestarian 100% setting live di luar field yang di-patch, invariant layout 60 slot (fixed-slot tak menimpa `3-20`, skin hanya dari cache live), semua `%animation:...%` terdaftar & bossbar live identik, scoreboard 8 baris unik tanpa baris kosong, serta pelestarian 100% user, track, dan node non-prefix LuckPerms.
- ✅ **Sudah berjalan di live Paper 26.3 (CraftEngine 26.11 v148 + TAB 6.2.1 + Geyser):** badge rank, bossbar, & format font `reference` terkonfirmasi tampil di game; v3.8 mengganti scoreboard 14 baris berlogo besar menjadi clean scoreboard 8 baris berikon + logo voxel 3D sesuai referensi. Setelah update v3.8, jalankan `tab reload` + `ce reload all`, lalu rejoin & accept pack (disarankan GUI Scale 2–3).
