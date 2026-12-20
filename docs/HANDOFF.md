# Wanted: Weapons of Fate (Xbox 360): handoff

ReXGlue static recompilation of *Wanted: Weapons of Fate* (GRIN / Warner Bros. Interactive, 2009), built with the
same ReXGlue SDK v0.10.1 and Skullburglar native renderer as the Bourne, Eat Lead, 007 Quantum of Solace, Madden and
Blood Stone ports. Project name `wwof`. Folder `I:\360-ports\wwof` (moved from `%USERPROFILE%\source\repos\wwof` on 13 Dec); SDK work folder
`I:\rgsdk\rexglue-src-wwof` (from `C:\rexglue-src-wwof`, 13 Dec: build_sdk.bat / build_installer.bat use it when it exists,
and build_sdk.bat configures its build folder from scratch when the cache names another place). Started 2026-12-03.
**This file is how work resumes after a context reset:** update it (here and the project copy `wwof/HANDOFF.md`)
whenever something is found, decided or changed, not only at the end of a session, and keep "Resume here" current.

## Resume here (updated 2026-12-18)

### Black main menu: FIXED by SDK `0041-invalidate-physical-commit.patch` (user 07:34: 0 black of 10, no STALE pages)

Cause: the renderer uploaded pages the game had freed (a draw still pointing there); a free page can't be
write-watched, but the shared-memory copy was marked valid; PhysicalHeap::Release only invalidates watched pages and
Alloc invalidated nothing, so when the game re-allocated those pages (the menu's 4 KB vertex buffers in the E heap,
1D965000-1D9D9000) its writes were never seen and the GPU drew the old Bink-plane bytes. 0041 makes PhysicalHeap
Alloc / AllocFixed / AllocRange call every invalidation callback for the committed range. **Worth porting to the other
games** (same SDK code; any "random" stale-geometry or black-screen bug). Found with native diagnostic 0308 (watch
check, BOTS_GFX_WATCH_CHECK; deleted after the fix, in git history at 3ff46b9). Diagnostics 0305 (finite floats), 0306
(texture memo switch), 0307 (vertex check), 0308 and `--mouse_look_test` deleted (7:40). SDK bundle wwof7.
**Release:** v0.1.0 was already published (on 3f481d4, with the bug), so the fix ships as **0.1.1** (launcher VERSION
and GAME_VERSION 0.1.1, so 0.1.0 installs rebuild; CMake WWOF_RELEASE 0.1.1). Next: user tags v0.1.1, the workflow
makes the draft and uploads the wwof7 bundle to the `sdk` release, user tests the installer, then publishes.

### Pause menu background black now and then (user 08:28, after 0041): FIXED by 0309 (user 11 Dec 18:47: "fixed for now")

Black background, menu options drawn. Theory: 0041's commit reports reached the renderer's exact-write callback (0304)
as CPU writes; the game commits memory and then resolves into it, but runs ahead of the command processor, so the
commit can be processed after the resolve and the fresh resolve image is dropped. Fix: SDK 0041 now sets
Memory::InCommitInvalidation() during the reports (OWN_PATCHES wf42) and native `0309-commit-not-exact-write.patch`
skips them in OnExactWrite (they still invalidate uploads and textures). Not confirmed: if the pause menu still goes
black, look at what its background samples (draw trace while paused).

### Combat music off, part 3: the slow-motion sequences' songs (20 Dec 08:45; CONFIRMED 08:52 in 5c89024)

User 08:34: leave the video; make the slow-motion sequence music part of the setting. Found: level 1 part C's
mission (01_APT_C mission.xmb) has ScriptPlayMusic play_music_002 with music = "int_seq_1" (a one-mode 30 s song,
db\song\i\int_seq_1, music_int_seq_1); int_seq_2-4 are in 03_DCF_B, 04_AIR_C, 06_CF_C. combat_music.cpp now also
patches ScriptElements.lua's ScriptPlayMusic:on_executed (main/116; constants play_nice, stop_nice, the
"[PlayerMusic][ScriptPlayMusic:on_executed] " message): its cat_print debug line (22-28) becomes a range check that
skips songs "int_seq_1" <= music <= "int_seq_4" (LT compares string contents; constants 'sound' / the message
repointed at interned "int_seq_1" / "int_seq_4"); in range jumps to 53 (as music = "none"), so the level's song plays
on. Checked by disassembling a patched copy (slots _values 0, music 1, sound 8, message 9). Log: "combat_music: off for
the slow-motion sequences".

**Confirmed (user 08:52, run 08:40-08:50):** "slo mo seq music stopped playing"; the log has the patch line on
every level load. SWAT Leader cutscene still parked.

### Dark patches over ceilings / upper walls in level 1 interiors (20 Dec 08:44 recordings; not fixed)

User recordings (08:44:06, 08:44:28; 4K, FSR, full_res_lighting OFF): a large dark rectangle covers the ceiling and
upper walls, appearing and vanishing as the camera turns. Log (same run): 08:42:23 fetches at 1C1EF000 (1120x640
format 36) and 130BE000 (1120x640 format 6) served by resolve images 601 frames old (0312). Lighting-size buffers read
from a stale resolve copy would draw an old/dark lighting rectangle: likely the same bug as the tester's one-frame
light rectangle (mission 2, full_res_lighting ON), so the switch isn't the cause. Next: the same rooms with
full_res_lighting on (does the size matter?), then look at how texture_at_ picks a resolve image over guest memory
(prefer a fresh guest write / drop resolve images not re-resolved for N frames).
**Test 11:12 (full_res_lighting ON, user 11:14): patches gone.** Log: no stale 1120x640 / lighting-size fetches
(only 1B837000 320x180, 1C10C000 1x1, 14951000 1280x720). So the bug needs the game's 1120x640 lighting size.
Workaround on offer: full_res_lighting on by default.
**Cause found (11:30) and fix written: native `0313-tiled-resolve-same-frame.patch` (SDK bundle wwof13; not built).**
TiledResolveBase (renderer.cpp) treats a resolve as a tile of any older image of the same format and width whose
footprint holds the destination at a 4 KB-tile multiple, and textures_ keeps every image ever made. After the level
heap moved a lighting buffer inside an older same-size image's footprint, its resolves went into that old image at an
offset; texture_at_ at its own address kept its first image, never resolved again (0312's ages grow without end:
601 -> 42721 / 43201 frames at exit), and the light passes sampled it: an old (dark) lighting rectangle. 1280x720
buffers didn't collide that way. 0313: only an image resolved earlier in the same frame (resolve_frame_ == frame_)
takes a copy (tiles of one frame, 007's atlas, Blood Stone's strips all do); BOTS_GFX_TILED_ANY_AGE=1 = old rule.
Logs the first 16 refusals: "resolve to X (WxH format F) kept as its own image, not a tile of BASE ... resolved N
frames ago". Test: tools\build_native.bat, cmake --build, full_res_lighting OFF, the same level 1 rooms; expect no
patches, those log lines, and no 0312 lines for 1120x640 addresses. May also be the mission 2 light rectangle and the
SWAT Leader cutscene (Bink planes in level memory inside an old image's footprint).
**Test 11:25 (build 11:24, renderer DLL 11:24, full_res_lighting OFF; user 11:27): no dark patches.** No 0312
lines for 1120x640 addresses; no "kept as its own image" lines either (a 1.5 min run: the earlier runs hit the
collision ~2 min in, so watch for it in longer sessions). User: shadows look the same with full_res_lighting on or
off (expected: the shadow map's size is separate).

### Test 20 Dec 08:23-08:32 (wf47 / wwof12 build 08:21): slow-mo music stays, cutscene fine this time

- MusicPlayer:set_mode patch loaded ("combat_music: off in MusicPlayer:set_mode") yet the slow-motion sequence's
  action music still played: it isn't a mode change. Likely a sequence song started on its own (db\song\i\int_seq_1-4:
  one mode "normal", 30 s of music_int_seq_N), or a sound cue outside the music system. Not chased further yet.
- SWAT Leader cutscene played fine (08:30:25; planes physical 0x1445E000-0x14650000); no 0312 line for them. 0312 logged
  stale resolve images being fetched: 1E291000 (menu video image, 675 frames), 1BA3F000, 1C102000, **14B59000
  (1280x720, 13234 frames)** in the cutscene memory region, 1C1EF000 / 1C16F000 / 1BD2C000 / 15795000 (42721-56964
  frames, at exit). The garbled runs depend on where the planes land: still the stale-resolve-at-plane-address theory,
  not confirmed (no garbled run with 0312 yet).

### Native 0312: stale resolve image fetch log (20 Dec 08:10; OWN_PATCHES wf47, SDK bundle wwof12; not built)

Diagnostic for the garbled in-level Bink cutscenes (second run 08:01:43: planes again in physical 0x142xxxxx-0x144xxxxx,
now laid out normally, still garbled; the layout isn't it, the level memory is). Renderer::ResolvedTexture serves a
fetch from texture_at_ (latest resolve destination at that guest address) before guest memory; 0312 logs the first
32 addresses served by a resolve image not resolved again for over 600 frames: "fetch at X (WxH format F) served by
resolve image WxH vk format V resolved N frames ago". A Bink plane address there = the cutscene samples an old
render target. Upstream rexglue-sdk has no Bink issues or PRs (searched 20 Dec). Needs tools\build_native.bat, then
build_installer.bat, and delete the install's rexglue-sdk folder is not needed (new bundle name).

### Combat music off, part 2: MusicPlayer:set_mode (20 Dec 07:55; written, not built)

User 07:49: calm music in fights now, but "action music still played during the slow motion sequence". Mode changes
also come from cinematic actions (CoreActionManager: music:player():set_mode(self.music_mode, PRIORITY_LVLDESIGN_*)),
not only PlayerMusic. combat_music.cpp now also patches CoreMusicPlayer.lua's MusicPlayer:set_mode (main/10, found by
_request_mode_change + _mode_change_queue; first 15 opcodes checked): instructions 0-6 map r1 battle / navigation to
navigation_calm (EQ 0 + JMP +1 + LOADK, then JMP to 15), replacing a _log call and the name type assert; constants
_log / set_mode / the assert message repointed at the interned strings, made with the game's luaS_newlstr
(0x8269B588) from the undump hook (L = r3 before the call; PatchLoaded(main_proto, L, ctx, base)). Checked by
disassembling a patched copy. Log: "combat_music: off in MusicPlayer:set_mode". If the slow-motion music is a song
started with play_nice (not a mode change), this doesn't reach it.

### Player reports on 0.1.5 (20 Dec 07:25; report zip 18 Dec 09:59, RTX 5080, 4K, combat_music = false)

- **Combat music still plays in level 1's early fights, stops later.** The patch applied (log "combat_music: off" on
  each load). Cause: level 1's songs (db\song\0\01_cross_apartment_cross_apartment.xml, ..._apartment_man_ha000)
  play the same section of music_track24 (38-319 s) for "navigation" and "battle"; only navigation_calm (4-23 s)
  differs. The patch turns battle into navigation, so level 1 still plays it. Mission 2's song
  (02_mountain_village_rescue_the_immo000) has three distinct sections. 45 songs in quick.bundle (db\song\); asked
  the user to extract them all. All 45: 9 have navigation == battle (level 1's two; single-track songs;
  catacombs). **User chose calm music only** (74f4246; **works**, user 20 Dec 07:39: calm music in level 1's fights): with combat_music off, PlayerMusic main/16's LOADKs of
  battle AND navigation load navigation_calm. The other option (rewrite only level 1's songs) needs a hook on the
  game's zlib: those songs load from the level's LinearFile, so the read filter sees compressed bytes.
- **Cutscene after the SWAT Leader plays as garbage** (YouTube 1Eebw7OAacY, 59 s 4K): a Bink video; coloured
  blocks and grey bars, subtitles and "Press B to skip" drawn fine. Level 2's intro video played fine. Same look as
  the attract-mode garbage (12 Dec).
  **bink_trace run (user, 20 Dec 07:41-07:49, game.log on F:):** the cutscene is bink watch 17 (07:47:42, end of
  level 1). Its six planes (1280x720 Y, 640x360 cR/cB, x2; fmt 04900002, fetch 0A000002 / 06000002 like the good
  videos) sit in level-heap physical memory **0x142A6000-0x147AC000**, frame 0's chroma planes *above* its Y plane
  (F440E000 Y, F47AB000 cR, F461C000 cB); the menu / loading videos that play fine use 0x1D6xxxxx-0x1E8xxxxx with
  cR = Y-0x44000, cB = Y-0x88000. Plane hashes change every 0.5 s (the decoder writes; renderer: 633 "reloaded after
  CPU writes" during it, 20 draws a frame), so the decode reaches memory and the renderer reloads it, yet it draws
  garbage. Video 10 (07:41:37, in level, planes at 0x12412000-0x13259000, cR 0xE00000 above its Y): FrameNum turned
  to 3308908538 after 5 s (Bink struct overwritten or freed). Not checked yet: what else uses 0x14xxxxxx in the level
  (a resolve target's memory? 49 resolve targets, 327 MB; "resolve image ... kept" lines only log the first few;
  BOTS_GFX_RESOLVE_EXACT only covers images from the last 4 frames). Next: RenderDoc capture of a cutscene frame, or
  log texture lookups / resolve images overlapping the Bink planes when Create_Bink_textures runs (bink_trace.cpp).

### Release 0.1.5 (prepared 18 Dec 19:20; **published 19:34**, user)

VERSION, GAME_VERSION and CMake WWOF_RELEASE 0.1.5 (game changes: player_character, combat_music, SDK patch 0045;
installs rebuild), SDK bundle wwof11 (OWN_PATCHES wf46). Notes docs/releases/0.1.5.md. Graphics bugs (heat shimmer,
light rectangle) left for later (user). Tag push is the user's: `git tag v0.1.5 origin/main`, `git push origin v0.1.5`.

### Shadows: left as the original (user, 18 Dec 19:08)

Blocky stair-stepped shadow edges with a dotted rim (user screenshot 18:54, render scale 2): the shadow map's own
texel size (cascaded, 4 slices in quarters of one `shadow_depth` target, core\shaders\shadow_processor.xml slices
0-800 / 650-1600 / 1300-5500 / 5100-17500; size set in engine code, not data; render scale doesn't enlarge it) plus the
game's dithered softening at scene resolution. Full-resolution lighting doesn't affect it. A bigger map would mean
finding the engine's shadow_depth size (EDRAM caps it near 1536x1536) or a renderer-side upscale of that target.
User chose to keep the original look.

### Tester videos (18 Dec 18:38; mission 2, 02_RES levels (user 18:48); 0.1.4, RTX 5080, 4K, render scale 3, full_res_lighting on; not reproduced yet)

- **Smoke as flat squares** (YouTube IFSiCcIo3Eg, 5 s, mission 2 turret, 02_RES_B): the turret's barrel
  steam, db\effect\m240_steam.xml (02_RES_B LinearFile): billboards with texture heat_dist_bm, blend add,
  render_template **heat_shimmer** (rtdb sort 1900; method compiled), growing to 500 units, rotating, rising
  (acceleration 0 0 50): a screen-refraction pass that samples a copy of the scene behind it. In game: flat pale
  squares, so the scene copy it samples (or its UVs at render scale) is wrong. Not the textures: e_smoke_* are fine
  DXT5 with alpha (checked). Next: does it happen at render scale 1? Then trace the shimmer draw's textures.
- **One-frame light flash with straight edges** (17unljWEMzE, 17 s, balcony above a courtyard at night, frames 724 and
  987 of 60 fps): a lit rectangle round the courtyard pillar for one frame next to an enemy's muzzle flash: a point
  light drawn as its full screen rectangle without falloff. Suspect render scale / full_res_lighting
  (max_lighting_resolution 1280x720 at 4K). The reported "distortion at the bottom of the screen": not seen in any
  frame (bottom 120 rows checked once a second, bottom 40 rows frame by frame at the flash).
- Log (game.previous.log, 16 Dec): clean 7-minute session, no errors.
Next: try both with render scale 1 and full_res_lighting off; RenderDoc / BOTS_GFX_TRACE_TEXTURES on the smoke.

### Arana / Cathy: rewrite player_spider's object, not its unit (18 Dec 18:35; **works**, user 18:34)

18:27 test (SDK 0045 built, log "player_spider's unit loads beings_spiderGirl"): the swap ran, then a crash in
sub_821BC090 (read of 0) under the player's extension setup: the NPC objects have their own animation_set (khaty /
spiderGirl) and animation_group "enemy", not "wesley" / "player". Now the read filter rewrites beings_player_spider.xml
instead: spider -> spiderGirl / khaty everywhere, the body graphic_group's meshes set to the model's own (Arana: head
hands body eyes; Cathy: arms body eyes hair; from the .diesel strings), indentation dropped, space-padded to the same
length. Checked on the real file: the Arana result has the same elements as the game's own beings_player_arana.xml;
both parse. All three models have the same *_col parts and wesley_*_xtr points (no LegWeapon in any, Sloan's either).

### SDK patch 0045 read filter (18 Dec 18:20; OWN_PATCHES wf46, SDK bundle wwof11; written, not built)

The guest-side swap (hook on sub_829D83C8) never ran (18:13 test: Arana and Cathy both showed the henchman, no
"unit loads" log line): the bundle is also read through a stored pointer to the NtReadFile thunk (0x82D63DC8 holds
0x82BFF50C), not only via sub_829D83C8. tools/sdk-patches/0045-read-filter.patch: new include
rex/kernel/xboxkrnl/read_filter.h, SetReadFilter(f); NtReadFile_entry calls f(path, offset, host bytes, bytes_read)
after a successful read (offset from byte_offset or position - bytes_read). player_character.cpp: Install() (from
WwofApp::OnPostSetup) sets the filter for arana / cathy; the guest hook is gone. Needs tools\build_sdk.bat.

### Arana and Cathy via player_spider's unit (18 Dec 18:15; written, not built)

index.bdb (1,300,546 bytes, string table first) has player_sloan / beings_player_sloan but no player_arana or
beings_player_arana; it has beings_spiderGirl, beings_khaty and their textures (spiderGirl uses spider02_*). The
game's one data-read path: sub_829D83C8 (file obj r3, handle @40; buffer r4, size r5, offset r6) -> NtReadFile
(thunk 0x82BFF50C, ordinal 0xF0); the other two NtReadFile callers read 1 KB at 2048 (volume checks).
player_character.cpp now hooks it: for arana / cathy the chooser returns player_spider and, after a quick.bundle read,
player_spider's `<model file="beings_player_spider"/>` becomes beings_spiderGirl / beings_khaty (space-padded;
checked on the real file: same length, parses). Logs "player_spider's unit loads <object>". Launcher: Cathy added.

### Spider (Arana) cause found (18 Dec 18:04): player_arana isn't in the unit database

The lookup guard (built twice; the first version's address check skipped every lookup and broke the level) named the
miss: 'player_arana' (id 003402BB: a fresh id, where database names have small ones like 0x196BF) isn't in the table
at [world+1300]+44 that World's unit calls (Lua binding sub_824C9D90) look up; the spawn then crashed (write 0x1F8 in
sub_82496B18 from sub_824C9F40). The units come from compiled\x360\index.bdb (1.3 MB in quick.bundle), which has
no entry for player_arana. Guard removed again (src/unit_lookup_guard.cpp, 8691b1e and before, in git history).
Next: read index.bdb (user extracting it) for player_sloan / player_arana / beings_player_arana / spiderGirl entries.

### Play as results (18 Dec 17:44, user) and the lookup guard (written, not built)

**Sloan works.** Spider's henchman (player_spider, model `spider`: the game's cheat16 "Spider" skin) is a male
henchman (user), not Arana; relabelled. **Spider (Arana) (player_arana, model spiderGirl) crashed loading the level:**
read of 0x128 in sub_824B8200 after the lookup sub_824B7BB8 returned null; chain Lua binding sub_824C9D90 (arg 2 a name
string -> id, member call) -> sub_824B9730 (lookup in [self+1300]+44) -> 824B8200. player_arana.xml differs from
player_sloan.xml only by lacking `<extension name="face" class="ActorFace"/>` (Player.lua checks face() before use);
the beings_player_* objects and the models' part names match. src/unit_lookup_guard.cpp: the binding remembers its
name argument; sub_824B9730 runs the lookup first and skips the call when it finds nothing ("unit lookup: '<name>'
isn't on this unit ... skipped"). Next: build, run Arana, read the logged name.
tools/bundle_extract.py: BNDL v2, u32 header+table size, table tree (01 01 dir, 02 u64 offset u32 size 01 name,
03 end), absolute offsets. 26,536 files in quick.bundle.

### Installer rebuild bug (18 Dec 17:40): copied sources kept old timestamps

setup_project used shutil.copy2: a source changed since the last build but saved before it (skip_intro.cpp, 17:11, vs
its object from the 17:13 build) looked up to date to ninja, so wwof.exe kept the old hook and player_character /
combat_music were never called (no "player_character: '...'" line). Now: unchanged files skipped (filecmp), changed
ones copied with shutil.copyfile (fresh mtime). Also check the other ports' installers (007, Bourne, Blood Stone) for
the same copy2. Payload also needs installer\build_installer.bat before a launcher reinstall from the repo.
Play as labels: "Spider (boss model)" = player_arana (spiderGirl), "Spider (game's skin)" = player_spider (spider);
same character (user). player_character.cpp now matches the chooser by constants in any script and logs the setting.

### Unused characters: --player_character (18 Dec 17:xx; first builds didn't include the hook call, see above)

tools/bundle_scan.py (user ran it on the PC; quick.bundle starts "BNDL", version 2, a 0x110988-byte name tree: 01 01
dir-name, 02 <u64 offset> <u32 size> 01 file-name, 03 end of dir) found **complete, unused player units in
quick.bundle**: `player_sloan` (beings_player_sloan) and `player_arana` (Arana, the Spider boss; beings_player_arana),
unit XML in plain text, identical in setup to player_russian etc. (player_machine, PlayerData/Damage/Suit, Wesley's
sounds and weapon bones). Models sloan.diesel, spider.diesel (a male Spider), spiderGirl.diesel, khaty.diesel are all in
quick.bundle. **No player unit for Cathy (khaty)**: only the NPC (beings_khaty, CH_Khaty, khaty anims). Adding her
needs a new unit (e.g. intercept the bundle read of an unused unit's XML and point its model at beings_khaty), not done.
src/player_character.cpp: in managers\ScriptElements.lua's get_character_unit_name (main/1; constants play_with_wesley
+ wesleyKillerBody), instructions 0-1 become LOADK r2 K[slot]; RETURN r2 2, slot = the 'player_swatleaderFEAR'
constant, repointed at a TString made with SystemHeapAlloc (tt 4, marked 0x20 FIXEDBIT, Lua hash, length, chars; not
in the string table). Values sloan / arana / spider. Launcher: Cheats > Play as > Character (Game's choice, Sloan,
Araña, Spider; dropdown), 5 languages; docs/SWITCHES.md. Test: log line "player_character: every level spawns
player_sloan"; check death, close combat, cutscenes.

### Unused character skins (Sloan, Cathy, Spider; 18 Dec, player request via user; research, superseded above)

Request: add the allegedly cancelled DLC skins as new character entries (a 2013 PC mod, ModDB "Wanted Model
Replacement", swapped them over existing player models with the GRAW bundle extractor; it crashed on player death).
Found in the level scripts (09_CHU_D LinearFile):
- The player unit is chosen in ScriptElements main/1 (line 92): play_with_wesley -> wesleyKillerBody, swatleader ->
  player_swatleader, swatleaderFEAR (always false) -> player_swatleaderFEAR, russian, brummel, immortal, **spider ->
  player_spider**, janice, pekwarski -> player_bodyguard, fastkiller, assassin -> wesleyKillerSuit, cross; else by the
  level's suit (SUIT / CrossKillerSuit / WesleyKillerSuit / Cross), default 'player'.
- CheatsManager play_with_* read cheatNN (cross 06, assassin 07, wesley 12, swatleader 13, russian 14, brummel 15,
  spider 16, immortal 17, pekwarski 18/23, fastkiller 19, janice 21). MainMenuManager's select-character list:
  menu_select_character_01..12 for cheat06,07,12,13,14,15,16(->_09),17(->_08),18,19,21,22,23.
- NPC units: AiData lists 'sloan', 'spider', 'spiderGirl' (and sloan_anim); KillerSounds / KillerDamage special-case
  spiderGirl and sloan. **No 'cathy' anywhere in the scripts.** No player_sloan / player_cathy unit name.
Next: list the units in quick.bundle / stream.bundle on the PC (Sloan / Cathy / Spider models and whether player_spider
already uses the unused Spider model); then either a new player unit per skin (bundle or unit-loader redirect) or a
model swap at load time, plus an entry (launcher Character choice, or the select-character list).

### Auto input includes the keyboard and mouse (18 Dec, user, for 0.1.5; launcher only, not run)

game_cvars: kbm = device in (Auto, Keyboard and mouse): Auto now sets mnk_mode / mnk_mouse and the mouse settings
(sensitivity, invert, curve sensitivity); pad_prompts stays auto (prompts follow the last input). Safe with a pad: the
SDK's shared_pads (default on) merges every device, the keyboard included, into player 1 (SharedAssignment). Controls
tab: Auto shows the controller group (with gyro) and the keyboard-and-mouse group; Keyboard and mouse only the latter;
Xbox / PlayStation only the controller group. Descriptions updated (5 languages).

### Combat music off (18 Dec, a player's request via the user; written, not built)

"An annoying combat track plays during every combat encounter; can't disable it without muting music." Each level
plays one song (ScriptElements ScriptPlayMusic: managers.music2:play_nice(song), set_mode "navigation_calm") with modes
navigation_calm / navigation / battle; PlayerMusic:update (PlayerMusic.luc main/16) picks once a second: battle while
enemies are in combat, navigation while enemies near are distracted, else navigation_calm. src/combat_music.cpp,
--combat_music (default true): false changes that function's LOADK 'battle' to load 'navigation' (in the loaded
function tree, skip_intro.cpp's post-undump hook; found by the constants battle / navigation / set_mode in the script
named PlayerMusic). Logs "combat_music: off". PlayerMusic's older change_state / _combat_music ("action") isn't called.
Launcher Audio > Mix "Combat music" (Disabled | Enabled, on), 5 languages. For 0.1.5 (0.1.4 published 14 Dec 21:30).

### Cheat codes as switches (14 Dec 20:37, user: "turn the cheat codes into toggle switches?"; investigating)

The game's "Gameplay Enhancements" (strings che_cheat01..22 in local/<lang>/strings/mnm_mainmenu.xml): 02 Health
Improvement, 03 Super Weapons, 04 Unlimited Ammo, 05 Unlimited Adrenaline, 08 One Shot One Kill (pause menu
cheats_menu_pause, type "cheats_pause"), 09 Headshot mode, 10 Close Combat Mode, 20 Time Attack (game modes: Start New
Game > select_game_mode, time_attack_menu), 11 Cinematic Mode (Options, property cinematic_mode), 06/12-19/21/22 play
as Cross, Wesley, SWAT Leader, Russian, Brummel, Original Spider, Immortal, Airplane Bodyguard, Nightmare, Janice,
SWAT; 07 special suit; 01 "Use 01000100 in DVD". Entered on mnm_secret_codes (node cheats_menu, type "cheats": eight
0/1 digits). managers.cheats (is_unlocked 'cheatNN', new_cheat, any_*_cheat_unlocked, cheat_11_unlocked, time_attack)
is Lua in quick.bundle (not in the boot data or the xex). Using enhancements disables achievements (the game's warning
mnm_warning_cheat_mode_question). Codes (user, from guides; some guides disagree): 01101111 Unlimited Ammo, 01101101
Unlimited Adrenaline, 01001100 Health Improvement, 01001111 Super Weapons, 01110010 One Shot One Kill, 01100001
Special Suit, 01110100 Cinematic Mode, 01100101 Close Combat, 01100111 Headshot, 01010111 Airplane Bodyguard, 01010100
Cross, 01000100 Janice, 01000011 Wesley.
**Found without a run (20:50): the level LinearFiles hold the game's scripts.** tools/unpack_linearfile.py unpacks a
LinearFile pair (des: count, then name length, name, NUL, size, offset; segs: count, 0x10000, (offset, size) zlib
blocks; little-endian). 09_CHU_D (45 MB, the smallest) has compiled\x360\data\lib\managers\CheatsManager.luc,
RewardManager.luc, data\settings\cheats.xmb, CoreDOFManager.luc, Hud*.luc. cheats.xmb: cheat01-12, 21, 23 have codes
(01000100 D dvd, 02 L 01001100 pause, 03 O 01001111 pause, 04 o 01101111 pause, 05 m 01101101 pause, 06 T 01010100 start
characters, 07 a 01100001 start, 08 r 01110010 pause, 09 g 01100111 gamemode, 10 e 01100101 gamemode, 11 t 01110100
options, 12 C 01000011 start, 21 F 01000100 start, 23 W 01010111 start characters); 13-20 have none (rewards). pause
ones block achievements. CheatsManager methods: unlock(id), **unlock_all()** (every cheat:unlock(false), then
managers.save:save_profile_delayed(): the unlocks live in the profile), set_active(id, on, ?), switch(id, ?),
is_unlocked, play_with_* / life_x3 / super_weapons / unlimited_ammo / unlimited_adrenaline / one_shot_one_kill /
headshot / close_combat / time_attack; a cheat's set_active calls the manager's function named by its id and
add_blocker / remove_blocker (achievements), and keeps Global.cheats[id].active.
**Built (user picked 2, per-enhancement switches; 20:52; written, not built): src/cheats.cpp**, from the luaU_undump
hook: with --cheat_health_improvement / _super_weapons / _unlimited_ammo / _unlimited_adrenaline / _one_shot_one_kill,
the matching CheatsManager query method (life_x3 cheat02, super_weapons cheat03, unlimited_ammo cheat04,
unlimited_adrenaline cheat05, one_shot_one_kill cheat08; all `return self:get_cheat(K1):is_active()`, the same 5 words
0x0040004b 0x000040c1 0x0180805c 0x00c0804b 0x0100005d, told apart by the "cheatNN" constant within 96 bytes after)
starts LOADBOOL 1 1 0 (0x00800042), RETURN 1 2 0 (0x0100005e); with any on, any_blocker (achievements) and has_cheated
(GETTABLE '_cheated') return true too. Checked on the real CheatsManager.luc (patched copy disassembles as intended;
only those functions change). Callers: PlayerDamage (life_x3), ScriptElements (super_weapons: the level's start
weapons), PlayerWeapon / PlayerInQM (unlimited_ammo), PlayerAdrenaline, BaseBulletWeapon (one_shot_one_kill).
**WORKS (user 21:09, wwof_290.log: "Unlimited Ammo on (cheat04)", 9 cheat queries found, achievements disabled; motion blur off reached Setup.lua). In 0.1.4.** **Tests 20:57 / 21:01: no effect.** The ZIO holds only the first ~8 KB block when luaU_undump starts (the dump of
CheatsManager.luc was 8012 bytes of 40166: the reader refills it in luaZ_read 0x82694650 / luaZ_fill 0x82694538), so
the methods were never in the buffer. Fixed (21:10): the patches now run after luaU_undump returns, on the loaded
function tree (src/lua_proto.h: Proto k @8, code @12, p @16, source @32, sizek @40, sizecode @44, sizep @52, 76 bytes;
confirmed by luaF_newproto at 0x826a4868-0x826a4904), each method found by its opcodes and its constants ('get_cheat',
'cheatNN', 'is_active'; '_blockers'; '_cheated'). **This also means motion blur off never reached Setup.lua** (its call
is at byte ~8678; only MenuSetup.lua's was changed): moved to the same post-load patch. Cinematic Mode is an Options profile setting (cinematic_mode, OptionsManager), not done. Launcher Settings > Cheats
(CHEATS: five switches, off; remark about achievements), 5 languages. Logs "cheats: <name> on (cheatNN)", "cheats: N
enhancement(s) forced on; achievements disabled while they are". In the 0.1.4 notes.
**Unlock all (user 21:16, "add these too") - WORKS (user 21:19): --cheat_unlock_all** patches the Cheat class's
is_unlocked (main/84: GETTABLE '_unlocked'; RETURN) to return true; everything else asks through it (any_*_unlocked
iterate with is_unlocked, CheatsManager:is_unlocked, cheat_11_unlocked); only save and debug_print read _unlocked
directly. Not saved to the profile. Launcher Cheats tab: Unlocks > "Unlock all enhancements", then "Always on" with the
five. In the 0.1.4 notes. Level / difficulty unlocks are rewards (RewardManager: reward:activated() main/32 is
`return self._activated`, but the manager reads reward._activated directly in is_level_unlocked etc.; reset main/28
sets it false; a second switch would set it at reset/load): not done.
The dump diagnostic (still in) isn't needed for this. **Step 1 (written, not built): src/script_dump.cpp, --dump_scripts=cheat** saves each Lua chunk containing the text
(luaU_undump and luaY_parser hooks) to script_dump\ beside wwof.exe, logs "script dump: NAME ... saved to PATH".
Next: read CheatManager (how a code unlocks, where the unlocks are kept: profile / save), then either an "Unlock all
codes" launcher switch (the game's own menus toggle them) or per-enhancement launcher switches.

### Release 0.1.4 (14 Dec 20:32, user: "release as 0.1.4")

VERSION, GAME_VERSION and CMake WWOF_RELEASE 0.1.4 (installs rebuild), SDK bundle wwof10 (OWN_PATCHES wf45: SDK
patches 0043 pad gyro, 0044 presence contexts). Notes docs/releases/0.1.4.md. Gyro confirmed; Discord, 16:10, the
death menu (QUIT, background), aiming zoom, curve sensitivity and the new launcher layout not yet seen by the user.
Tag push is the user's (the cloud can't push tags): `git tag v0.1.4 origin/main`, `git push origin v0.1.4`. The
workflow builds the wwof10 bundle itself if it isn't on the "sdk" release (an hour or more), or the user uploads his:
`gh release upload sdk installer\payload\sdk\rexglue-sdk-0.10.1-wwof10-win-amd64.zip`.

### Discord activity, 16:10, control maps (14 Dec, user picked from "what other features"; written, not built)

- **Discord**: src/discord_presence.cpp/.h (Bourne's, from 007's), src/discord_strings.h made by
  tools/make_discord_strings.py from the decrypted default.xex image (the intl disc: en/de/fr/es/it). Wanted's XLAST:
  presence modes (X_CONTEXT_PRESENCE 0x8001) 0 Idle, 1 Main menu, 2 Paused, 3 Single player, 4 "Single player act"
  ({c2} {c1}); context 1 CURRENT_ACT (0-8 Acts 1-9, 9-11 Tutorials A-C), context 2 CURRENT_MODE (Normal, Tutorial,
  Time Attack, Close Combat, Headshot). Shown: details = the act, state = the mode (paused: "Game is paused."); else
  the mode's text ("Navigating the main menu."). SDK patch **0044-presence-contexts.patch** (Bourne's 0026, context
  regenerated for WWOF's xgi_app.h which has the netplay include): presence::Contexts. **OWN_PATCHES wf45** (bundle
  still wwof10, unreleased). Started from WwofApp::OnPostSetup. --discord_app_id default **1581953394128592898** (the user's
  Discord application "Wanted Weapons of Fate Recomp", 14 Dec 19:40), Rich Presence art asset "logo" (made 14 Dec from
  tools/art/wanted_recomp.png, sent to the user, not in the repo). Launcher
  Game setup > Game "Discord activity" (discord_presence, on). Not yet confirmed that the game calls XUserSetContext
  (log "discord: <act> / <mode>").
- **16:10** (Bourne's): SIXTEEN_TEN 1280x800 Steam Deck / 1920x1200 / 2560x1600 (experimental), RATIOS 16:9 | 16:10 |
  21:9, RATIO_RESOLUTIONS, ratio_of, is_ultrawide covers both; --aspect_ratio 1.6 -> a 1152 x 720 picture
  (ultrawide.cpp clamps 960..3200), fov.cpp's k = 0.9 narrows the view keeping its height, lighting width 1040. Render
  resolutions 720p / 800p (or 1200p, 1600p: the screen's) / 1080p / 1440p. Untested in game (menus, HUD, videos).
- **Control maps** tab (007's): PAD_MAP (Xbox / PlayStation / action, from src/kbm_binds.cpp's StrategyWiki layout:
  A cover, B melee, X reload, Y acrobatic move / human shield, RB curve, LB switch weapon, Back objectives) and
  KBM_MAP (kbm_binds.cpp's keys). The old KBM_KEYS remark (Space "jumps", E "takes cover", Q/F "picks up") disagreed
  with kbm_binds.cpp and is gone from the page; check the maps in game. "Control maps" translated as its own word (007's
  translation was the same as "Controls").

### Gyro aiming from 007 (14 Dec, user: "add gyro aiming from qos") - WORKS (user 20:31, DualSense, wwof_287.log: "has a gyro (on, for gyro aiming)", "turned 47.8 degrees left...")

SDK patch **0043-pad-gyro.patch** = 007's 0048 (applies cleanly on WWOF's tree after 0042): --pad_gyro turns on
SDL3's gyro sensor on pads that have one, integrated in the event watch into degrees; rex::input::ConsumeGyroDelta /
GyroAvailable / GyroLeftTrigger (pad_style.h). **OWN_PATCHES wf44, SDK_BUNDLE wwof10** (SDK rebuild:
tools\build_native.bat). Game: src/mouse_look.cpp, cvars --gyro_aim 0/1/2 (2 = while the left trigger is held),
--gyro_sensitivity (1 = the view turns as far as the pad), --gyro_invert. The camera controller hook (sub_82227CA8)
now also runs without keyboard and mouse when gyro_aim is on: once a frame TakeGyro() turns the pad's degrees into
radians added to +0x3C (yaw, left positive) / +0x40 (tilt, down positive) beside the mouse's turn, on controllers with
rotation_speed / tilt_speed set; dropped while no camera runs (stale); left out of the mouse's "did the turn take"
measure. Not covered: the turret (only the stick aims it), and no zoom scaling while aiming (1:1 in degrees whatever the
aiming zoom). Logs "gyro aim: always / while aiming", "a controller with a gyro is connected", "turned X degrees left,
Y up in the last second" (3). Launcher (007's): Controls > Controller > Gyro aiming block (gyro_enabled, gyro_ads "Only
while aiming", gyro_sensitivity 50-300 %, gyro_invert; the last three only while it's on); hidden for Xbox controller,
heading "Gyro aiming (PS only)" under Auto; game_cvars: pad_gyro + gyro_aim only with Auto / PlayStation controller.
Syntax-checked (mouse_look.cpp against the patched SDK headers); launcher tested on the stand-in Tk. Test: build_native,
cmake --build, PlayStation pad, look for the log lines; Steam Input may hold the gyro.

### Launcher: 007's sidebar layout, WWOF's colours (14 Dec, user: "copy the new launcher design from qos while keeping the existing colour theme")

Ported from 007's a7d6514 / a42825e (13-14 Dec; Bourne did the same in 49209ac): installer/wwof_launcher.py's UI
section rewritten. Sidebar (WANTED in gold, WEAPONS OF FATE, PC PORT badge; Play, Settings, Saves, Achievements,
Credits; version box with Check for updates / the update notice), the page on the PANEL card, footer (status dot +
"Ready to play" / "Reinstall needed" / update available, last save, gold Play pill). Play page: Last save card, update
card, Quick settings (Display mode, Output and Render resolution, Frame rate, Input device; they share the Settings
variables) and a line with the game's graphics card + VRAM (game_gpu, _GPU_DETAILS from vulkan_gpus), Game folder,
build. Settings: heading, sub-tabs Game setup / Display / Graphics / Audio / Controls (underlined, search counts),
search box, Saved mark, Reset tab; one column of rows with descriptions always shown; Segmented (<= 5 choices, <= 32
chars) else Dropdown; on/off = Disabled | Enabled segments; sliders. Autosave 0.5 s after a change (no Save settings /
Quit / Defaults; closing saves a pending change). Output / render resolution follow the screen ratio through
set_labels (_set_combo_values, Bourne's). Launcher language and Close launcher moved to Game setup > Launcher; the
default keys are a Keys section under Keyboard and mouse. Colours: wwof_installer's (BG, PANEL, ACCENT gold...) plus
EDGE_HOVER, TRACK_OFF, ODD_ROW, READY in the launcher. Window 1000x780 for the settings, 980x730 for the installer
(its art is 980 wide; Launcher._size). The poster header / ground bar remain only in the installer. 25 new strings
(TEXT.update at the end of launcher_text.py, from 007 / Bourne + 2 new). Tested against a stand-in Tk (/tmp/stk, not in
the repo): every page and tab in en/de/fr/es/it, search, ratio switch, input device groups, update, reset, autosave;
not yet seen on screen.

### Launcher: "Game setup" tab, Skip intro moved (12 Dec, user)
- First tab renamed "Game files" -> "Game setup" (translations added; a saved "tab": "Game files" is harmless).
- Skip intro videos moved from Display > Start-up to Game setup > Game, under Shader cache (007's place); Display ends
  (Achievement pop-ups moved there too, after Skip intro; Display > Overlays now has only the FPS counter.)
- V-sync: Disabled | Enabled selector, default Disabled (was a switch, default on). Saved "on" / "off"; an old
  true / false resets to Disabled once.
- Skip intro videos and Achievement pop-ups: Disabled | Enabled selectors too (OFF_ON; hide_achievements "on" =
  pop-ups Disabled). Old true / false values carried over by load_settings.
  at Frame rate. (Window 800 tall briefly, then 730: user.)

### Curve sensitivity, motion blur, translations (12 Dec, user picked from "what other features"; commit 1879bdd)
- **Curve sensitivity (%)**, Input tab, keyboard-and-mouse group only (hidden for controllers): writes `mouse_curve_range` =
  round(400*100/%) (25-300%; 100% = 400, the old fixed value). Controller devices always write 400.
- **Motion blur** (`--motion_blur`, default on), Graphics tab toggle. `src/skip_intro.cpp` `PatchMotionBlur` (in the
  `luaU_undump` hook) swaps the CALL of `Application:set_post_processor_effect("motion_blur_apply","default")` for
  MOVE 1 1 (0x00800040) in Setup.lua (main pc 359) and MenuSetup.lua (pc 238), matched by the exact 5 words before it
  (instructions aren't 4-byte aligned in the files: scan byte by byte). Log: "motion_blur: off". Takes effect when a
  level's setup script runs. NOT TESTED in game yet.
- **Depth of field: not possible yet.** `CoreDOFManager` is in `quick.bundle`, which isn't unpacked. Unpack it first.
- **Translations**: 47 newer launcher strings got de/fr/es/it (`TEXT.update` at the end of `launcher_text.py`; 10 taken
  from 007/Bourne, rest written here). Bourne's tuples have a 5th (Russian) entry: take the first 4.
- To test: `cmake --build` only (no SDK change). Launch with motion blur off and look for "motion_blur: off".

### Garbage behind menus / videos, QUIT on the death menu (12 Dec 14:00-14:09, user)

1. Attract-mode video (attract_mode.bik, plays when the title idles) sometimes garbage (grey blocks, dashed rows,
   black bars; same look as act 7's at 21:9, so not ultrawide). Asked for a `--bink_trace=true` run (bink lines).
2. Death menu (LOAD LAST CHECKPOINT) background garbage (screenshot 14:09). Theory: the background is a resolve of
   the last frame, drawn for many frames; SDK 0041's commit reports reach MemorySync's OnInvalidated as CPU-written
   ranges and drop a resolve image older than RESOLVE_KEEP_FRAMES (0309 only covered the exact writes). New native
   **0311-commit-keeps-resolve.patch**: MemorySync keeps a second list of non-commit ranges (cpu_invalidated_,
   TakeCpuInvalidated after TakeInvalidated); Renderer drops resolve images only on those. BOTS_GFX_COMMIT_DROPS_RESOLVE=1
   = old behaviour. Logs "resolve image X (WxH) dropped, resolved N frames ago: ..." (first 16 older than keep frames)
   and "kept: only a memory commit reached it" (first 8). All native patches apply in order on a clean 67aacb28;
   memory_sync.cpp / renderer.cpp syntax-checked against the SDK headers. **SDK_BUNDLE wwof9.**
3. QUIT GAME (HOLD) showed on the death menu: its node name isn't the string "death_menu" either. menu_quit's Lua now
   reads a name through :s() (Idstring) when it isn't a string (start_menu / first_start_menu = title) and logs each new
   node's name ("wwof: menu node name ... text ... fields ...", first 8) to find what tells death_menu apart if :s()
   isn't there. Lua parses (checked with liblua 5.4 in the cloud). 14:31: crashed ("attempt to call method 's'": pcall is the
   non-catching fallback); fixed (look up s first, type fallback via tostring). 14:36 log: the "_name" is the node's
   parameter table (keys type, open_callback, snake_offset, deactivate_callback, selection_text,
   main_string_rotation (50 on the second node), video, rotation), and holding B on that node (the death menu) quit
   the game. menues.xmb: first_start_menu / start_menu have profile_info="true", death_menu (back_allowed="false",
   main_string_rotation="50") hasn't. Title now = back not allowed and params.profile_info == true/"true"; the log line
   prints profile_info.
   **13 Dec: that lost the title's QUIT** (the parameter table has no profile_info). Now: back not allowed and no
   main_string_rotation in the table (only death_menu has it of the three no-back nodes); profile_info true still = title.
   16:34 log: every node has the key (title: empty), so only a non-empty value (death: 50) means the death menu.

### Aiming zoom (12 Dec 10:38, user): `--aim_zoom` in `src/fov.cpp` (default 1.0)

Assumption (to confirm in the log): the game zooms by narrowing the camera angle below 45 deg (the camera default and
the gameplay camera's angle in the 11 Dec log). Zoom z = tan(22.5) / tan(angle/2) becomes z^aim_zoom (0 none, 0.5,
0.75, 1 game, 1.25, 1.5), then fov_scale / ultrawide as before; angles >= 45 untouched. Diagnostic: first 30 zoomed
angles "fov: aiming zoom X deg -> Y deg". If the log shows no zoomed angles while aiming, the game zooms another way
(camera distance) and this does nothing. Launcher: Display > Picture > "Aiming zoom" None / 50% / 75% / Original /
125% / 150%. Not built yet.

### Release 0.1.3 (11 Dec 20:57, user: "good for a release")

VERSION, GAME_VERSION and CMake WWOF_RELEASE 0.1.3 (game changes: skip_intro, fov, full_res_lighting, ultrawide,
audio options; installs rebuild), SDK bundle wwof8 (OWN_PATCHES wf43: SDK patch 0042). Notes docs/releases/0.1.3.md.
Tag push is the user's (the cloud can't push tags: 403): `git tag v0.1.3 origin/main`, `git push origin v0.1.3`.
Open: act 7 garbage seen at 21:9 (not yet compared at 16:9); issue #3 (airplane level lines).

### Bug in released 0.1.2: "wwof.exe isn't the game this install built" after any install (user 11 Dec 20:38)

remember_install recorded "version": VERSION (the launcher's, 0.1.2) while wwof.exe's marker is WWOF_RELEASE =
GAME_VERSION (0.1.1), so exe_mismatch fired after every (re)install with the 0.1.2 launcher. Fixed: the install
records GAME_VERSION, and exe_mismatch treats a recorded version newer than GAME_VERSION as GAME_VERSION (installs
already recorded as 0.1.2 stop nagging with the new launcher). Ships with 0.1.3; 0.1.2 users who reinstalled see the
banner until then (harmless: the game is right).

### Audio options from 007 (11 Dec 20:14, user): speaker setup, dialogue boost, mute in the background

`src/audio_options.cpp/.h` copied from 007 (namespace wwof::audio): --speakers auto/stereo/headphones (stereo fold
weights via rex/audio/downmix.h SetStereoFold; stereo on a surround device needs the SDK's `audio_stereo_output`, new
SDK patch **0042-audio-stereo-output.patch** = 007's 0038), --dialogue_boost (centre kept, rest quieter; 5.1 through
SetSurroundMix + output gain), --background_mute (default on; audio_mute while the window lacks focus). Setup() from
WwofApp::OnPreSetup, FocusChanged from OnWindowFocusChanged. **OWN_PATCHES wf43, SDK_BUNDLE wwof8** (SDK rebuild:
tools\build_sdk.bat). Launcher Audio tab as 007's: Output (Speaker setup, Audio buffer) | Mix (Dialogue boost, Mute in
the background); 007's translations appended to launcher_text.py. Syntax-checked; not built.

### Ultrawide, experimental (11 Dec 19:00-19:10, user): `src/ultrawide.cpp`, `--aspect_ratio` (0 = 16:9)

Test 1 (user 19:06): `--video_mode_width=1680 --video_mode_height=720` windowed 1680x720 = everything stretched: the
game ignores the video mode. Found: Application's start-up (around 0x822A8E08) makes a 32-byte render settings object
(vtable 0x82021D00, at Application+724), refresh +12 = 60, resolution +24/+28 = 1280.0f / 720.0f (the image's only
1280.0f / 720.0f constants, 0x820294A0 / 0x8202949C, stored at 0x822A8E80), hands it to the device (sub_82730BF0
takes BackBufferWidth/Height = int(vtable[0] sub_822AFA50 ->res)) and copies it to Application+52/+56
(Application:screen_resolution, sub_822AC570; the render setup's screen size, so the lighting min() too). In between it
constructs the viewport (sub_822A20A0 at 0x822A8EA8 or sub_82295AD8 at 0x822A8ECC; 822A20A0 calls 82295AD8 first and
only saves r28-r31). Hook sub_82295AD8 (first 2 calls only): r28 = Application, check [r28+724] vtable + 1280/720,
set width = round(720 * aspect / 8) * 8. Next test: `--aspect_ratio=2.3333` with video mode + window 1680x720. **Test 2 (user 19:14):** HUD and menus spread to the
edges (PAUSE top right, SELECT/BACK bottom right), the splash/cutscene video stays 16:9 in the middle with "Press X to
skip" out at the left, but the world is stretched (cameras keep aspect +388 = 16:9; the 3D image is 1120x640 stretched
to 1680x720), and act 7's cutscene / pause background is garbage (to compare without --aspect_ratio). Fix 2: fov.cpp
also sets the camera aspect to width/720 while the projection and frustum are built, with Hor+ (tan(h/2) x
picture/aspect; only cameras with aspect 1.2-2.0), and frame_rate.cpp scales max_lighting_resolution_width by
width/1280 (1120 -> 1470 at 1680; 19 x 20 x 4 = 1520 EDRAM tiles). ultrawide.cpp exports WwofPictureWidth(). **Test 3 (user 19:29-20:04):** proportions right after fix 2 (no log needed), but a
strip down the right edge unlit / different: the lighting width 1470 isn't whole 80-pixel EDRAM tiles (1120 = 14
tiles), the last 30 px went unlit. Fix 3: lighting width rounded to the nearest 80 (1680 -> 1440, 1720/1728 -> 1520),
full_res_lighting with ultrawide gives the picture's whole tiles (1680; 1720/1728 -> 1680). **Log (20:02, build before fix 3):** cameras 42742C80 (45 deg, aspect 4/3, width
multiplier 1.0) and 42743C80 (gameplay: 45 deg, aspect 4/3, multiplier 4/3; picture shape = aspect x multiplier =
16:9). Fix 2 grew tan and aspect by picture/aspect (1.75), ignoring the multiplier: the gameplay view came out a third
too wide (squeezed). Fix 4: k = picture / (aspect x multiplier) (1.3125), tan and aspect both x k: vertical scale
unchanged, shape 2.3333 (checked numerically). **User 20:08: "much better".** Launcher (20:10, from Bourne): Display > Window >
"Screen ratio" 16:9 | 21:9 above Output resolution; 21:9 offers 2560x1080 / 3440x1440 / 3840x1600 (ULTRAWIDE, labels
the sizes), render resolutions of the picture's shape (render_scales: 720 / 1080 / 1440 lines + the screen's exact
height, labels "UW 720p".., BOTS_GFX_RENDER_SCALE = height/720 + 1e-6); game_cvars: aspect_ratio = output w/h,
video_mode = output size, no --resolution preset for ultrawide. _choice rows remember (box, row, values) and
_choice_selector rebuilds a selector when the ratio / output changes (_display_changed: the other ratio's output ->
1440p <-> 3440x1440); _buttons now drops its var trace when destroyed. Act 7 garbage: still to compare with 16:9. Then
(Bourne's list): EDRAM fit (G-buffer at 1680: 21 x 23 x 4 = 1932 of 2048 tiles with full-res lighting), camera aspect
(+388) and Hor+ FOV, HUD / menus, videos 16:9, launcher ratio + outputs from Bourne.

### Full-resolution lighting (11 Dec 18:48, user): `--full_res_lighting` in `src/frame_rate.cpp` (default off)

dieselx.cfg `max_lighting_resolution_width/height` (1120x640) are read through the same config integer getter
sub_82550208 the frame-rate code hooks (0x8229C258 / 0x8229C2FC, default argument = the screen size from the render
setup's r5 vector); the game uses min(cfg, screen) per axis (0x8229C334-0x8229C36C) and sets a flag when both equal
the screen (0x8229C3C0..). With the switch the hook returns the default (screen, 1280x720). EDRAM check: G-buffer = 3
colour RTs + D24S8, 2 predicated tiles; at 1280x360 per tile each surface is 16 x 23 = 368 tiles, 4 = 1472 of 2048:
fits. Larger than the screen isn't possible this way (clamped to the screen; render scale supersamples on top).
Launcher: Graphics > Picture > "Full-resolution lighting". **Not built or seen yet**: check the scene, the lighting
tile edges (the 40-pixel depth-tile halves and 0040's vPos logic were measured at 1120 wide), the luminance chain, and
the cost.

### Field of view (11 Dec 18:45, user): `src/fov.cpp`, `--fov_scale` (default 1.0)

The camera (Diesel; Lua methods set_fov / fov / aspect_ratio / width_multiplier / near_range / far_range bound at
0x825F4300...) keeps its angle in radians at +372 (set_fov sub_825F8B20 stores deg * pi/180; default 45 deg), near
+380, far +384, aspect +388 (4/3 default), width multiplier +392. The only readers: sub_825B4A28 (projection: t =
tan(fov/2), m00 = 1/(width_mult * t), m11 = aspect/t, so the angle is **horizontal**) and sub_825B4AD0 (frustum for
culling), both called from the camera update at 0x825D7324 / 0x825D732C. Both hooked: the angle times fov_scale while
they run, put back after (Lua's fov getter sees the game's value; aiming zoom and cutscenes keep their proportions),
capped at 150 deg. Launcher: Display > Picture > "Field of view" Original / +10..+40% (setting "fov" = "1.0".."1.4").
Not built yet (syntax-checked against the SDK headers in the cloud). Ultrawide not covered: the game renders a 16:9
1280x720 target, so a 21:9 picture would also need the render target and aspect changed.

### Skip intro videos (11 Dec 17:21, user asked if possible): `src/skip_intro.cpp`, `--skip_intro` (default off)

The start-up logos are played by boot-bundle Lua `data\lib\setups\loading\BootupEnvironment.luc` (main chunk:
`intro_list = {UniversalLogo_1280_720, WBIELogo_1280_720, TopcowLogo_1280_720, grin_logo, legal_screen}.bik`; update()
plays them from data/movies/, A/START skips each after 0.5 s, the last waits for NewLoadingEnvironment "load_done" and
sets "intro_finished"; an empty list would hang, update only finishes from a playing video). Hook on luaU_undump
sub_826AC888 (r4 ZIO {n, p}): when the chunk contains "BootupEnvironment.lua" and the exact words of main 18-24
(NEWTABLE 0 5 0, LOADK 1-5 K10-K14, SETLIST 0 5 1), patch in place: LOADK 1 K14 (legal_screen) and SETLIST 0 1 1, so
the list is {legal_screen.bik}. Patch checked on the real .luc in the cloud (disassembles as intended). Launcher:
Display > Start-up > "Skip intro videos" -> skip_intro. **Not built yet**; a game change, so a release needs
GAME_VERSION / WWOF_RELEASE 0.1.3 (installs rebuild).

### Release 0.1.2 (7 Dec 18:24, user): launcher only

VERSION 0.1.2; GAME_VERSION and CMake WWOF_RELEASE stay 0.1.1 (no game, SDK or renderer change since v0.1.1 at
528b91a, so installs don't rebuild). Notes in docs/releases/0.1.2.md (the workflow's name for them; 0.1.1's were
v0.1.1.md). Tag v0.1.2 pushed from the cloud: the workflow makes the draft; the user publishes it.

### Launcher: fullscreen mode, screen, graphics card (7 Dec 17:56)

Display > Window: **Display mode** Fullscreen / Borderless / Windowed (one selector since 18:01, user; was a
Fullscreen switch + Borderless / Exclusive): Fullscreen = SDK `fullscreen_exclusive` (SDL switches the display to the
closest mode to the `resolution` preset, i.e. the output resolution), Borderless = the old fullscreen (default),
Windowed = fullscreen off. Old settings carry over (fullscreen false -> Windowed, Exclusive -> Fullscreen). **Screen**
(SDK `monitor`; values "0" main, "2", "3"... as text; shown when Windows reports more than one screen,
GetSystemMetrics(SM_CMONITORS)). Graphics > Performance: **Graphics card** (SDK `vulkan_device`), saved by name and
turned into Vulkan's index at Play (`vulkan_gpus()`: ctypes vkCreateInstance / vkEnumeratePhysicalDevices /
vkGetPhysicalDeviceProperties, deviceName at byte 20; -1 = the SDK's pick, dedicated first, also when the saved card is
gone); shown when Vulkan lists more than one card. Mapping tested offline; the Vulkan listing is untested (no Vulkan in
the cloud).

### Launcher: option selectors and sliders from 007 (7 Dec 17:47, user: "turn all TBGs into horizontal option selectors ... pretty much copy qos")

007's 20b9022 copied: `_buttons` (every toggle button group: the settings' choices and the header's launcher language)
is now a horizontal option selector (value between two arrows, a mark per option under it, the current one long;
arrows stop at the ends; click on the value / Space / wheel steps on, Left/Right with focus). `_slider` draws
`_slide_bar` (thin trough TROUGH #3d2f1e, gold up to a round gold knob outlined KNOB, the value with % on the right)
instead of tk.Scale. Input device shows the full names now. Not taken from that commit (007-specific): Locate install
setting the game language from the disc, the installer's language picker in step 1, the disc-switch rebuild.

### Launcher layout copied from 007's 0.3.0 (6 Dec 20:22, user: "copy the layout of qos")

Ported by hand from 007's commits a079145 + 6b161f5 (its poster layout; the 3-way merge pulled in 007-only features
such as Xbox LIVE sign-in and multiplayer settings, so it wasn't used). Now: **PosterHeader** (wwof_installer.py) draws
`installer/art/header_L.png` (launcher, 980x170) / `header_S.png` (installer, 980x150): the RECOMP logo on the left,
the masked figure in the middle, a dark space at the right with the launcher-language buttons, the update notice,
**PLAY** (moved up from the footer) and the version. **Tabs in a row** above a lighter card (PANEL #1d160d; closed tabs
TAB_OFF), names in Bahnschrift capitals, the open one gold with a gold rule on top. **Pages in two columns of groups**
(compact boxes: names right-aligned in capitals, gold group headings; each note becomes the description in a line at
the bottom of the page, shown for the setting under the mouse / with focus; `remark()` for text that stays on the page,
used for the default keys). Controls: Input device on the left, the controller or keyboard-and-mouse group on the
right (still swapped by the choice). Saves: heading, summary + four buttons, striped table with gold headings. Credits
in two columns with website links. **GroundBar** at the bottom on `art/ground.png` (the rusty wall): Save settings,
Quit, status line, "Close launcher when the game starts", Defaults; the last save on the line above. Installer: the
same header (slogan at its right) and its Back / Open log / INSTALL on the ground. On/off settings are slide switches.
Update details moved to Game files > Updates (`update_row`); the header shows "UPDATE AVAILABLE: x" (opens that tab).
`tools/make_launcher_art.py` makes the three pictures from `tools/art/wanted_recomp.png` (the user's artwork); the
build scripts and spec bundle `art/` (banner.png removed). New strings with 007's translations appended to
launcher_text.py. Window back to 980x720. Not run yet (no Tk in the cloud): compile + undefined-name check + mock-up.
The section below (the 16:02 banner) is superseded.

### Launcher redesign from the user's artwork (6 Dec 16:02)

User's picture "WANTED Weapons of Fate RECOMP" (masked assassin with crossed pistols, gold logo with RECOMP). New
`installer/banner.png` (980x190, made in the cloud with Pillow: figure from the left of the art, logo keyed out by its
gold and placed right, fading into the background at the bottom) across the top of both the settings and the install
screens (`banner()` in wwof_installer.py, a canvas so text sits on it; falls back to the old text title when the file
is missing). Launcher version at the banner's bottom right, launcher-language buttons at its top right. Palette
re-measured from the art: accent #e9c63e (logo gold), hover #f7dc6e, BG #0e0b07, panel #19130c, fields #2a2015,
borders #5e4628, warnings #f26a1f (the eyes). Tabs, subheadings and PLAY in Bahnschrift SemiBold, upper case; the
open tab has a gold bar on its left. Window height 800 (was 720). banner.png bundled by build_installer.bat/.sh and
the spec. Not run yet (no Tk in the cloud; mock-up only).

### Launcher: Input device back (6 Dec 09:52)

Controls > "Input device" Auto / Keyboard and mouse / Xbox controller / PlayStation controller replaces "Button
prompts". Only the chosen device's settings show (frames swapped with grid_remove in `_input_device_changed`, as in
007's launcher): controller = dead zone + vibration; keyboard and mouse = "Mouse sensitivity (%)" 10-300 (default
100 -> `mnk_sensitivity` = value/100), "Invert mouse up/down" (`mouse_invert`) and a note of the default keys.
Mapping in game_cvars: KBM -> mnk_mode + mnk_mouse true, pad_prompts auto (follows the last input); Xbox / PS ->
pad_prompts xbox / playstation; mnk off, sensitivity 1.0, invert off for every controller choice. Old settings files
with button_prompts carry over (OLD_BUTTON_PROMPTS). Tested offline (settings -> cvars); not yet seen on screen.

### Box-climb tutorial prompt (6 Dec 09:13-09:25)

The in-world A + Y climb hint is a tutorial picture, texture 9E5482248716713F (256x256 DXT5, found in texdump5 with
the new tools/texdump_sheet.py), now in keyboard_layout.txt and playstation.txt. The Xbox beads' rims and glows
showed around the keys (user 09:19): new native patch `0310-prompt-clear-round.patch` adds `clear_round` (clears the
ellipse inscribed in the rect, soft edge) and keyboard_layout.txt has `erase x0 y0 x1 y1` lines that become it; the
box-climb texture erases (90,172)-(131,215) and (122,150)-(204,234) first. The other tutorial pictures (cover, jump)
have the same rims: measure and add erase lines there too. Renderer change: SDK bundle still wwof7 (not released).

### Title menu QUIT GAME (HOLD): WORKS (user 09:06, keyboard; holding E closed the game): `src/menu_quit.cpp`, `--menu_quit` (default on)

User: a quit button under the SELECT prompt. The PC quit item is still in data\menu\menues.xmb (mnm_exit_demo
"QUIT$NL;GAME", platform="WIN32", filtered on X360 by MainMenuManager main/33) and MainMenuManager:quit_game (popup
"warning_quit" -> Application:quit) is intact, but Application:quit is an empty blr on X360 (sub_82285700, bound at
0x822A766C). The title prompt panel db\gui\m\main_menu_node_front.xml already has a back button under SELECT (hidden
when back isn't allowed); its script is plain Lua, compiled by luaY_parser (sub_826B3FD0, picked by f_parser
sub_826B40B8; luaU_undump sub_826AC888 for .luc). The hook appends Lua to that script (matched by
"function set_back_button_visible(" + "update_profile_panel("): on MenuNode _name start_menu / first_start_menu the
back button shows "QUIT GAME (HOLD) <B glyph>" (HOLD untranslated), and a wrapped MainMenuManager.update quits
when B ("cancel", get_input_bool) is held for 1 s there (dt-counted; only a press made on the title menu counts; the
prompt tints orange while held). User 08:17: hold to quit, no popup. **Found while testing (08:30-09:06):** the
gui script's environment has no pcall and no Idstring (an error there crashes the game: Lua error from configure /
the menu update); the title node's _name is not a string (Options' is "options"), so the title menu is told by
is_back_allowed() == false and name ~= "death_menu"; the title node is configured before set_active_unit, so the
prompt is set in configure and re-checked each frame from the wrapped MainMenuManager.update. Diagnostics kept:
Lua `print("wwof: ...")` goes to the log (hook on the game's own print sub_82425A28, which prints nothing on X360)
and every Lua error message is logged ("lua error N: ...", hook on luaD_throw sub_8269D6D0, first 40). sub_82285700 hooked to close the window (007's RequestQuit). Tools used: tools/xexinfo.py image, llvm-objdump
(ppc), boot.des/.fcl.segs reader (des: count, then len+name+NUL, size, offset; segs: count, 0x10000, then (offset,
size) zlib blocks of 64 KB), an XMB parser (XML\1, string count, NUL strings, nodes: type, name, nattr, (k,v) indices,
nchildren) and a Lua 5.1 big-endian bytecode lister (cloud scripts, not in the repo). To check: the button shows and
holding B closes the game (a tap doesn't), the profile name panel (x 0.65, y 0.9) doesn't overlap the button.

### Earlier the same night (5-6 Dec): the investigation

#### The black main menu (about 1 launch in 5)

**Symptom:** in some launches the main menu is black except the white SELECT text (no video, panels, SELECT bar
or A button), and in play the lighting can blow out. A run is either bad or fine for its whole length. With normal
settings it happens in roughly 1 run in 5 (between 1 and 6 out of 10 across tonight's rounds).

**Found tonight (5 Dec 21:30-23:50), in this order:**
- Not caused by (each 10 runs, still black): mouse look / mnk (the "mnk only" correlation was chance; the
  `--mouse_look_test` switch stays, inert), keyboard prompts, skipping splash videos (1/5 skip, 1/5 no skip),
  RESOLVE_KEEP_FRAMES (4 or 1e9), NaN/Inf floats (native 0305, no NaN was ever found), texture memo (new switch
  `BOTS_GFX_TEXTURE_MEMO=0`, native 0306), `BOTS_GFX_DRAW_MEMO=0`, `BOTS_GFX_ZERO_COPY=0`,
  `BOTS_GFX_PIPELINE_THREADS=0 + HOIST_UPLOADS=0 + PUSH_DESCRIPTORS=0`, `BOTS_GFX_HOT_PAGES=0 + TRACKER_MEMO=0`.
- Resolve dumps (F9): the decoded menu video (1E291000) is a real picture in bad runs; the final frames
  1F6F8000 / 1F360000 are black. Good-run final frame shows video + menu.
- Draw trace (bad vs good): the video draw (vs 588767B03587A059, ps EC9B52789DD888F3, t0 = video rt, 6 verts,
  blend SRC_ALPHA, no depth test) and the menu UI draws are identical apart from addresses.
- `BOTS_TRACE_PROBE=320,240` trace: the Bink YUV draw writes the pixel (8E 8D 8F), the video draw leaves it black.
- **RenderDoc capture (`black_menu.rdc` in the project folder, ZERO_COPY=0):** Colour Pass #101 (colour + depth)
  holds the depth clear (EID 2549), the video draw (EID 2558) and the menu draws. Pixel History at (329,246): **EID
  2558 produces no fragment.** Its VS output (`rdc-vsoutput.csv`): positions up to 3e38, texcoords NaN, colour ~0.5
  grey (the trace had corners at +-1, colour FFFFFFFF, uv 0..1). Fetch constant 95 in the UBO (`rdc-fetch.csv`, element
  47 zw) = `1D9B1003 1000007A`: address 1D9B1000, 30 words, endian 2, **the right address**. So the GPU reads the
  right address and finds other bytes there.
- **Clue:** in bad runs the menu's vertex buffer is at **1D9Bxxxx** (1D9B1000 in two runs, 1D9BE000 in one); in
  the good run it was at 1E8D2000 and the menu video's Bink planes sat at **1D8B5000 / 1D8F9000** (a 1280x720 Y
  plane after them would cover 1D9B1000). The bytes the GPU read look like YUV picture data. Theory: a video
  decode (likely a splash video's Bink still running, or its buffers' write watch, see `src/bink_trace.cpp` which
  re-watches planes on every Create_Bink_textures) writes into memory the game has since given to the menu's
  vertex buffer, after the draw is recorded and before the GPU reads it.

**Next (written, not built): native `0307-vertex-check.patch`** (draw.cpp, present.cpp, renderer.h; applies after
0306). In a trace-now window every draw's vertex bytes (first 64 words of each binding) are copied when the draw is
recorded and compared at that frame's present; prints `vertex check (present): draw N vfK ADDRESS: X of Y words
changed ...; recorded ... | now ...` and a per-frame summary. Test: `tools\build_native.bat`, `cmake --build ...`,
new prompt, `set BOTS_DRAW_TRACE_FRAMES=6`, run with `2> trace_vcheck.txt`, retry until the menu is black,
`trace-now`. Video-like words (bytes ~0x80, no +-1.0 floats) at vf95 = overwrite confirmed. Then: find the
writer (write watch on that page, or BinkClose / decode-thread timing with `--bink_trace=true`), and fix there.

**0307 result (5 Dec 23:56, black run, menu vertices at 1D9BE000, `trace_vcheck.txt`): 0 of 121-123 vertex
bindings changed between recording and present in all 5 frames.** So guest memory holds the right vertices the
whole time: nothing overwrites them. Zero copy is not active on this PC (no "reads guest memory in place" line in
any log), so the GPU draws from the renderer's shared-memory copy, and **that copy of the 1D9Bxxxx pages is stale**
(old Bink-plane bytes): the game's writes there were never caught (the page's write watch is lost). Same class as
Xenia issue #1559 (comment in SDK xmemory.cpp PhysicalHeap::Release: menu vertices in 0xA0000000 overlapping intro
video textures in 0xE0000000; the SDK invalidates on Release) and as the Bink-plane watch loss that
`src/bink_trace.cpp` works around. **Next:** log, in a bad run, the watch state of the vertex pages (SharedMemory
valid bits, notify flags in the A0000000 / C0000000 / E0000000 heaps, host protection of each view) to see where the
watch is lost (never re-watched after the free, or watched through another view than the one the game writes), and
fix it there. Fallback: re-upload small per-frame vertex ranges with each draw.

**Next (6 Dec, written, not built): native `0308-watch-check.patch`** (memory_sync.cpp/.h). `BOTS_GFX_WATCH_CHECK=1`
hashes each page at upload; a vertex request served from pages still marked valid hashes them again and logs a page
that differs: `gfx watch check: STALE page ADDR (request ...): valid since upload at T ms, now T ms, last invalidation
T|never; host views: physical P, A P, C P, E P`. Host protection "read-only (watched)" on the view the game writes =
the write should have faulted (callback chain lost it); "read-write (not watched)" = protection dropped without an
invalidation reaching MemorySync (e.g. PhysicalHeap::Protect / Release / 0304's intersection). `=2` also re-uploads
stale pages: if the menu is never black with =2, this is the bug (and =2's logic is the fallback fix). Pages kept by
hash (0112 hot pages) are skipped. In-game cost: one hash per vertex page per draw, diagnostic only.

**0308 first result (6 Dec 07:03, black run, wwof_218.log): 50 STALE pages, 1D965000-1D96D000 and 1D9B1000-1D9D9000
(the menu's vertex buffers), all uploaded in one go at 7574 ms, stale 17-220 ms later, last invalidation 7559-7560 ms
(before the upload), and every view's host page read-write.** So MakeRangeValid -> EnablePhysicalMemoryAccessCallbacks
never write-protected those pages (or something unprotected them silently). PhysicalHeap::EnableAccessCallbacks skips
a page whose guest page-table entry in that heap is NoAccess / ReadOnly, or whose notify bit is already set; a
physical heap's uncommitted pages stay host read-write (protect_on_release off). 0308 extended (07:15) to log, per
view (phys parent heap, A, C, E), the page-table state / protection / allocation, the SDK watch bit and the host
protection, both for stale pages and for any upload that leaves a page in no write-protected view.

**0308 round 2 (6 Dec 07:10, wwof_219-232):** =1 runs 219-223 (223 black: 50 stale pages again, 1D965000-1D9D9000);
=2 runs 224-232 (stale pages caught and re-uploaded in 224, 225, 229). Stale page detail: **each is its own 4 KB
allocation in the E heap (E alloc FD9D8000+1000 for 1D9D9000, committed, protect rw+write-combine), the SDK's watch
bit is clear and the E host page is read-write, right after MakeRangeValid**; A and C views free. So
PhysicalHeap::EnableAccessCallbacks did not protect a committed, writable E page and did not set its bit. Also seen in
good runs: the resolve image 1E291000+398000 (E alloc FE290000) uploads with pages 1E600000-1E628000 unwatched, and
freed pages (all views free) uploaded unwatched (expected). Next build adds, per unwatched upload, the raw E page-table
entry (as EnableAccessCallbacks indexes it) and a retry of EnableAccessCallbacks on the E heap alone.
**=2 result (user 07:16): 0 black of 10** (stale pages were caught and re-uploaded in 3 of them). Confirms the cause:
menu vertex pages left valid but unwatched. =2's logic (hash vertex pages on every request) is the fallback fix;
the proper fix is in the SDK's EnableAccessCallbacks once the next log shows why it skips the page.

**Cause found (6 Dec 07:20, wwof_235.log) and SDK fix written: `tools/sdk-patches/0041-invalidate-physical-commit.patch`
(OWN_PATCHES wf41, SDK bundle wwof7).** Of 200 uploads that left a page unwatched, 159 were of pages free in every view
(page-table state 0): the renderer uploads memory the game has released (a draw still pointing there), the SDK can't
watch a free page (EnableAccessCallbacks skips no-access entries) but the shared-memory copy is marked valid anyway;
PhysicalHeap::Release only invalidates watched pages and Alloc invalidates nothing, so when the game allocates those
pages again (the menu's 4 KB vertex buffers in the E heap) its writes are never seen. 0041: PhysicalHeap Alloc /
AllocFixed / AllocRange call every physical memory invalidation callback for the committed range (exact), global
critical region taken first. The other 41 (tail 1E600000-1E628000 of the resolve image 1E291000) were committed and an
E-only EnableAccessCallbacks retry watched them at once: probably the same race (upload while the page was being
re-allocated); re-check after 0041. **Test:** build, 10 launches without BOTS_GFX_WATCH_CHECK (expect 0 black), one
with =1 (expect no STALE lines). Then drop 0308's retry, keep or retire 0308, and re-tag v0.1.0.

**State of the tree tonight (not committed):** native 0305 (NaN/Inf -> 0 in resolves and float textures; harmless,
remove if it stays unneeded), 0306 (texture memo switch, diagnostic), 0307 (vertex check, diagnostic); SDK bundle
renamed `wwof6` in both installer scripts; keyboard prompts from the binds (`src/keyboard_prompts.cpp/.h`,
`prompts/keyboard_layout.txt`, `prompts/kb/` 148 pictures, `tools/make_kb_keys.py`; mode 2 while keyboard/mouse is
the last input with `--mnk_mode`; written at startup into prompts\keyboard.txt, git-ignored); `src/mouse_look.cpp`
`--mouse_look` and `--mouse_look_test` switches. Release v0.1.0 not tagged yet: hold until the black menu is fixed
(user's tag push and the `sdk` pre-release are the manual steps; commands given 5 Dec 19:10).

### Earlier (5 Dec 13:45)

- **App icon (5 Dec 13:45, user's image):** installer\icon.ico (16-256 px) and icon.png (256 px) are now the user's
  key-art picture (masked man firing two pistols, rounded corners). Replaces the gold "WoF" icon. Game art: the earlier
  "no game art" choice is the user's to revisit before release. Needs an installer rebuild to show on the exe.

- **Menu flicker: FIXED by BOTS_GFX_INVALIDATION_PAGES=16, set as WWOF's default by `src/renderer_defaults.cpp`
  (static initializer, _putenv_s unless already set; in CMakeLists). Written to the PC, not built yet (23:30).**
  Symptom (some launches / after a few pause presses): pause and main menus flicker every 2-3 frames (background
  black or an old frame; earlier also the menu without its background). **Hot pages / tracker memo / upload hoisting /
  reload hash were NOT the cause** (the 23:09-23:17 A/B was spoiled: tests ran in the same window, switches carried
  over; run 076 with hot pages + memo + hoist off and 077 with reload hash off both flickered). Draw trace while
  flickering (23:18, BOTS_DRAW_TRACE_FRAMES=6): the menu background is a Bink video; each video frame the game
  draws the YUV planes (two sets, e.g. 15674000 / 157DD000) into rt and resolves to **15254000** (1280x720), then
  draws 15254000 as the background. Bad frames sample it as "tex" (guest memory, stale) instead of "rt". Cause: the
  video's planes sit right after that image (155EC000); a CPU write there is widened by the SDK
  (shared_memory.cpp MemoryInvalidationCallback) to its 256 KB block (64 pages) except over GPU-written pages, and the
  native renderer never marks resolve destinations GPU-written (no RangeWrittenByGpu / MakeRangeValid(true) calls),
  so the widened range reaches 15254000's image and ProcessInvalidations erases texture_at_ ("a resolve destination
  the CPU wrote over"). Tests: =1 no flicker (23:26), **=16 no flicker (23:28)**; 007 measured =16 free, =1 unusable.
  **Proper fix for later (all ports):** SDK method to set the gpu_written bits only + native call after each resolve
  (sizes: tiled footprint), so widening never crosses a resolve image. =16 only makes it less likely (depends on
  where the video buffers land). (An earlier conclusion that hot pages were the cause was wrong.)

- **PlayStation prompts (to-do 3), written to the PC, not built or run yet (4 Dec 23:05).** Texture dump (texdump\,
  ~330 files; decoded in the cloud: 8-in-16 swap, Xenos de-tile, BCn): **every button picture is one 1024x512 DXT5
  sheet, `187246D05987AB94`** (A B X Y beads, LB RB LT RT, BACK, START, guide, sticks, D-pad; HUD hints and menus
  use it), plus **seven 256x256 DXT5 tutorial pictures with an A or B bead drawn in** (cover moves 11ED1D5B52258AD2,
  1FB05FEB32D81687, 34A874FDB13E6EBF, 40AE49CF494B6B7F, 48F7853AF8640D18, C6C3BDB16D99E0A6; knife takedown B
  6CD6E3EDC200E56D). The text font (83357EEA1B876C04, 1024x1024) has no button glyphs. No renderer change needed:
  the existing native 0014/0021/0022 `texture ... dxt5` + `draw` path paints over them. New/changed files:
  `prompts/playstation.txt` (sheet: square/circle/cross/triangle, R1/L1, R2/L2, touch pad for BACK, OPTIONS for
  START, cleared then fitted; sticks, D-pad, guide kept; tutorial beads drawn over without clear),
  `prompts/ps_*.png` (11, our own art in the game's glossy-bead style), `tools/make_ps_buttons.py` (draws them,
  Pillow + Arial Bold / DejaVu Sans Bold), `src/pad_prompts.cpp` (2,617; `--pad_prompts` auto/xbox/playstation,
  sets `pad_prompts_active` from rex::input::ConnectedPadStyle; no keyboard mode yet), called each frame from the
  Swap hook in `src/frame_rate.cpp` (4,217), CMakeLists (5,312: pad_prompts.cpp + target `wwof_prompts` copying
  prompts\ beside wwof.exe), launcher (100,473: Controls > "Button prompts" Auto / Xbox / PlayStation -> pad_prompts, since 6 Dec "Input device";
  new strings not translated yet), build_installer.bat (4,456: copies ..\prompts to payload\project). SDK_BUNDLE
  unchanged (no SDK / renderer change). Preview of the painted sheets made in the cloud (looked right). **To test:**
  log line "pad prompts: buttons shows PlayStation buttons (10 drawn)", menus, HUD hints, a cover tutorial, the knife
  takedown; `--pad_prompts=playstation` with an Xbox pad forces it.
  **Added 23:27 (second dump, texdump 23:12):** the two-hands grab tutorial `53A273AAF59FE6B0` (B -> glowing
  circle, same rect as the knife) and the **in-text button font `1632F4D9E30A611B`** (1024x1024 DXT5; top rows X Y A B,
  guide, BACK, START, then LB RT RB LT, sticks, D-pad; used in "Press X to skip"): square/triangle/cross/circle,
  touch pad, options, L1/R2/R1/L2 drawn over (cleared). playstation.txt 2,878 bytes on the PC.
  **Added 23:50 (texdump2, pop-up open):** pop-up A/B are separate 128x128 DXT5 pictures loaded only with a pop-up
  (`6A048BE4BA9A7DE2` A, `DC5411D7A27A48E3` B): cross / circle fitted over 9-119, cleared. playstation.txt 3,265
  bytes. Lesson: BOTS_GFX_DUMP_TEXTURES needs its folder to exist (no dump, no error otherwise).

- **Launcher rebased on 007's current one (4 Dec ~21:55, user: "copy the launcher style and logic from qos"),
  written to the PC, not built or run yet.** Base: PC `007qol\installer` (0.2.8, newer than GitHub's f089ff6).
  Method: 3-way merge (git merge-file, base = 007 e3fc4f5, the version WWOF's copy was made from), 8 + 8 conflicts
  resolved by hand; WWOF's cuts (multiplayer, cheats, DLC, aim assist, controls map...) and light blue look kept.
  New from 007: one-screen installer in three sections (disc, location, Install), **disc editions**
  (`installer/editions.py`, `editions/<disc>/disc.json` + `xex.sha256`; build_installer.bat copies `editions\` to
  payload\project), the game language chosen in the installer for a multi-language disc (launcher writes
  `user_language`), save restore, install summary on Game files. WWOF edition `editions/intl`: media ID 5C431162,
  region 00FF00FF, default.xex SHA-256 a08716c9...a89c0, languages English/German/French/Spanish/Italian
  (**text unverified in game**: test `user_language = 3`). Achievements "'language'" error gone (the new code reads
  game_language(), not a removed setting). Files: installer\wwof_launcher.py 99,822, wwof_installer.py 103,481,
  launcher_text.py 172,216, editions.py 4,274, build_installer.bat 4,143, README.md 5,204; editions\README.md,
  intl\disc.json, intl\xex.sha256. Cloud check: compiles, no undefined names, stub-Tk test of editions /
  game_language / game_cvars OK.
- **Vertical lines at render scale: FIXED (user 22:35) by SDK patch `0040-vpos-floor-at-render-scale.patch`
  (4,358 bytes; OWN_PATCHES wf40 in build_sdk.bat; SDK bundle `wwof4` in build_installer.bat).** Symptom (4K output,
  1440p render; none at 1x): thin lines every 40 guest pixels of the 1120-wide lighting image (lit fog, walls).
  Dumps at 2x: one-pixel columns at host x 320, 400, 480 ... in the light buffer 1C767000 (bright) and the
  character mask 1BD2C000. Cause: SDK 0012 (from Eat Lead) gave host pixels vPos (floor(host)+0.5)/scale-0.5, so
  the first host pixel of guest pixel k saw k-0.25; Wanted's depth-restore AND light shaders choose the depth tile's
  half from vPos (frac(x/80) >= 0.5 ? x-40 : x+40), and that pixel chose the wrong half. 0040: vPos =
  floor(host)/scale (Xenia's own resolution-scaling formula), so every host pixel of guest k is in [k, k+1).
  `BOTS_GFX_VPOS_CENTRE=1` restores 0012's centre mapping. Native `0303-scaled-depth-restore-columns.patch` (a fix in
  the colour -> depth transfer only; fixed the mask, not the lights) was **deleted** (user). SMAA is not involved
  (lines already in 1C767000). Not SMAA; `BOTS_GFX_SCALED_HALF_PIXEL` / 0302 unchanged. **Lesson: bump SDK_BUNDLE
  with every renderer/SDK patch change** (the launcher install at F:\Retail Games\WantedWeaponsOfFatePC had kept the
  pre-0302 renderer, 7,068,160 bytes, because the bundle name hadn't changed).
- **Launcher: "Uncapped" button shows "\u221e"** (21:51; setting value unchanged).
- **Launcher colour theme from the game's key art (4 Dec 21:45, user's image):** accent = WANTED logo gold #dacb6d
  (hover #f0e491, text on it #15110b), backgrounds warm near-black #110e0b / panels #1c1813, fields and buttons
  #2b241d / hover #3a3026 / borders #5a4b3a, text #ede4d3, dim #a3967f, warnings = the mask's orange eyes #ea7431.
  Replaces the light blue (all hex values in wwof_launcher.py 99,822 / wwof_installer.py 103,784; comment above
  TITLE_TEXT). New icon.png / icon.ico: dark square, gold border, gold "WoF" (no game art). Preview made in the cloud.
- **Frame rate 30 / 60 / 90 / 120 / Uncapped (to-do 1), written, not built:** `src/frame_rate.cpp` (4,044) now has
  `--frame_rate` (default 60): 30 / 60 set the game's vsync_interval 2 / 1; any other N > 0 sets 0 and runs the host
  limiter `src/frame_pacing.cpp/.h` (from Bourne, namespace wwof::pacing) from a hook on the **D3D Swap
  sub_827D8390** (the only caller of the VdSwap thunk 0x82BFEFCC, at 0x827D85F4; called from 0x827317C8, 0x827E196C);
  0 = uncapped; -1 = dieselx.cfg. `--vsync_interval` stays as a by-hand override (-1 = from frame_rate; the launcher
  writes -1). CMakeLists lists src/frame_pacing.cpp (4,893 bytes). Launcher: FPS = 30, 60 (original), 90, 120,
  Uncapped -> frame_rate 30/60/90/120/0.
- **To-do list (user, 3 Dec 23:25), for a later session:**
  1. Launcher frame rate choices in this order: **30, 60, 90, 120, Uncapped**. Note: `vsync_interval` only gives
     refresh-rate divisions (0 / 1 / 2), so 90 and 120 need a real frame limiter (007 has a `frame_rate` cvar and
     its own limiter: look there), plus the gameplay-speed checks at those rates.
  2. Launcher Achievements tab error: **"couldn't read the achievements: 'language'"** (a KeyError on `language`,
     probably 007 launcher code expecting a language setting / key that was cut).
  3. ~~Find how the game puts its Xbox button glyphs on screen~~ (done 4 Dec 23:05, see top) (font glyphs, textures or strings), so PlayStation
     prompts can be added (other ports: native `0014-pad-prompts` / `0098-keyboard-prompts` replace textures).
  4. Keyboard and mouse: check what the 360 build still has (the shared `mouse` / `keyboard` input layer).
  5. Launcher language options: offer only the languages the user's disc has (e.g. English + French only), read
     from the disc / game files at install.
     **Found (4 Dec 20:05):** the XEX knows five languages, picked from the console language at 0x823E1A50:
     XGetLanguage 1 English (also the default, e.g. for Japanese), 3 German, 4 French, 5 Spanish, 6 Italian (names at
     0x8204D320-D340). context.xmb sets `core/language = english`. No per-language files outside the two bundles
     (data\movies has one set of Bink cutscenes, data\sound and data\settings are empty), so which languages a disc
     really has must be read from the bundles (quick.bundle 1.6 GB, stream.bundle 1.25 GB): not checked yet.
     The launcher has `LANGUAGES = {"English": 1}` (no choice offered yet).
- **Anti-aliasing (answered 23:20):** the 360 game has none: scene draws are 1 sample (the 4x-sample draws in the
  trace are clears), the 3D image and lighting are drawn at 1120x640 (`max_lighting_resolution_*` in dieselx.cfg)
  and stretched to 1280x720, and there is no AA setting. AA comes from us: SMAA / FXAA, render scale (supersampling).
  Possible later: raise `max_lighting_resolution_*` to 1280x720 or more.
- **Render scale: FIXED for 1.5x / 2x / 3x by native patch `0302-scaled-half-pixel.patch` (6,417 bytes, 22:44;
  verified 22:47 at 1.5x, 22:42 at 2x and 3x).** Symptom: any scale above 1 gave a pure white picture. Cause: the
  game's viewports put their left/top edge on a guest pixel centre (pix_center kD3DZero; PA_CL_VPORT_XOFFSET = scale,
  so the SDK's +0.5 makes the origin x.5; the SDK puts that half guest pixel in ndc_offset). At 1x a viewport-filling
  triangle still covers pixel 0 (top-left rule); at scale s the edge lands s/2 host pixels in, so the luminance /
  exposure chain (1C115000 -> 1C10D000 -> 1C10A000 -> 1C108000 -> 1C106000/1C104000/1C102000, all drawn into EDRAM
  base 0x70000 pitch 160) lost host row/column 0 every pass and the 1x1 exposure texel at host (0,0) read 0 (max
  exposure). Fix (draw.cpp after GetHostViewportInfo): if render scale != 1 and the viewport origin
  (offset + 0.5 if kD3DZero - |scale|, or offset without clipping) has fraction 0.5, ndc_offset -= 1/guest_extent -
  (7/8)/host_extent, so the edge sits 7/16 of a host pixel in, measured on the Host()-rounded viewport (at 1.5x one guest
  pixel is 2 host). Switches: `BOTS_GFX_SCALED_HALF_PIXEL=guest` (old placement), `=log` (logs small viewports and the
  host viewport / ndc values), `BOTS_GFX_NDC_NUDGE=n` (diagnostic: every draw n host pixels). **rex::cvar::Query<bool>
  ("half_pixel_offset") returns false in the renderer although the SDK applies it: don't rely on it.** Still to check:
  1x unchanged in play, the 3x frame looked darker/greener with a weaker lamp glow than the 1x reference (adaptation
  or bloom at scale?), a possible dark line at the right/bottom of passes that do compensate, then re-offer the render
  resolution in the launcher.
- **Git (3 Dec 23:00):** repo connected and pushed by the user from the PC (`git init`, reset onto GitHub's initial
  LICENSE commit, `de43f07`, 145 files, no game data). `.gitignore` now also drops resdump*/, texdump*/, gfxcap/, *.ppm,
  trace*.txt, trace-now, and keeps `installer/WantedWeaponsOfFate.spec`. No leak-scan hooks yet (other ports have
  `.githooks` + `tools/leak_scan.py`). The launcher's RELEASES_API still says `thegh0sts/WWOF-X360-PORT` (GitHub
  ignores case, so it works).
- **README.md written (23:08)**, modelled on 007 / Eat Lead (status 0.1.0 unreleased, features, players, developers,
  layout, credits, GPL v3). The user will add launcher tweaks another time.
- **Patch 0301-dump-raw-floats.patch (3,158 bytes, diagnostic):** `BOTS_DUMP_RAW=1` writes small float resolves
  (<= 4096 texels, RGBA16F / R32F) as `resolve-<n>-<addr>.txt` beside the .ppm. Resolve dumps need
  `set BOTS_DUMP_RESOLVES=resdump` and `set BOTS_DUMP_RESOLVES_AT=key`, then F9 with the game window focused.
  Run from the project folder: `out\build\win-amd64-relwithdebinfo\wwof.exe --game_data_root=%CD%\wwof-game
  --gpu_plugin native`. Renderer DLL with 0302: 7,073,792 bytes (22:40 build, before the last 1.5x tweak).
- **3D lighting: mostly FIXED by native patch `0300-color-to-depth-transfer.patch` (WWOF's first renderer patch).**
  Compared with YouTube footage of the same spot (tutorial "Target Practice", first corridor): overall brightness
  matches (mean luma ~30 ours vs ~26 reference). **The game is genuinely this dark.**
- **Launcher / installer started (3 Dec 20:45-20:55, written to the PC, not built or run yet):** `installer\`
  from 007's 0.2.7 (`007qol\installer`), cut to one program: `wwof_launcher.py` (VERSION / GAME_VERSION 0.1.0),
  `wwof_installer.py`, `launcher_text.py` (007's translations; new strings show in English), `xex_achievements.py`,
  `build_installer.bat` (SDK `C:\rexglue-src-wwof`, bundle `rexglue-sdk-0.10.1-wwof1-win-amd64.zip`, payload = project
  files + src + generated\rexglue.cmake + `licenses\skullburglar-LICENSE.txt`), `WantedWeaponsOfFate.spec`, README,
  own icon (dark square, light blue border, "WoF"; no game art), light blue accent (#6ab8ec). Exe `WantedWeaponsOfFate.exe`, home
  `%LOCALAPPDATA%\WantedWeaponsOfFatePC`, shortcut "Wanted - Weapons of Fate.lnk", title ID 575207DA, the source must
  have `bundles\` and `LinearFile\`. Cut: multiplayer, DLC, cheats, missions / save headers, aim assist, FOV, LOD,
  shadows, motion blur, DOF, bloom, letterbox, skip intro, keyboard and mouse, PlayStation prompts, game language.
  Tabs: Game files, Display (fullscreen, output + render resolution, AA, upscaling, **Frame rate 60 / Uncapped / 30 =
  vsync_interval 1 / 0 / 2**, V-sync, FPS counter, pop-ups), Graphics (brightness, texture filtering, render threads),
  Audio (buffer), Controls (dead zone, vibration), Saves (name, date, size), Achievements, Credits. Settings go into
  `wwof.toml` beside wwof.exe (007's sync_game_toml: hand edits kept until changed in the launcher). Checked in the
  cloud: no undefined names; game_cvars / sync_game_toml / exe_version tested with a stub Tk (no Tk in the cloud, so
  the window itself is untested). `src/version_log.cpp` now 007's (WWOF_EXE_VERSION= marker + CPU/RAM line);
  WWOF_RELEASE 0.1.0. `.github\workflows\launcher.yml` is a protected path for the remote tools: saved as
  `installer\github-workflow-launcher.yml` (move it when the repo exists; RELEASES_API repo name
  `thegh0sts/WWOF-X360-PORT` is a placeholder).
- **Frame rate option: `src/frame_rate.cpp`** (2,403 bytes, in CMakeLists): hooks the engine config's integer getter
  sub_82550208 (r3 config, r4 std::string* key, r5 default; MSVC string: text at +4 inline if capacity < 16, size +20,
  capacity +24); key "vsync_interval" (read at 0x8229C5F8 into the render settings +4; vsync_threshold at +8) ->
  `--vsync_interval` (-1 = dieselx.cfg). User 20:37: dieselx.cfg vsync_interval = 0 uncaps, nothing misbehaving
  seen yet (bullet time, curving, cutscene sync still to check). **The user edited wwof-game\dieselx.cfg for that
  test: put it back to 1.**
- **Brightness:** the game's own slider works through the 360 gamma ramp (min / max screenshots 20:14-20:16: mean
  luma 8 / 32; the 360 capture at about the middle). `brightness` in wwof.toml (wwof_app.h, native renderer's curve)
  adds to it.
- **19:41 clean build + trace: matches the reference** (side by side with the YouTube frame: same brightness, ceiling
  tubes glowing, hanging lamp cone). **The rectangle / dashed lines seen at 19:04 are gone**: they came from a run
  with a leftover diagnostic switch. **The 19:20-19:36 tests ran an old renderer:** a variable named `far` (a Windows
  macro) broke build_native.bat, the failed build left `C:\rexglue-src-wwof\rexglue-sdk\out\install` missing, and
  `cmake --build` silently fell back to the shared SDK in `C:\rexglue-src` (old 14,975,488-byte renderer DLL).
  **Lesson: after a failed build_native, delete CMakeCache.txt and reconfigure with -DCMAKE_PREFIX_PATH; check the
  DLL size.** Good renderer DLL now **7,068,160 bytes** (19:38). The trace's first line is `c2d: ...` when 0300 runs.
- **Open (next):**
  1. Ammo-box glow (white highlight on the pickup in the reference) not seen yet: check when the pickup is in view.
  2. Character mask (green of 1BD2C000) and sun mask (red) nearly empty in the 18:45 dumps: re-check with the
     clean build before chasing (those runs may have had stale switches).
  3. Stencil: lazy raw depth (BOTS_GFX_LAZY_RAW_DEPTH) materialises the 8888 depth texture without stencil (0) for an
     untiled resolve; the tiled 2nd tile keeps it. Matters only if a pass relies on G-buffer stencil.
  4. Before release: drop the 0300 diagnostics (SWAP_RB, FAR), maybe limit colour -> depth transfers (~44 a frame).
- **How the lighting works (warehouse frame, trace 18:45):** G-buffer 1120x640 in two 320-row predicated tiles: rt0
  fmt 1 (8888 gamma) base 0, rt1, rt2 fmt 14 (R32F linear depth) at **base 0x230**, depth **0x348** (D24S8). Resolves:
  depth -> 1C4AB000 (2nd tile 1C609000 = same texture +320 rows), colour0 13CC1000, normals 1BA70000, R32F 1C1EF000.
  Then the game **restores the depth into EDRAM base 0x230**: clears depth 230 (rect, mode 5), draws 1C4AB000
  (fetch swizzle 3012 = zyxw) as 8888 colour into rt0 base 230 with the shader above (pre-swaps tile halves, swaps
  R/B back), then binds base 230 as depth/stencil for decals (rt0 fmt 1), the character mask (mask 2) and sun pass
  (mask 1) into rt0 base 0 -> resolve 1BD2C000, then light volumes (additive ONE/ONE, stencil NOTEQUAL 1, LEQUAL /
  GEQUAL) into a 7e3 target (rt0 fmt 3 / 12) -> HDR 1C767000 -> luminance chain 1C115000 ... 1C102000 (1x1) -> post ->
  1F6F8000 / 1F360000 (1280x720) -> present.
- **Patch 0300 (native-plugin/patches, 22,269 bytes, 19:23):** `Renderer::Own` returned early for depth surfaces, so
  a depth surface never took over newer colour data at its base (only depth -> colour existed): the restored depth
  never arrived, lights failed their tests (black scene, white fog). Now a depth surface takes over the newest colour
  surface at the same base and pitch written after it (`TransferToDepth`): one pass writes gl_FragDepth from
  `bits >> 8` (D24 unorm, or 20e4 via From20e4 when RB_DEPTH_INFO is D24FS8) and clears stencil, then 8 passes write
  the stencil bits through the stencil write mask (no shader stencil export on the RTX 4080 SUPER). New: renderer.h
  `kTransferToDepth 400 / kTransferToFloatDepth 401`, `DepthTransferPipeline`, `TransferToDepth`,
  `depth_transfer_pipelines_` (destroyed in DestroyTransfers), `Own(key, image, float_depth)`; transfer.cpp shader
  `#if DST < 400` around `result`, From20e4, DST 400/401 branch. Push constants reused: dest_offset.x = half-tile width
  in host pixels (Host(40)), dest_offset.y = depth bias steps (low 16 bits) | swap-RB (bit 16) | far (bit 17).
  **Depth tiles are stored with their 40-sample halves swapped vs colour** (stripes 40 px wide without the swap).
  Switches: `BOTS_GFX_COLOR_TO_DEPTH=0` off; `BOTS_GFX_DEPTH_TILE_SWAP=0` straight copy; `BOTS_GFX_C2D_DEPTH_BIAS=n`
  (default 2); diagnostics `BOTS_GFX_C2D_SWAP_RB=1` (wrong: worse, lamps lose bulbs), `BOTS_GFX_C2D_FAR=1` (depth
  1.0: back to the pre-fix look). Prints `c2d: ...` once to stderr. With BOTS_GFX_TRACE_TEXTURES=1 each transfer
  logs `transfer: base X pitch N fmt F -> depth`. ~44 colour -> depth transfers a frame (many from depth-only passes
  sharing a colour base): watch the cost. Renderer DLL after 0300: 7,067,136 bytes (18:51 build; later builds may
  differ slightly). Tidy before release: drop the diagnostics, maybe limit transfers to what's needed.
- **Diagnostics used:** `set BOTS_GFX_TRACE_TEXTURES=1`, `BOTS_TRACE_SIGNS=1` (fetch swizzle per texture), F9 (resolve
  dump into `resdump\`), `trace-now`. **This SDK has no Xenos renderer plugin** (SDK patch 0035): `--gpu_plugin
  xenos` fails to load.
- **Bink videos flashing: FIXED** (user 18:06; skip test clean 18:2x). Symptom: from the 2nd splash video on (and the
  menu background, also Bink), every other frame showed black or a residual earlier video. **Cause:** for every video
  the game frees and re-creates its two Bink frame-buffer sets at the same addresses (Create_Bink_textures
  sub_8254B390: per plane XGSetTextureHeader, XPhysicalAlloc 4 KB-aligned in 0xE0000000), and one plane lost its write
  watch across the free / re-allocate. **Fix: `src/bink_trace.cpp`** hooks sub_8254B390 (REX_HOOK_RAW, original via
  __imp__) and after each plane: TriggerPhysicalMemoryCallbacks(cpu, size) then
  **EnablePhysicalMemoryAccessCallbacks(physical, size, true, false)**; `--bink_rewatch` (default true).
  `--bink_trace=true` logs planes, BinkRegisterFrameBuffers (sub_82C00160) and per-plane hashes for 20 s per video.
  Bink calls in the video-open routine 0x825DA6B0: BinkOpen 0x82C001B0, BinkGetFrameBuffersInfo 0x82C00088,
  Create_Bink_textures 0x8254B498, BinkRegisterFrameBuffers 0x82C00160. Probably a renderer/SDK watch-state bug.
- **First run (17:19): menus, Bink videos, tutorial and pause menu work.** No errors, no unregistered functions,
  0 failed shaders / unsupported prims / textures; 658 draws, 65 resolves a frame; 16.8 ms frames (~60 FPS), gameplay
  speed at 60 not yet checked. Audio clean.
- **Hooks:** generated functions are weak (`DEFINE_REX_FUNC`); `REX_HOOK_RAW(sub_X)` in src overrides one and
  `__imp__sub_X(ctx, base)` calls the original (rex/hook.h). Codegen also has `[[midasm_hook]]`.
- **Build 1 (17:06) failed:** `use of undeclared label 'loc_82478A84'` in sub_82478970. Cause (SDK
  phase_register.cpp): a function with C++ EH info is grown to the highest IP in its FuncInfo's IP-to-state map; catch
  funclets share the parent's FuncInfo, so a funclet swallowed the next funclet's body. **SDK patch
  `0039-eh-size-stop-at-next-pdata.patch`** stops the growth at the next PDATA begin; **OWN_PATCHES wf39**.
  0x829AE9F0 = _CxxThrowException.
- **Codegen rounds (16:52-17:04):** round 1: 5 starts (0x82783828/850, 0x82768BF0, 0x82B6D400/420); gap scan 1: 272
  (`default_functions_scan.toml`); round 2: 2 more (0x8279A948, 0x82790658); gap scan 2: 0 new. Not starts (labels
  after a `bt`): 0x82961320, 0x82961340.
- **Logs:** `out\build\win-amd64-relwithdebinfo\logs\wwof_NNN.log`. User data `Documents\wwof`.
- **setjmp 0x829B6810 / longjmp 0x829B7120** (XDK CRT pair; setjmp has no .pdata entry, so it is also a function
  start in default_functions.toml). **Lua 5.1 raises every script error with longjmp.**
- **Templates copied from `007bloodstone` (3 Dec 07:20):** build scripts (work folder `C:\rexglue-src-wwof`),
  gapscan.py (WWOF section bounds), `tools\sdk-patches` 0001-0038, `native-plugin\patches` 0001-0029 / 0090-0100 /
  0102-0107 / 0109-0122 / 0200-0203 (byte-identical to Blood Stone's), crash handler, version log, achievement list.
  WWOF's own renderer patches start at 0300.

## The game (from default.xex, decrypted 3 Dec)

- **Title ID 575207DA**, media ID 5C431162, version 0.0.0.4 (base 0.0.0.4), disc 1 of 1. Regions 00FF00FF.
  `game.ver` on the disc says 1.0.0.
- **One executable**, original PE name `wanted_xbox360_public.exe`. Imports xboxkrnl + xam only. Retail AES,
  **basic compression** (no LZX). **XDK 2.0.7978**.
- Image base 0x82000000, size 0xDF0000, **entry 0x829D5228**, default stack 0x80000.
- Sections: .rdata 0x82000400-0x82136B68, **.pdata 0x82136C00-0x82188C38 (41,991 entries)**, BINKBSS,
  **.text 0x82190000-0x82BFF66C (10.4 MB)**, **BINK 0x82BFF800-0x82C0F3E0 (second code section)**, .data
  0x82C10000-0x82D86B48 (1.5 MB), .XBMOVIE, BINKDATA, .idata 0x82D90000, .XBLD, .reloc.
- **Engine: GRIN's Diesel.** PhysX 2.8.1, OpenAL, Bink, Lua 5.1. No Scaleform.
- **Engine config `dieselx.cfg`** (disc root): `[xbox]` `max_lighting_resolution_width/height = 1120x640`,
  `vsync_interval = 1`, `vsync_threshold = 100`, `platform_intensity_scale = 0.65`. Other keys: `msaa_samples`,
  `msaa_swap_chain`, `triple_buffered`, `srgb_swap_chain`. Try these before writing hooks.
- **Frame rate:** Lua-bound `set_fixed_timestep`, `set_dynamic_timestep`, `set_forced_timestep`, `cap_framerate`,
  `lock_framerate`.
- Resolution / aspect strings: `screen_resolution`, `target_screen_resolution`, `aspect_ratio`, `set_fov`,
  `reference_fov`, `video_widescreen`, `video_letterbox`, `widescreen_zoom`.
- **Data:** `bundles/quick.bundle`, `stream.bundle`; `LinearFile\*.des` + `*.fcl.segs` per level, `data\movies`
  (Bink), `compiled\x360\context.xmb`.
- **Mouse/keyboard:** an input layer with `mouse`, `keyboard` events (shared with the PC build).
- **Single player only.** Also on PC (Steam app 21070, delisted) and PS3. YouTube reference used for lighting:
  "Wanted: Weapons of Fate - Intro & Mission #1" (PC footage).

## Plan

1. ~~Setup~~, ~~codegen~~, ~~first boot~~, ~~Bink~~, lighting (tile-edge lines, lamp glow left).
2. **Frame rate:** timestep / cap functions, `vsync_interval`; bullet time and bullet curving at 60.
3. ~~Render scale~~ (0302; glow / exposure at 3x to compare), launcher + installer, controls (PlayStation prompts, keyboard and mouse from PC binds).

## Lessons from the other ports (apply from day one)

- **Every rewrite of a PC file goes out from a new staging folder; check its size on the PC after.**
- **After an SDK change to the recompiler, run codegen with `--ignore-stamp`.**
- **After the first codegen, run the CMake configure again. After any function .toml change, run codegen by hand
  before building.**
- **Check the renderer DLL's size and date in the build folder before testing.**
- Native renderer patches are re-applied from a clean checkout by `tools\build_native.bat`: no tag bump needed for
  them. OWN_PATCHES only for SDK patches.
- **Test in a fresh Command Prompt** (leftover `BOTS_GFX_*` switches override defaults).
- Delete `Documents\wwof\cache\native` after a renderer change.
- Traces: `timeout /t 8 /nobreak >nul & type nul > trace-now`, then click back into the game; wait before closing.
- Batch files: no parentheses in `rem` lines inside `if (...)` blocks.
- Patch overview for all games: project doc `claude/patches.md`.

## Where things are

| What | Where |
|---|---|
| Project folder | `I:\360-ports\wwof` (was `%USERPROFILE%\source\repos\wwof` until 13 Dec) |
| Game files (extracted disc) | `wwof\wwof-game` |
| Tools | `tools\xexinfo.py` |
| Logs | `out\build\win-amd64-relwithdebinfo\logs` |
| GitHub repository | `thegh0sts/wwof-x360-port` (public; first push 3 Dec 23:00, `de43f07`; launcher workflow in `.github/workflows/launcher.yml`) |
| SDK | ReXGlue v0.10.1 (`bd833a2`) + Skullburglar's SDK patches + `tools/sdk-patches`, own folder `I:\rgsdk\rexglue-src-wwof` (was `C:\rexglue-src-wwof` until 13 Dec) |
| Native renderer | Skullburglar `67aacb28` + `native-plugin/patches` (patched tree: `I:\rgsdk\rexglue-src-wwof\skullburglar\src\gfx\vk`) |
| User data | `Documents\wwof` |

## Commands (x64 Native Tools prompt)

```bat
cd /d I:\360-ports\wwof
tools\build_native.bat
I:\rgsdk\rexglue-src-wwof\rexglue-sdk\out\install\win-amd64\bin\rexgluerd.exe codegen wwof_manifest.toml
rem add --ignore-stamp to codegen after an SDK codegen patch
cmake --preset win-amd64-relwithdebinfo -DCMAKE_PREFIX_PATH=I:/rgsdk/rexglue-src-wwof/rexglue-sdk/out/install/win-amd64
rem after moving the folder: add --fresh once (the build folder's cache keeps the old path)
cmake --build out\build\win-amd64-relwithdebinfo
out\build\win-amd64-relwithdebinfo\wwof.exe --game_data_root=%CD%\wwof-game
rem trace: set BOTS_GFX_TRACE_TEXTURES=1 and add 2> trace.txt
```

## Open questions

- Whether `dieselx.cfg` keys are honoured as-is, and where the Lua timestep / framerate functions land.
- The bundle / .des / .fcl.segs formats.
- Whether the PC input layer (mouse/keyboard) is reachable in the 360 build.
