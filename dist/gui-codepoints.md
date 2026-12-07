# CipiSMP Nautical GUI v4.1 (Captain's Chart Table + Merchant Harbor + AuraSkills + RPG HUD) — Codepoint & Item Reference

Semua glyph GUI berada di `minecraft:default` font pada **U+F000..U+F065** (102 glyph, 36 layout),
`ascent: 18`, `height: 32 + 18*rows`, offset **`<shift:-11>`** = raw **`\uf80a`** (tepat -11px).
Panel `/menu` memakai lebar vanilla `182px` (tanpa overhang). `menu_store` & `missions_6`
berlebar `214px` dengan karang di luar semua interior slot; panel lain berlebar `182px`.
Tekstur di `cipi_gui:font/gui_v39f/`. Inventory bawah & hotbar berasal dari override
`assets/minecraft/textures/gui/container/generic_54.png` (Java + CE BedrockGuiGenerator),
ditambah `inventory.png`, `crafting_table.png`, `furnace.png`, `blast_furnace.png`, `smoker.png`,
serta 43 sprite HUD vanilla ukuran presisi di `assets/minecraft/textures/gui/sprites/hud/` (Tier A).

## v4.1 — Redesain Hub, di atas fitur GUI/HUD v4.0

- **`/menu` — Meja Peta Nahkoda**: 16 tombol nyata satu slot, ritme simetris 4-3-4-3, lebar chest vanilla
  `182px`; peta laut pudar, kontur pantai, kompas tinta & jangkar kuningan. Tanpa kolase kartu, tombol
  melayang, overlay klik lintas-slot, atau tooltip tersembunyi. Setiap tombol menampilkan fungsi saat hover.
- **CipiCrate (`/cipicrate`)**: tombol `WARP` (slot 18–19) & ikon Kraken (slot 13) menjalankan
  `[close]` → `[player] warp crates` → `[sound] ENTITY_ENDERMAN_TELEPORT` (bukan `/crates`).
  Slot 11 menampilkan saldo 5 kunci ExcellentCrates & membuka `/shopkey`; slot 15 membuka store.
- **Merchant Harbor (ESGUI & toko DM)**: lengkung mahoni, paku kuningan, pennant crimson/teal
  beranimasi 4 fase, sumur pahat hangat & rel dermaga; harga/slot/`gui-rows` live 100% utuh.
- **`/warps` & `/rtp`**: 4 kartu pos destinasi (crates, pvp, afk, top) & 3 gerbang dimensi
  (Nether, Overworld, The End) dengan mask keras agar tidak menutup interior item.
- **AuraSkills (Slate)**: `commands.stats.enabled: false` (menghindari tabrakan `/stats` DM;
  stat Aura tetap dibuka dari `/skills` → tombol stats), `options.format_title: false` +
  title PAPI `%shift_raw_-11%%image_raw_cipi_gui:aura_*%`, `fill.enabled: false`, `item_model`
  native hanya di tombol nav non-head, tombol kembali `/menu` di slot kosong 36 `/skills`,
  serta actionbar `[ HP x/y | MP m/n | PWR p | $saldo ]` di `messages/global.yml`.
- **HUD dua tingkat**: Tier A (tanpa plugin baru) = sprite vanilla hotbar/selector/XP/heart/food/
  armor/air ukuran persis + actionbar AuraSkills. Tier B = `CipiSMP-BetterHud-Addon-v4.0.zip`
  terpisah (Captain Card kiri-atas + bar HP/Mana/Food/XP di atas hotbar, merge ke CraftEngine).

| Image ID | Char | Rows | Frame | Title (DeluxeMenus / ESGUI / AuraSkills PAPI) |
|---|---|---:|---:|---|
| `cipi_gui:menu_main` | `U+F000` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_main%` |
| `cipi_gui:menu_main_f1` | `U+F001` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_main_f1%` |
| `cipi_gui:menu_main_f2` | `U+F002` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_main_f2%` |
| `cipi_gui:menu_main_f3` | `U+F003` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_main_f3%` |
| `cipi_gui:menu_crate` | `U+F004` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate%` |
| `cipi_gui:menu_crate_f1` | `U+F005` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate_f1%` |
| `cipi_gui:menu_crate_f2` | `U+F006` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate_f2%` |
| `cipi_gui:menu_crate_f3` | `U+F007` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_crate_f3%` |
| `cipi_gui:menu_sub` | `U+F008` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub%` |
| `cipi_gui:menu_sub_f1` | `U+F009` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub_f1%` |
| `cipi_gui:menu_sub_f2` | `U+F00A` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub_f2%` |
| `cipi_gui:menu_sub_f3` | `U+F00B` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_sub_f3%` |
| `cipi_gui:menu_store` | `U+F00C` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_store%` |
| `cipi_gui:menu_store_f1` | `U+F00D` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_store_f1%` |
| `cipi_gui:menu_store_f2` | `U+F00E` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_store_f2%` |
| `cipi_gui:menu_store_f3` | `U+F00F` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_store_f3%` |
| `cipi_gui:shop_sections` | `U+F010` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections%` |
| `cipi_gui:shop_sections_f1` | `U+F011` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_f1%` |
| `cipi_gui:shop_sections_f2` | `U+F012` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_f2%` |
| `cipi_gui:shop_sections_f3` | `U+F013` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_f3%` |
| `cipi_gui:shop_section` | `U+F014` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_section%` |
| `cipi_gui:shop_section_f1` | `U+F015` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_section_f1%` |
| `cipi_gui:shop_section_f2` | `U+F016` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_section_f2%` |
| `cipi_gui:shop_section_f3` | `U+F017` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_section_f3%` |
| `cipi_gui:confirm` | `U+F018` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:confirm%` |
| `cipi_gui:confirm_f1` | `U+F019` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:confirm_f1%` |
| `cipi_gui:confirm_f2` | `U+F01A` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:confirm_f2%` |
| `cipi_gui:confirm_f3` | `U+F01B` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:confirm_f3%` |
| `cipi_gui:shop_sections_3` | `U+F01C` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_3%` |
| `cipi_gui:shop_sections_3_f1` | `U+F01D` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_3_f1%` |
| `cipi_gui:shop_sections_3_f2` | `U+F01E` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_3_f2%` |
| `cipi_gui:shop_sections_3_f3` | `U+F01F` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_3_f3%` |
| `cipi_gui:shop_category_3` | `U+F020` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_3%` |
| `cipi_gui:shop_category_3_f1` | `U+F021` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_3_f1%` |
| `cipi_gui:shop_category_3_f2` | `U+F022` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_3_f2%` |
| `cipi_gui:shop_category_3_f3` | `U+F023` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_3_f3%` |
| `cipi_gui:shop_category_4` | `U+F024` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_4%` |
| `cipi_gui:shop_category_4_f1` | `U+F025` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_4_f1%` |
| `cipi_gui:shop_category_4_f2` | `U+F026` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_4_f2%` |
| `cipi_gui:shop_category_4_f3` | `U+F027` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_4_f3%` |
| `cipi_gui:sellgui` | `U+F028` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:sellgui%` |
| `cipi_gui:sellgui_f1` | `U+F029` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:sellgui_f1%` |
| `cipi_gui:sellgui_f2` | `U+F02A` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:sellgui_f2%` |
| `cipi_gui:sellgui_f3` | `U+F02B` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:sellgui_f3%` |
| `cipi_gui:menu_warps` | `U+F02C` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_warps%` |
| `cipi_gui:menu_warps_f1` | `U+F02D` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_warps_f1%` |
| `cipi_gui:menu_warps_f2` | `U+F02E` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_warps_f2%` |
| `cipi_gui:menu_warps_f3` | `U+F02F` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_warps_f3%` |
| `cipi_gui:menu_rtp` | `U+F030` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rtp%` |
| `cipi_gui:menu_rtp_f1` | `U+F031` | 3 (size 27) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rtp_f1%` |
| `cipi_gui:menu_rtp_f2` | `U+F032` | 3 (size 27) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rtp_f2%` |
| `cipi_gui:menu_rtp_f3` | `U+F033` | 3 (size 27) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rtp_f3%` |
| `cipi_gui:menu_shopkey` | `U+F034` | 5 (size 45) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopkey%` |
| `cipi_gui:menu_shopkey_f1` | `U+F035` | 5 (size 45) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopkey_f1%` |
| `cipi_gui:menu_shopkey_f2` | `U+F036` | 5 (size 45) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopkey_f2%` |
| `cipi_gui:menu_shopkey_f3` | `U+F037` | 5 (size 45) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopkey_f3%` |
| `cipi_gui:menu_shopneth` | `U+F038` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopneth%` |
| `cipi_gui:menu_shopneth_f1` | `U+F039` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopneth_f1%` |
| `cipi_gui:menu_shopneth_f2` | `U+F03A` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopneth_f2%` |
| `cipi_gui:menu_shopneth_f3` | `U+F03B` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopneth_f3%` |
| `cipi_gui:menu_shopspawner` | `U+F03C` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopspawner%` |
| `cipi_gui:menu_shopspawner_f1` | `U+F03D` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopspawner_f1%` |
| `cipi_gui:menu_shopspawner_f2` | `U+F03E` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopspawner_f2%` |
| `cipi_gui:menu_shopspawner_f3` | `U+F03F` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopspawner_f3%` |
| `cipi_gui:aura_skills` | `U+F040` | 5 (size 45) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_skills%` |
| `cipi_gui:aura_skills_f1` | `U+F041` | 5 (size 45) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_skills_f1%` |
| `cipi_gui:aura_skills_f2` | `U+F042` | 5 (size 45) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_skills_f2%` |
| `cipi_gui:aura_skills_f3` | `U+F043` | 5 (size 45) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_skills_f3%` |
| `cipi_gui:aura_stats` | `U+F044` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stats%` |
| `cipi_gui:aura_stats_f1` | `U+F045` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stats_f1%` |
| `cipi_gui:aura_stats_f2` | `U+F046` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stats_f2%` |
| `cipi_gui:aura_stats_f3` | `U+F047` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stats_f3%` |
| `cipi_gui:aura_progression` | `U+F048` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_progression%` |
| `cipi_gui:aura_progression_f1` | `U+F049` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_progression_f1%` |
| `cipi_gui:aura_progression_f2` | `U+F04A` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_progression_f2%` |
| `cipi_gui:aura_progression_f3` | `U+F04B` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_progression_f3%` |
| `cipi_gui:aura_abilities` | `U+F04C` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_abilities%` |
| `cipi_gui:aura_abilities_f1` | `U+F04D` | 4 (size 36) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_abilities_f1%` |
| `cipi_gui:aura_abilities_f2` | `U+F04E` | 4 (size 36) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_abilities_f2%` |
| `cipi_gui:aura_abilities_f3` | `U+F04F` | 4 (size 36) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_abilities_f3%` |
| `cipi_gui:aura_sources` | `U+F050` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_sources%` |
| `cipi_gui:aura_sources_f1` | `U+F051` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_sources_f1%` |
| `cipi_gui:aura_sources_f2` | `U+F052` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_sources_f2%` |
| `cipi_gui:aura_sources_f3` | `U+F053` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_sources_f3%` |
| `cipi_gui:aura_stat_info` | `U+F054` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stat_info%` |
| `cipi_gui:aura_stat_info_f1` | `U+F055` | 6 (size 54) | 1 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stat_info_f1%` |
| `cipi_gui:aura_stat_info_f2` | `U+F056` | 6 (size 54) | 2 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stat_info_f2%` |
| `cipi_gui:aura_stat_info_f3` | `U+F057` | 6 (size 54) | 3 | `&f%shift_raw_-11%%image_raw_cipi_gui:aura_stat_info_f3%` |
| `cipi_gui:generic_1` | `U+F058` | 1 (size 9) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_1%` |
| `cipi_gui:generic_2` | `U+F059` | 2 (size 18) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_2%` |
| `cipi_gui:generic_3` | `U+F05A` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_3%` |
| `cipi_gui:generic_4` | `U+F05B` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_4%` |
| `cipi_gui:generic_5` | `U+F05C` | 5 (size 45) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_5%` |
| `cipi_gui:generic_6` | `U+F05D` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_6%` |
| `cipi_gui:menu_guide` | `U+F05E` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_guide%` |
| `cipi_gui:menu_rules` | `U+F05F` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rules%` |
| `cipi_gui:menu_settings` | `U+F060` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_settings%` |
| `cipi_gui:menu_socials` | `U+F061` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_socials%` |
| `cipi_gui:menu_stats` | `U+F062` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_stats%` |
| `cipi_gui:menu_vote` | `U+F063` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_vote%` |
| `cipi_gui:missions` | `U+F064` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:missions%` |
| `cipi_gui:missions_6` | `U+F065` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:missions_6%` |

## CraftEngine GUI Items (DeluxeMenus 1.14.1: `material` + `item_model`)

Di DeluxeMenus tulis `material: <BASE_UPPER>` + `item_model: <Item ID>` (bukan `craftengine-...`, bukan `AIR`).
CraftEngine otomatis membuat `assets/cipi_gui/items/<id>.json` dari setiap `cipi_gui:<id>` di bawah.

| Item ID (`item_model`) | DM `material` / Base CE (fallback Bedrock) | Animated |
|---|---|---|
| `cipi_gui:anchor` | `LODESTONE` (`minecraft:lodestone`) | 8 frame .mcmeta |
| `cipi_gui:back` | `SPECTRAL_ARROW` (`minecraft:spectral_arrow`) | 8 frame .mcmeta |
| `cipi_gui:bed` | `LIGHT_BLUE_BED` (`minecraft:light_blue_bed`) | 8 frame .mcmeta |
| `cipi_gui:book` | `WRITTEN_BOOK` (`minecraft:written_book`) | 8 frame .mcmeta |
| `cipi_gui:chat` | `WRITABLE_BOOK` (`minecraft:writable_book`) | 8 frame .mcmeta |
| `cipi_gui:clock` | `CLOCK` (`minecraft:clock`) | 8 frame .mcmeta |
| `cipi_gui:close` | `BARRIER` (`minecraft:barrier`) | 8 frame .mcmeta |
| `cipi_gui:coin` | `GOLD_INGOT` (`minecraft:gold_ingot`) | 8 frame .mcmeta |
| `cipi_gui:compass` | `COMPASS` (`minecraft:compass`) | 8 frame .mcmeta |
| `cipi_gui:confirm_no` | `RED_DYE` (`minecraft:red_dye`) | 8 frame .mcmeta |
| `cipi_gui:confirm_yes` | `LIME_DYE` (`minecraft:lime_dye`) | 8 frame .mcmeta |
| `cipi_gui:crate` | `BARREL` (`minecraft:barrel`) | 8 frame .mcmeta |
| `cipi_gui:discord` | `FEATHER` (`minecraft:feather`) | 8 frame .mcmeta |
| `cipi_gui:end_eye` | `ENDER_EYE` (`minecraft:ender_eye`) | 8 frame .mcmeta |
| `cipi_gui:filler` | `GRAY_STAINED_GLASS_PANE` (`minecraft:gray_stained_glass_pane`) | static |
| `cipi_gui:food` | `COOKED_COD` (`minecraft:cooked_cod`) | 8 frame .mcmeta |
| `cipi_gui:heart` | `RED_DYE` (`minecraft:red_dye`) | 8 frame .mcmeta |
| `cipi_gui:key` | `TRIPWIRE_HOOK` (`minecraft:tripwire_hook`) | 8 frame .mcmeta |
| `cipi_gui:mana` | `LIGHT_BLUE_DYE` (`minecraft:light_blue_dye`) | 8 frame .mcmeta |
| `cipi_gui:map` | `FILLED_MAP` (`minecraft:filled_map`) | 8 frame .mcmeta |
| `cipi_gui:nether` | `MAGMA_CREAM` (`minecraft:magma_cream`) | 8 frame .mcmeta |
| `cipi_gui:next` | `ARROW` (`minecraft:arrow`) | 8 frame .mcmeta |
| `cipi_gui:next_off` | `ARROW` (`minecraft:arrow`) | static |
| `cipi_gui:pearl` | `HEART_OF_THE_SEA` (`minecraft:heart_of_the_sea`) | 8 frame .mcmeta |
| `cipi_gui:prev` | `ARROW` (`minecraft:arrow`) | 8 frame .mcmeta |
| `cipi_gui:prev_off` | `ARROW` (`minecraft:arrow`) | static |
| `cipi_gui:profile` | `GOLDEN_HELMET` (`minecraft:golden_helmet`) | 8 frame .mcmeta |
| `cipi_gui:rtp` | `ENDER_PEARL` (`minecraft:ender_pearl`) | 8 frame .mcmeta |
| `cipi_gui:settings` | `COMPARATOR` (`minecraft:comparator`) | 8 frame .mcmeta |
| `cipi_gui:shard` | `AMETHYST_SHARD` (`minecraft:amethyst_shard`) | 8 frame .mcmeta |
| `cipi_gui:shop` | `EMERALD` (`minecraft:emerald`) | 8 frame .mcmeta |
| `cipi_gui:skill` | `EXPERIENCE_BOTTLE` (`minecraft:experience_bottle`) | 8 frame .mcmeta |
| `cipi_gui:skull` | `SKELETON_SKULL` (`minecraft:skeleton_skull`) | 8 frame .mcmeta |
| `cipi_gui:sort` | `HOPPER` (`minecraft:hopper`) | 8 frame .mcmeta |
| `cipi_gui:spawner` | `IRON_BARS` (`minecraft:iron_bars`) | 8 frame .mcmeta |
| `cipi_gui:sword` | `NETHERITE_SWORD` (`minecraft:netherite_sword`) | 8 frame .mcmeta |
| `cipi_gui:trophy` | `BELL` (`minecraft:bell`) | 8 frame .mcmeta |
| `cipi_gui:vote` | `NETHER_STAR` (`minecraft:nether_star`) | 8 frame .mcmeta |
| `cipi_gui:wave_filler` | `BLUE_STAINED_GLASS_PANE` (`minecraft:blue_stained_glass_pane`) | 8 frame .mcmeta |
