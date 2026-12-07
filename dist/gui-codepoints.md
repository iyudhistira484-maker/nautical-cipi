# CipiSMP Nautical GUI v3.9 (Jinno-style) — Codepoint & Item Reference

Semua glyph GUI berada di `minecraft:default` font pada **U+F000..U+F032** (51 glyph, 30 layout),
`ascent: 18`, `height: 32 + 18*rows`, offset **`<shift:-11>`** = raw **`\uf80a`** (tepat -11px).
Panel `menu_main`, `menu_store`, `missions_6` berlebar `214px` (karang keluar bingkai di container `x>=173`,
di luar semua interior slot). Panel lain berlebar `182px`.
Tekstur di `cipi_gui:font/gui_v39d/`. Inventory bawah & hotbar berasal dari override
`assets/minecraft/textures/gui/container/generic_54.png` (Java + CE BedrockGuiGenerator).

| Image ID | Char | Rows | Frame | Title (DeluxeMenus / ESGUI) |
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
| `cipi_gui:generic_1` | `U+F01C` | 1 (size 9) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_1%` |
| `cipi_gui:generic_2` | `U+F01D` | 2 (size 18) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_2%` |
| `cipi_gui:generic_3` | `U+F01E` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_3%` |
| `cipi_gui:generic_4` | `U+F01F` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_4%` |
| `cipi_gui:generic_5` | `U+F020` | 5 (size 45) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_5%` |
| `cipi_gui:generic_6` | `U+F021` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:generic_6%` |
| `cipi_gui:menu_guide` | `U+F022` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_guide%` |
| `cipi_gui:menu_rtp` | `U+F023` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rtp%` |
| `cipi_gui:menu_rules` | `U+F024` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_rules%` |
| `cipi_gui:menu_settings` | `U+F025` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_settings%` |
| `cipi_gui:menu_shopkey` | `U+F026` | 5 (size 45) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopkey%` |
| `cipi_gui:menu_shopneth` | `U+F027` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopneth%` |
| `cipi_gui:menu_shopspawner` | `U+F028` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_shopspawner%` |
| `cipi_gui:menu_socials` | `U+F029` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_socials%` |
| `cipi_gui:menu_stats` | `U+F02A` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_stats%` |
| `cipi_gui:menu_vote` | `U+F02B` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_vote%` |
| `cipi_gui:menu_warps` | `U+F02C` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:menu_warps%` |
| `cipi_gui:missions` | `U+F02D` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:missions%` |
| `cipi_gui:missions_6` | `U+F02E` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:missions_6%` |
| `cipi_gui:sellgui` | `U+F02F` | 6 (size 54) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:sellgui%` |
| `cipi_gui:shop_category_3` | `U+F030` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_3%` |
| `cipi_gui:shop_category_4` | `U+F031` | 4 (size 36) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_category_4%` |
| `cipi_gui:shop_sections_3` | `U+F032` | 3 (size 27) | 0 | `&f%shift_raw_-11%%image_raw_cipi_gui:shop_sections_3%` |

## CraftEngine GUI Items (DeluxeMenus: `craftengine-cipi_gui:<id>`)

| Item ID | Base Material (fallback Bedrock) | Animated |
|---|---|---|
| `cipi_gui:back` | `minecraft:spectral_arrow` | 8 frame .mcmeta |
| `cipi_gui:bed` | `minecraft:light_blue_bed` | 8 frame .mcmeta |
| `cipi_gui:book` | `minecraft:written_book` | 8 frame .mcmeta |
| `cipi_gui:chat` | `minecraft:writable_book` | 8 frame .mcmeta |
| `cipi_gui:clock` | `minecraft:clock` | 8 frame .mcmeta |
| `cipi_gui:close` | `minecraft:barrier` | 8 frame .mcmeta |
| `cipi_gui:coin` | `minecraft:gold_ingot` | 8 frame .mcmeta |
| `cipi_gui:compass` | `minecraft:compass` | 8 frame .mcmeta |
| `cipi_gui:confirm_no` | `minecraft:red_dye` | 8 frame .mcmeta |
| `cipi_gui:confirm_yes` | `minecraft:lime_dye` | 8 frame .mcmeta |
| `cipi_gui:crate` | `minecraft:barrel` | 8 frame .mcmeta |
| `cipi_gui:discord` | `minecraft:feather` | 8 frame .mcmeta |
| `cipi_gui:end_eye` | `minecraft:ender_eye` | 8 frame .mcmeta |
| `cipi_gui:filler` | `minecraft:gray_stained_glass_pane` | static |
| `cipi_gui:heart` | `minecraft:red_dye` | 8 frame .mcmeta |
| `cipi_gui:key` | `minecraft:tripwire_hook` | 8 frame .mcmeta |
| `cipi_gui:nether` | `minecraft:magma_cream` | 8 frame .mcmeta |
| `cipi_gui:next` | `minecraft:arrow` | 8 frame .mcmeta |
| `cipi_gui:next_off` | `minecraft:arrow` | static |
| `cipi_gui:pearl` | `minecraft:heart_of_the_sea` | 8 frame .mcmeta |
| `cipi_gui:prev` | `minecraft:arrow` | 8 frame .mcmeta |
| `cipi_gui:prev_off` | `minecraft:arrow` | static |
| `cipi_gui:profile` | `minecraft:golden_helmet` | 8 frame .mcmeta |
| `cipi_gui:rtp` | `minecraft:ender_pearl` | 8 frame .mcmeta |
| `cipi_gui:settings` | `minecraft:comparator` | 8 frame .mcmeta |
| `cipi_gui:shard` | `minecraft:amethyst_shard` | 8 frame .mcmeta |
| `cipi_gui:shop` | `minecraft:emerald` | 8 frame .mcmeta |
| `cipi_gui:skull` | `minecraft:skeleton_skull` | 8 frame .mcmeta |
| `cipi_gui:spawner` | `minecraft:iron_bars` | 8 frame .mcmeta |
| `cipi_gui:sword` | `minecraft:netherite_sword` | 8 frame .mcmeta |
| `cipi_gui:trophy` | `minecraft:bell` | 8 frame .mcmeta |
| `cipi_gui:vote` | `minecraft:nether_star` | 8 frame .mcmeta |
| `cipi_gui:wave_filler` | `minecraft:blue_stained_glass_pane` | 8 frame .mcmeta |
