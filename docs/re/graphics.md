# Graphics with Japanese text

Source: static sweep of all 536 `2d/*.CNCG` and 1,303 unique 3D textures (`python -X utf8 tools/nds_gfx.py` ->
`work/gfx_survey/`), read by reviewers at sheet size. Spellings are unverified: re-read zoomed before redrawing. 3D
textures: none. The marker tour (phase 5) may add rows.

Format (verified: all render): LZ10 over NCGR/NCLR/NSCR/NCER with standard magics, names `.CNCG/.CNCL/.CNSC/.CNCE`.
Assets without `.CNSC`/`.CNCE` (`*.raw.png`) have their tile maps built by code.

Redrawn by `tools/gfx.py` from `gfx/*.tsv` (`draw GROUP` writes before/after pictures to `gfx/out/`; the build runs all
groups). `tools/translate_check.py` fails while a name below is in no group and its row is not `kept: why`.

| Asset (`2d/`) | Japanese | Screen | State |
|---|---|---|---|
| EH_TUT_EV_020_A, EH_TUT_EV_020_B, EH_TUT_EV_020_C, EH_TUT_EV_020_D, EH_TUT_EV_020_E, EH_TUT_EV_030_D, EH_TUT_EV_040_A, EH_TUT_EV_040_B, EH_TUT_EV_040_C, EH_TUT_EV_040_D | element chart, element names, HUD buttons | tutorial pictures | tut1 |
| EH_TUT_EV_050_A, EH_TUT_EV_050_B, EH_TUT_EV_050_C, EH_TUT_EV_050_D, EH_TUT_EV_050_E, EH_TUT_EV_060_A, EH_TUT_EV_060_B, EH_TUT_EV_070_A, EH_TUT_EV_090_B, EH_TUT_EV_140_C | HUD buttons, element names, guide banner | tutorial pictures | tut2 |
| EH_TUT_EV_170_B, EH_TUT_EV_170_C, EH_TUT_EV_170_D, EH_TUT_EV_180_C, EH_TUT_EV_200_A, EH_TUT_EV_200_B, EH_TUT_EV_200_D | menu screenshots | tutorial pictures | tut3 |
| tutorial_BG_a, tutorial_BG_b, tutorial_BG_d, tutorial_BG_e, tutorial_BG_f, tutorial_BG_g, tutorial_BG_h | element bar, インフォ, スキャン, コンバイン | tutorial screenshots | tut3 |
| CenterMessage, StationedCenterMessage | ruby over mission start/fail, time up, down, reboot, clash | centre banners | banners |
| GuideMessage, guide_list | チャンス!, ピンチ!, カガク変化!, タイデン, レイキャク, サンカ, カネツ, ケッショウ, ボタンをレンダ! ... | battle guide | guide |
| chemical_arms | アームズかんせい ruby | combine result | banners |
| game_info | QEX name banners | field HUD | banners |
| elebile_ver8_obj | インフォ, スキャン, コンバイン, セット, キャンセル, はい, いいえ | field HUD, dialog | menus |
| element_cord_obj | 1つけす, 決定 | element code entry | menus |
| yes_no_button | はい, いいえ | dialog | menus |
| savelordOBJ | ロード, さくじょ, はい, いいえ | save/load | menus |
| savelord_upBG | ハンターランク, ネーム ... | save panel | panels |
| savelord_BG | ネーム, プレイタイム, 元素カイシュウ (map savelord_BGwindow) | load panel | panels |
| charamakingOBJ | かみがた, かおだち, 決定 | character creation | menus |
| title_downOBJ | タッチしてください, はじめから, つづきから, エレメントコード | title menu | menus |
| mode_selectOBJ | ソロミッション, チームミッション | mode select | menus |
| upscreen_indexOBJ, upscreen_indexOBJ64k, upscreen_colony_indexOBJ | screen headers, room tabs | top screen | headers |
| command_menu_downBG, labo_down_bg, mission_counter_infoBG | label strips | profile, lab, mission counter | panels |
| result_downBG_dummy, result_upBG_dummy | 入手した元素, result labels | none found: mock-ups with fixed numbers, the real results screen draws text | kept: dummy art. Phase 8 confirms on the results screen |
| area_title_0[1-6] | area names | area cards | banners |
| boss0[1-9], boss1[0-3], boss0[2347]_c, boss13_c | boss names, QEX ブンカイ! | boss banners | bosses |
| scan_boss0[1-9], scan_boss1[0-3], scan_boss0[2347]_c, scan_boss13_c | boss names | scan cards | bosses |
| logo_BK, titleBG_multi, Prt_title, bg_rogo, title_downOBJ (logo part) | エレメントハンター logo | title | kept: D5, D9, no official English game logo; the art already carries "ELEMENTHUNTERS" |
| Prt_title, Prt_titleOBJ | ©バンダイナムコゲームス | copyright line | kept: legal line, D13 |

Never loaded (no code holds their file numbers, and no route in phase 8 opened them; redrawn all the same):
`mode_selectOBJ`, `game_info`, `keyconfig.CNSC`, `labo_down_bg02.CNSC`. Every other redrawn picture was opened in a
phase-8 run and read in English (`tools/phase8_check.py` compares the file log with the list of changed pictures).
Files are opened by number at `0x0214D5C4` (r2 = NitroFS file number): `textlog.lua` logs it as `FILE n`, and its
`FILESWAP` opens another picture in its place (area cards, boss scans, tutorial backgrounds: `PICTURES` in `qa_tour.py`).

No Japanese seen: the other 39 EH_TUT_EV_* pictures (gameplay shots and element charts with symbols only; checked by
eye in phase 7), op*, ed*, combine_button_*, area maps, staff_roll_BG, EDcopyright, name_entry*, periodic_table*.
