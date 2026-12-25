# Graphics with Japanese text

Source: static sweep of all 536 `2d/*.CNCG` and 1,303 unique 3D textures (`python -X utf8 tools/nds_gfx.py` ->
`work/gfx_survey/`), read by reviewers at sheet size. Spellings are unverified: re-read zoomed before redrawing. 3D
textures: none. The marker tour (phase 5) may add rows.

Format (verified: all render): LZ10 over NCGR/NCLR/NSCR/NCER with standard magics, names `.CNCG/.CNCL/.CNSC/.CNCE`.
Assets without `.CNSC`/`.CNCE` (`*.raw.png`) have their tile maps built by code.

| Asset (`2d/`) | Japanese | Screen |
|---|---|---|
| EH_TUT_EV_*.scr (about 30) | element chart, guide banners, element names, HUD buttons, menu screenshots | tutorial pictures |
| tutorial_BG_a/b/d-h.scr | element bar, インフォ, スキャン, コンバイン | tutorial screenshots |
| CenterMessage, StationedCenterMessage | ruby over mission start/fail, time up, down, reboot, clash | centre banners |
| GuideMessage, guide_list | チャンス!, ピンチ!, カガク合体!, タイデン, レイキャク, サンカ, カネツ, ケッショウ, ボタンをレンダ! ... | battle guide |
| chemical_arms | アームズかんせい ruby | combine result |
| game_info | QEX attack name banners | field HUD |
| elebile_ver8_obj | インフォ, スキャン, コンバイン, セット, キャンセル, はい, いいえ | field HUD, dialog |
| element_cord_obj | 1つけす, 決定 | element code entry |
| yes_no_button | はい, いいえ | dialog |
| savelordOBJ | ロード, さくじょ, はい, いいえ | save/load |
| savelord_upBG.raw | ハンターランク, ネーム ... | save panel |
| charamakingOBJ | かみがた, かおだち, 決定 | character creation |
| title_downOBJ | タッチしてください, はじめから, つづきから, エレメントコード | title menu |
| mode_selectOBJ | ソロミッション, チームミッション | mode select |
| upscreen_indexOBJ, upscreen_indexOBJ64k, upscreen_colony_indexOBJ | screen headers, room tabs | top screen |
| command_menu_downBG.raw, labo_down_bg.raw, mission_counter_infoBG.raw | label strips | profile, lab, mission counter |
| result_downBG_dummy.raw, result_upBG_dummy.raw | 入手した元素, result labels | results (check they are used) |
| area_title_01-06 | area names | area cards |
| boss01-13 (+_c) | boss names, QEX ブンカイ! | boss banners |
| scan_boss01-13 (+_c) | boss names | scan cards |
| logo_BK.raw, titleBG_multi.raw, Prt_title.raw, bg_rogo.scr, title_downOBJ | エレメントハンター logo | title. **Kept Japanese** (D5: no official English game logo; the art already carries "ELEMENTHUNTERS") |
| Prt_title, Prt_titleOBJ | ©バンダイナムコゲームス | copyright line, keep |

No Japanese seen: op*, ed*, combine_button_*, area maps, staff_roll_BG, EDcopyright, name_entry*, periodic_table*.
