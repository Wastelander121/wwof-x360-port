# Configurable switches (cvars and renderer environment switches)

Generated 7 Dec 2026 from the patched sources (ReXGlue SDK v0.10.1 + Skullburglar's and our SDK patches, the native
renderer at Skullburglar 67aacb28 + native-plugin/patches, and src/). Cvars go in `wwof.toml` beside wwof.exe or on
the command line (`--name=value`); renderer switches are environment variables (the launcher sets them when it
starts the game). **L** = the launcher already sets it.

## The game's own (src/)

| Cvar | Default | L | What it does |
|---|---|---|---|
| `bink_trace` | `false` |  | Log Bink frame buffers and watch their contents (video flicker) |
| `bink_rewatch` | `true` |  | Re-arm the renderer's write watch on Bink frame buffers when a video opens (fixes flashing videos) |
| `frame_rate` | `60` | L | Frame rate: 30, 60 (original), another limit such as 90 or 120, 0 = uncapped, -1 = the game's  dieselx.cfg |
| `vsync_interval` | `-1` | L |  |
| `menu_quit` | `true` |  | QUIT GAME (HOLD) under SELECT on the title menu: holding B for a second closes the game |
| `mouse_look` | `true` |  | Mouse look: turn the camera directly (off: the SDK's mouse moves the right stick instead) |
| `mouse_look_scale` | `0.03` |  | Mouse look: degrees the camera turns per mouse count at mnk_sensitivity 1 |
| `mouse_look_flip_x` | `false` |  | Mouse look: turn the other way left and right |
| `mouse_invert` | `false` | L | Mouse look: moving the mouse up looks down |
| `mouse_look_deadzone` | `0.25` |  | Mouse on the right stick (turret): the smallest push for any movement (past the game's dead zone) |
| `mouse_look_full_speed` | `2500.0` |  | Mouse on the right stick (turret): counts a second for a full push at mnk_sensitivity 1 |
| `mouse_curve_range` | `400.0` |  | Curving a bullet (RB held): mouse counts for the arc's full bend at mnk_sensitivity 1 |
| `mouse_curve_release` | `300.0` |  | Curving a bullet: ms the arc's stick stays after RB is let go (the game reads it to shoot) |
| `gyro_aim` | `0` | L | Gyro aiming with a controller that has a gyro: 0 off, 1 always, 2 while aiming (left trigger held). Needs --pad_gyro |
| `gyro_sensitivity` | `1.0` | L | Gyro aiming speed: 1 turns the view as far as the controller turns |
| `gyro_invert` | `false` | L | Gyro aiming: tilting the controller up looks down |
| `cheat_health_improvement` | `false` | L | Gameplay Enhancement Health Improvement always on (achievements are disabled while on) |
| `cheat_super_weapons` | `false` | L | Gameplay Enhancement Super Weapons always on (achievements are disabled while on) |
| `cheat_unlimited_ammo` | `false` | L | Gameplay Enhancement Unlimited Ammo always on (achievements are disabled while on) |
| `cheat_unlimited_adrenaline` | `false` | L | Gameplay Enhancement Unlimited Adrenaline always on (achievements are disabled while on) |
| `cheat_one_shot_one_kill` | `false` | L | Gameplay Enhancement One Shot One Kill always on (achievements are disabled while on) |
| `cheat_unlock_all` | `false` | L | Every Gameplay Enhancement unlocked in the game's menus (characters, game modes, Cinematic Mode, the pause menu's), as if every code were entered; not saved to the profile |
| `combat_music` | `true` | L | The level's combat music during fights (false: the level's exploration music keeps playing) |
| `player_character` | `game` | L | Play as: `game` (the game's choice), `sloan`, `arana`, `cathy` or `spider` (Spider's henchman) |
| `discord_presence` | `true` | L | Show the act you're playing on your Discord profile while Discord is running |
| `discord_app_id` | `"1581953394128592898"` |  | The Discord application the activity is shown as (its Application ID); empty: no activity |
| `pad_prompts` | `"auto"` | L | Button prompts: auto (PlayStation buttons with a PlayStation pad, keys with keyboard and mouse), xbox,  playstation, keyboard |
| `pad_prompts_active` | `0` |  | The buttons the prompts show now, 0 Xbox, 1 PlayStation, 2 keyboard; set by the game for the renderer |
| `achievement_popups` | `true` | L | Show the achievement unlocked popup |
| `show_fps` | `false` | L | Show a small frame rate counter in the corner (native renderer) |
| `show_fps_detail` | `false` | L | With show_fps: also frame time, GPU, CPU and memory (native renderer) |
| `brightness` | `1.0` | L | Picture brightness, native renderer (1 = the game's) |
| `tracy` | `false` |  | Start the Tracy profiler so a Tracy 0.13.1 viewer can connect |

## SDK cvars that apply to this game

Left out: the SDK's own Xenos / Vulkan / D3D12 renderer settings (categories GPU, GPU/*, UI/D3D12; the game draws with
the native renderer, which doesn't read them), codegen and console commands.

| Category | Cvar | Default | L | What it does |
|---|---|---|---|---|
| Audio | `audio_maxqframes` | `8` | L |  |
| Audio | `audio_worker_high_priority` | `true` |  | Run the Audio Worker thread (which runs the game's audio callback, its mixer) at the highest normal priority,  so other busy threads (shader compiles at startup, the game thread) can't starve it into underruns. |
| Audio | `audio_mute` | `false` |  | Mute audio output |
| Audio | `ffmpeg_verbose` | `false` |  | Verbose FFmpeg output (debug and above) |
| Clock | `clock_no_scaling` | `false` |  | Disable clock scaling (inverted: false = scaling enabled) |
| Clock | `clock_source_raw` | `false` |  | Use raw clock source without scaling |
| Log | `log_level` | `"info"` |  | Global log level: trace, debug, info, warn, error, critical, off |
| Log | `log_file` | `""` |  | Log file path (empty = auto sequential naming) |
| Log | `log_verbose` | `false` |  | Enable verbose logging (sets level to trace) |
| Log | `log_noisy` | `false` |  | Enable noisy/high-frequency log macros |
| Log | `log_flush_interval` | `0` |  | Periodic flush interval in seconds (0 = off) |
| Perf | `perf_log_csv` | `""` |  | Path to write per-frame CSV log (empty = disabled) |
| Filesystem | `dump_source` | `""` |  | Specifies the file to dump from |
| Filesystem | `dump_path` | `""` |  | Specifies the directory to dump files to |
| Filesystem | `allow_game_relative_writes` | `false` |  | Not useful to non-developers. Allows code to write to paths  relative to game://. Used for  generating test data to compare with original hardware. |
| Input | `input_backend` | `"sdl"` |  | Input backend: sdl, xinput, or none (no controllers: keyboard and mouse only) |
| Input | `pad_gyro` | `false` | L | Turn on the gyro of controllers that have one (SDK patch 0043; DualShock 4, DualSense, Switch Pro) |
| Input | `shared_pads` | `true` |  |  |
| Input | `guide_button` | `false` |  | Enable guide button pass-through |
| Input | `vibration` | `true` | L | Enable controller vibration |
| Input | `left_stick_deadzone_percentage` | `0.0` | L | Deadzone applied to the left stick, as a fraction of its range |
| Input | `right_stick_deadzone_percentage` | `0.0` | L | Deadzone applied to the right stick, as a fraction of its range |
| Input | `mnk_mode` | `false` | L | Enable keyboard/mouse controller emulation |
| Input | `mnk_mouse` | `false` | L | Use the mouse for the right stick. Off means the right stick comes  from the keybind_rstick_* keys only |
| Input | `mnk_sensitivity` | `1.0` | L | Mouse sensitivity for right stick |
| Input | `mnk_mouse_deadzone` | `0.0` |  | Stick deflection any mouse movement starts at (0-0.9): set it to the  game's stick dead zone so small movements still turn the camera |
| Input | `mnk_mouse_curve` | `1.0` |  | Mouse response exponent past the dead zone: 1 linear, below 1 faster  small movements, above 1 finer small movements |
| Input/Keybinds/Controller | `keybind_a` | `"Semicolon,Space"` |  | A button |
| Input/Keybinds/Controller | `keybind_b` | `"Quote,Backspace"` |  | B button |
| Input/Keybinds/Controller | `keybind_x` | `"L"` |  | X button |
| Input/Keybinds/Controller | `keybind_y` | `"P"` |  | Y button |
| Input/Keybinds/Controller | `keybind_left_trigger` | `"Q,I"` |  | Left trigger |
| Input/Keybinds/Controller | `keybind_right_trigger` | `"E,O"` |  | Right trigger |
| Input/Keybinds/Controller | `keybind_left_shoulder` | `"1"` |  | Left shoulder |
| Input/Keybinds/Controller | `keybind_right_shoulder` | `"3"` |  | Right shoulder |
| Input/Keybinds/Controller | `keybind_lstick_up` | `"W"` |  | Left stick up |
| Input/Keybinds/Controller | `keybind_lstick_down` | `"S"` |  | Left stick down |
| Input/Keybinds/Controller | `keybind_lstick_left` | `"A"` |  | Left stick left |
| Input/Keybinds/Controller | `keybind_lstick_right` | `"D"` |  | Left stick right |
| Input/Keybinds/Controller | `keybind_lstick_press` | `"F"` |  | Left stick press |
| Input/Keybinds/Controller | `keybind_rstick_up` | `"Up"` |  | Right stick up |
| Input/Keybinds/Controller | `keybind_rstick_down` | `"Down"` |  | Right stick down |
| Input/Keybinds/Controller | `keybind_rstick_left` | `"Left"` |  | Right stick left |
| Input/Keybinds/Controller | `keybind_rstick_right` | `"Right"` |  | Right stick right |
| Input/Keybinds/Controller | `keybind_rstick_press` | `"K"` |  | Right stick press |
| Input/Keybinds/Controller | `keybind_dpad_up` | `"Shift+Up"` |  | D-pad up |
| Input/Keybinds/Controller | `keybind_dpad_down` | `"Shift+Down"` |  | D-pad down |
| Input/Keybinds/Controller | `keybind_dpad_left` | `"Shift+Left"` |  | D-pad left |
| Input/Keybinds/Controller | `keybind_dpad_right` | `"Shift+Right"` |  | D-pad right |
| Input/Keybinds/Controller | `keybind_back` | `"Z,Tab"` |  | Back button |
| Input/Keybinds/Controller | `keybind_start` | `"X,Return"` |  | Start button |
| Input/Keybinds/Controller | `keybind_guide` | `""` |  | Guide button |
| Input/Keybinds/Controller | `keybind_walk` | `""` |  | Walk: while held, the left-stick keys push the stick only part way (mnk_walk_scale) |
| Input | `mnk_walk_scale` | `0.4` |  | How far the left-stick keys push the stick while walking |
| Input | `mnk_passthrough` | `false` |  | Surface raw keystrokes to the title instead of emulating a pad, for  titles that read a USB keyboard. Enables the device on its own |
| Input | `hid_mappings_file` | `"gamecontrollerdb.txt"` |  | Path to SDL gamecontroller mappings file |
| crt | `rexcrt_heap_enable` | `false` |  | Enable o1heap-backed CRT heap for RtlAllocateHeap/Free/Size/ReAlloc |
| crt | `rexcrt_heap_size_mb` | `256` |  | Heap size in megabytes |
| Kernel | `license_mask` | `0` |  | Set license mask for activated content |
| Kernel | `user_country` | `103` |  | User's country ID |
| Kernel | `headless` | `false` |  | Don't display any UI, using defaults for prompts as needed |
| Kernel | `user_language` | `1` | L | User's language ID |
| Kernel | `kernel_pix` | `false` |  | Enable PIX debugging support |
| Kernel | `log_high_frequency_kernel_calls` | `false` |  | Log kernel calls with the kHighFrequency tag |
| Kernel | `cl` | `""` |  | Specify additional command-line provided to guest |
| Kernel | `kernel_debug_monitor` | `false` |  | Enable debug monitor |
| Kernel | `kernel_cert_monitor` | `false` |  | Enable cert monitor |
| Runtime | `game_data_root` | `""` |  | Override game data path |
| Runtime | `user_data_root` | `""` |  | Override user data path |
| Runtime | `update_data_root` | `""` |  | Override update data path |
| Runtime | `cache_root` | `""` |  | Override shader cache path |
| Runtime | `metadata_root` | `""` |  | Override metadata path |
| Profile | `user_xuid` | `""` |  |  |
| Profile | `user_gamertag` | `""` |  | Profile gamertag (empty: "User") |
| Profile | `user_signin_live` | `false` |  | Report the profile as signed in to Xbox LIVE with multiplayer privileges |
| Memory | `writable_code_segments` | `false` |  | Enables a program to write to its own code segments in memory |
| Memory | `protect_zero` | `true` |  | Protect the zero page from reads and writes |
| Memory | `protect_on_release` | `false` |  | Protect released memory to prevent accesses |
| Memory | `scribble_heap` | `false` |  | Scribble 0xCD into all allocated heap memory |
| Netplay | `netplay_slot` | `-1` |  |  |
| Netplay | `netplay_address` | `""` |  | IPv4 address other instances reach this one at (empty: primary interface) |
| Netplay | `netplay_peers` | `""` |  | Comma-separated hosts that also get system link broadcasts (for networks  that drop broadcast, e.g. a VPN) |
| Netplay | `netplay_trace` | `false` |  | Log XNet / socket activity |
| Kernel | `ignore_thread_priorities` | `true` |  | Ignores game-specified thread priorities |
| Kernel | `ignore_thread_affinities` | `true` |  | Ignores game-specified thread affinities |
| UI/Presenter | `host_present_from_non_ui_thread` | `true` |  | Allow presentation from non-UI thread |
| UI/Presenter | `present_letterbox` | `true` |  | Enable letterboxing for non-native aspect ratios |
| UI/Presenter | `present_safe_area_x` | `90` |  | Horizontal safe area percentage (0-100) |
| UI/Presenter | `present_safe_area_y` | `90` |  | Vertical safe area percentage (0-100) |
| UI/Presenter | `present_effect` | `"bilinear"` | L | Guest output effect: bilinear, cas, fsr, fsr2, fsr3 |
| UI/Presenter | `present_cas_additional_sharpness` | `rex::ui::Presenter::GuestOutputPaintConf` |  | Additional CAS sharpness in [0, 1] |
| UI/Presenter | `present_fsr_max_upsampling_passes` | `rex::ui::Presenter::GuestOutputPaintConf` |  | Maximum chained FSR EASU passes |
| UI/Presenter | `present_fsr_sharpness_reduction` | `rex::ui::Presenter::GuestOutputPaintConf` |  | FSR RCAS sharpness reduction in stops |
| UI/Presenter | `present_fsr_quality_mode` | `"auto"` |  | Temporal FSR quality mode: auto, nativeaa, quality, balanced, performance, ultra_performance |
| UI/Presenter | `present_dither` | `false` |  | Enable output dithering in the final present pass |
| UI/Presenter | `present_allow_overscan_cutoff` | `false` |  | Allow overscan cutoff based on safe area settings |
| UI/Vulkan | `vulkan_require_fragment_stores_and_atomics` | `true` |  | Deprecated and ignored for parity; fragmentStoresAndAtomics is always  required for Vulkan GPU emulation |
| UI/Vulkan | `vulkan_require_vertex_pipeline_stores_and_atomics` | `true` |  | Deprecated and ignored for parity; vertexPipelineStoresAndAtomics is always  required for Vulkan GPU emulation |
| UI/Vulkan | `vulkan_require_geometry_shader` | `!REX_PLATFORM_MAC` |  | Require geometryShader support for Vulkan GPU emulation (disable to allow  fallback primitive emulation paths) |
| UI/Vulkan | `vulkan_require_fill_mode_non_solid` | `!REX_PLATFORM_MAC` |  | Require fillModeNonSolid support for Vulkan GPU emulation (disable to  allow fallback to solid fill for line/point polygon modes) |
| UI/Vulkan | `vulkan_log_debug_messages` | `true` |  | Log Vulkan debug messages |
| UI/Presenter | `present_render_pass_clear` | `true` |  | Clear render pass during presentation |
| UI/Vulkan | `vulkan_allow_present_mode_immediate` | `true` |  | Allow immediate present mode (no vsync) |
| UI/Vulkan | `vulkan_allow_present_mode_mailbox` | `true` |  | Allow mailbox present mode (triple buffering) |
| UI/Vulkan | `vulkan_allow_present_mode_fifo_relaxed` | `true` |  | Allow FIFO relaxed present mode |
| UI/Vulkan | `vulkan_validation_enabled` | `false` |  | Enable Vulkan validation layers |
| UI/Vulkan | `vulkan_device` | `-1` |  | Vulkan device index (-1 for auto selection) |
| UI/Vulkan | `vulkan_prefer_geometry_shader` | `true` |  | Prefer physical devices supporting geometryShader when auto-selecting |
| UI/Vulkan | `vulkan_prefer_fragment_stores_and_atomics` | `true` |  | Prefer physical devices supporting fragmentStoresAndAtomics when auto-selecting |
| UI/Vulkan | `vulkan_prefer_vertex_pipeline_stores_and_atomics` | `true` |  | Prefer physical devices supporting vertexPipelineStoresAndAtomics when  auto-selecting |
| UI/Vulkan | `vulkan_prefer_fill_mode_non_solid` | `true` |  | Prefer physical devices supporting fillModeNonSolid when auto-selecting |
| UI/Window | `window_width` | `0` | L | Window width in logical pixels (0 = use app default) |
| UI/Window | `window_height` | `0` | L | Window height in logical pixels (0 = use app default) |
| UI/Window | `fullscreen` | `true` | L | Start the window in fullscreen mode |
| UI/Window | `fullscreen_exclusive` | `false` |  | Switch the display mode in fullscreen instead of going  borderless at the desktop mode |
| UI/Window | `monitor` | `0` |  | Monitor index to display on (0 = default, 1 = primary, 2 =  second monitor, etc.) |
| UI/Window | `video_driver` | `""` |  | SDL video driver to use, such as "wayland" or "x11". Empty picks  SDL's default for the session |
| Display | `video_mode_width` | `1280` | L | Guest video mode width in pixels |
| Display | `video_mode_height` | `720` | L | Guest video mode height in pixels |
| Display | `resolution` | `""` | L | Common resolution preset for both guest video mode and window (for  example: 720p, 1080p, 1440p, 4k, 1280x720) |
| Display | `video_mode_refresh_rate` | `60.0` |  | Guest video mode refresh rate in Hz |

## Native renderer environment switches

Read by the renderer the game uses (native-plugin/CMakeLists.txt's sources). Most are diagnostics; see the comment
where each is read (`grep -rn NAME` in the patched Skullburglar tree) for what it does.

`BOTS_CAPTURE_BURST`, `BOTS_CAPTURE_BURST_DIR`, `BOTS_CP_PACKETS`, `BOTS_DEBUG_PIXEL_FRACTION`, `BOTS_DRAW_PROFILE`, `BOTS_DRAW_TRACE`, `BOTS_DRAW_TRACE_FRAMES`, `BOTS_DUMP_7E3`, `BOTS_DUMP_ALPHA`, `BOTS_DUMP_DRAW`, `BOTS_DUMP_RAW`, `BOTS_DUMP_RESOLVES`, `BOTS_DUMP_RESOLVES_AT`, `BOTS_DUMP_SCALE`, `BOTS_DUMP_SPIRV`, `BOTS_GFX_3D_RUNS`, `BOTS_GFX_BASE_LEVEL_ONLY`, `BOTS_GFX_C2D_DEPTH_BIAS`, `BOTS_GFX_C2D_FAR`, `BOTS_GFX_C2D_SWAP_RB`, `BOTS_GFX_CACHE_SAVE_SLEEP_MS`, `BOTS_GFX_CAPTURE`, `BOTS_GFX_CAPTURE_DIR`, `BOTS_GFX_CAPTURE_FRAMES`, `BOTS_GFX_COLOR_TO_DEPTH`, `BOTS_GFX_DECAL_DEPTH_SLACK`, `BOTS_GFX_DECODE_BC`, `BOTS_GFX_DEPTH_BIAS_SCALE`, `BOTS_GFX_DEPTH_TILE_SWAP`, `BOTS_GFX_DRAW_MEMO`, `BOTS_GFX_DUMMY_DEPTH`, `BOTS_GFX_DUMP_MAX`, `BOTS_GFX_DUMP_TEXTURES`, `BOTS_GFX_DYNAMIC_STATE`, `BOTS_GFX_FAST_PM4`, `BOTS_GFX_FORCE_ANISO` (L), `BOTS_GFX_FXAA` (L), `BOTS_GFX_HOIST_DIAG`, `BOTS_GFX_HOIST_UPLOADS`, `BOTS_GFX_HOT_MAX_DRAWS`, `BOTS_GFX_HOT_PAGES`, `BOTS_GFX_INDEX_FLAT`, `BOTS_GFX_INDEX_HEAP`, `BOTS_GFX_LAZY_RAW_DEPTH`, `BOTS_GFX_LOG_SKIPS`, `BOTS_GFX_MAX_ANISO`, `BOTS_GFX_MSAA_OFF`, `BOTS_GFX_NDC_NUDGE`, `BOTS_GFX_NESTED_DRAWS` (L), `BOTS_GFX_NO_BLEND`, `BOTS_GFX_NO_PRESENT`, `BOTS_GFX_NO_TEXTURE_POOL`, `BOTS_GFX_OCCLUSION`, `BOTS_GFX_PASS_MERGE`, `BOTS_GFX_PIPELINE_CACHE`, `BOTS_GFX_PIPELINE_THREADS`, `BOTS_GFX_PLAIN_UPSCALE`, `BOTS_GFX_PRECOMPILE`, `BOTS_GFX_PS_CONTRACTION`, `BOTS_GFX_PUSH_DESCRIPTORS`, `BOTS_GFX_RECORD_THREAD` (L), `BOTS_GFX_RELOAD_HASH`, `BOTS_GFX_RENDER_SCALE` (L), `BOTS_GFX_RESOLVE_EXACT`, `BOTS_GFX_RESOLVE_GPU_WRITTEN`, `BOTS_GFX_RESOLVE_KEEP_FRAMES`, `BOTS_GFX_SCALED_DEPTH_WEIGHTS`, `BOTS_GFX_SCALED_HALF_PIXEL`, `BOTS_GFX_SHADER_AT_DRAW`, `BOTS_GFX_SMAA` (L), `BOTS_GFX_SMALL_WRITEBACK`, `BOTS_GFX_SMALL_WRITEBACK_MAX`, `BOTS_GFX_STATS_FRAMES` (L), `BOTS_GFX_STREAM_DIAG`, `BOTS_GFX_TEXTURE_CACHE_MB`, `BOTS_GFX_TEXTURE_EVICT_FRAMES`, `BOTS_GFX_TEXTURE_IDLE_SECONDS`, `BOTS_GFX_TEXTURE_INDEX`, `BOTS_GFX_TIGHT_MEMORY`, `BOTS_GFX_TILED_ATLAS_FIT`, `BOTS_GFX_TRACKER_MEMO`, `BOTS_GFX_UNIFIED_MEMORY`, `BOTS_GFX_UPLOAD_WORKER` (L), `BOTS_GFX_UPLOAD_WORKER_MIN_KB`, `BOTS_GFX_UPSCALE`, `BOTS_GFX_VFETCH_ANY_TYPE`, `BOTS_GFX_VFETCH_TRACE`, `BOTS_GFX_VS_CONTRACTION`, `BOTS_GFX_WARMUP_THREADS`, `BOTS_GFX_WORKER` (L), `BOTS_GFX_ZERO_COPY`, `BOTS_GPU_TIMING`, `BOTS_HITCH_MS`, `BOTS_HYBRID_DROP_LOG`, `BOTS_HYBRID_DUAL_DIR`, `BOTS_HYBRID_DUAL_EVERY`, `BOTS_HYBRID_DUAL_RAMP`, `BOTS_HYBRID_DUAL_SETTLE`, `BOTS_HYBRID_DUAL_WAIT`, `BOTS_HYBRID_FILL_AT_RESOLVE`, `BOTS_HYBRID_FILL_KEEP`, `BOTS_HYBRID_GROUND_Z`, `BOTS_HYBRID_QUAD_STRIDES`, `BOTS_MALLOC_TRIM`, `BOTS_N1_BOOT_SPREAD`, `BOTS_N1_BOOT_WAIT_S`, `BOTS_N1_BUDGET`, `BOTS_N1_CACHE`, `BOTS_N1_CLEAR`, `BOTS_N1_COOKED`, `BOTS_N1_DAMAGE_TEX`, `BOTS_N1_EVICT_GAP_S`, `BOTS_N1_FADE`, `BOTS_N1_GRADE_PREWARM`, `BOTS_N1_HITCH_MS`, `BOTS_N1_HITCH_WINDOW_S`, `BOTS_N1_HOLD_IN_DRAW`, `BOTS_N1_LOAD_MS`, `BOTS_N1_LOG`, `BOTS_N1_PORT_UNTIL_READY`, `BOTS_N1_PRELOAD_HOLD_S`, `BOTS_N1_SCENE_CAMERA`, `BOTS_N1_SCENE_WAIT_MS`, `BOTS_N1_TEST_REMAKES`, `BOTS_N1_THREADS`, `BOTS_NO_DIALOGS`, `BOTS_NULL_TEXTURE_WHITE`, `BOTS_PROMPT_TRACE`, `BOTS_REPLAY_READ`, `BOTS_RESOLVE_K8_ALPHA`, `BOTS_SCENEFEED_DIR`, `BOTS_SKIP_DRAWS`, `BOTS_TEST_N1_FAIL`, `BOTS_TEST_RENDERER_FAIL`, `BOTS_TRACE_PROBE`, `BOTS_TRACE_RENDERING`, `BOTS_TRACE_SIGNS`, `BOTS_GFX_INVALIDATION_PAGES`
