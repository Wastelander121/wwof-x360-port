<img width="1672" height="941" alt="WANTED_ Weapons of Fate" src="https://github.com/user-attachments/assets/bf416852-fa22-4f5d-994d-2c83e6a49b64" />

# Wanted: Weapons of Fate — Xbox 360 recompilation

A native Windows port of *Wanted: Weapons of Fate* (GRIN / Warner Bros. Interactive Entertainment, 2009; Xbox 360
version, title ID `575207DA`). It is made by statically recompiling the game's PowerPC code to C++ with the
[ReXGlue SDK](https://github.com/rexglue/rexglue-sdk), and it is drawn with [Skullburglar](https://github.com/nlwstein/skullburglar)'s
native Vulkan renderer.

**No game files are included.** You need your own copy of the Xbox 360 disc. Everything here is our own code, patches,
tools and art.

**Status: early (0.1.4).** It boots and plays the menus, the Bink videos and the tutorial with the
native renderer, with no recompiler errors. The deferred lighting now matches footage of the original. The whole
campaign hasn't been played through yet, so expect problems further in. [docs/HANDOFF.md](docs/HANDOFF.md) has the
detailed state of the work.

## Features

- **Native renderer**, with the game's deferred lighting working (its depth restore into EDRAM, the light volumes and
  auto-exposure).
- **Render scales** of 1.5×, 2× and 3× (1920×1080, 2560×1440 and 3840×2160 from the game's 1280×720). They work, but
  they are still being checked against 1× (glow and exposure at higher scales).
- **Frame rate:** 60 (the game's own setting), uncapped, or 30. The setting overrides `vsync_interval` in the game's
  `dieselx.cfg` (`src/frame_rate.cpp`).
- **Brightness:** the game's own slider works, and `brightness` in `wwof.toml` adds to it.
- An FPS counter, achievements with pop-ups, and a crash handler.
- **Launcher and installer** (`installer/`, work in progress). Pick your disc image (or a folder you already extracted
  it into) and it builds the game on your PC; after that it shows the settings and **Play**. Settings are written into
  `wwof.toml` beside the game, so you can also edit them there. A change made in the file stays until you change that
  setting in the launcher.

Not done yet: a full playthrough, a check that gameplay speed is right at 60 FPS and uncapped (bullet time, bullet
curving, cover moves, cutscene sync), keyboard and mouse, and PlayStation button prompts.

## For players

There's no release yet. When there is one, it works like the author's other ports: run `WantedWeaponsOfFate.exe` and
choose your Xbox 360 ISO of the game. It then reads the disc, installs the C++ build tools if needed, recompiles and
builds the game, and makes a desktop shortcut. After that it opens the settings screen with **Play**. Running it again
resumes where it stopped. To build the launcher yourself, see [installer/README.md](installer/README.md).

Requirements: 64-bit Windows 10/11, a GPU with up-to-date Vulkan drivers, several GB of disk for the build tools and
the game, and your own copy of the game.

## For developers

### What you need

- Windows with Visual Studio 2022 or newer (the C++ desktop workload with Clang, CMake and Ninja), git and Python 3.
- The game's disc contents extracted into `wwof-game\`, with `default.xex`, `bundles\` and `LinearFile\`.
  `wwof-game\` is ignored by git.

### Building

From an *x64 Native Tools Command Prompt for VS*:

```bat
rem 1. The ReXGlue SDK v0.10.1 with our patches, and the native renderer with its patches
rem    (once, and again whenever a patch changes). Built in this project's own folder, C:\rexglue-src-wwof (or I:\rgsdk\rexglue-src-wwof if it exists).
tools\build_native.bat

rem 2. Generate the C++ from the XEX, then build the game.
C:\rexglue-src-wwof\rexglue-sdk\out\install\win-amd64\bin\rexgluerd.exe codegen wwof_manifest.toml
cmake --preset win-amd64-relwithdebinfo -DCMAKE_PREFIX_PATH=C:/rexglue-src-wwof/rexglue-sdk/out/install/win-amd64
cmake --build out\build\win-amd64-relwithdebinfo

rem 3. Run.
out\build\win-amd64-relwithdebinfo\wwof.exe --game_data_root=%CD%\wwof-game --gpu_plugin native
```

The build copies the renderer (`rexgpu-nativerd.dll`) next to `wwof.exe`. Logs go to `logs\wwof_NNN.log` in the build
folder. After a renderer change, delete `Documents\wwof\cache\native`, and check that the renderer DLL in the build
folder is the new one: a failed `build_native` can leave CMake using an older SDK.

Useful options:

- `--vsync_interval=0` (uncapped), `=1` (60 FPS) or `=2` (30 FPS)
- `--show_fps=true`
- `--brightness=1.2`
- `--achievement_popups=false`

Renderer switches are environment variables:

- `BOTS_GFX_RENDER_SCALE=2`
- `BOTS_GFX_FXAA=1` or `BOTS_GFX_SMAA=1`
- `BOTS_GFX_FORCE_ANISO=16`
- `BOTS_GFX_TRACE_TEXTURES=1` (a draw and resolve trace, with `2> trace.txt`)
- `BOTS_DUMP_RESOLVES=resdump` with `BOTS_DUMP_RESOLVES_AT=key`, which makes F9 dump the frame's resolves

The launcher sets these from its settings (`installer/wwof_launcher.py`). Test in a fresh Command Prompt, so that no
leftover switches are still set.

### Layout

| Path | What it is |
|---|---|
| `src/` | The game app on the SDK: the frame rate hook (`frame_rate.cpp`), the Bink frame-buffer fix (`bink_trace.cpp`), achievements, crash handler, version log |
| `tools/sdk-patches/` | Our patches to the ReXGlue SDK (shared with the other ports, plus `0039`: exception-handling funclet sizes) |
| `native-plugin/patches/` | Our patches to Skullburglar's renderer: the patches shared with the other ports, and WWOF's own from `0300` (colour-to-depth transfer for the lighting, raw float dumps, half-pixel placement at render scale) |
| `tools/` | SDK build scripts, `gapscan.py` (finds function starts the analysis misses), `xexinfo.py` |
| `installer/` | The launcher and installer (Python, packed with PyInstaller) |
| `default_functions*.toml`, `wwof_manifest.toml` | Codegen configuration |
| `generated/rexglue.cmake` | The build glue for the generated code (the code itself, `generated/default/`, comes from your XEX and isn't committed) |
| `docs/HANDOFF.md` | Working notes: findings, decisions, test results, what's next |

## Credits and licences

This project is under the GNU GPL v3 ([LICENSE](LICENSE)).

- [ReXGlue SDK](https://github.com/rexglue/rexglue-sdk): the recompiler and runtime, built on the Xenia emulator's
  work.
- [Skullburglar](https://github.com/nlwstein/skullburglar) by nlwstein: the native Vulkan renderer, SDK patches and
  crash reporting (BSD 3-Clause, [licenses/skullburglar-LICENSE.txt](licenses/skullburglar-LICENSE.txt)).
- AMD FidelityFX: FSR 1 and CAS in the presenter.
- The launcher, build scripts and shared patches come from this author's
  [007: Quantum of Solace](https://github.com/thegh0sts/007-QOS-X360-PORT),
  [Eat Lead](https://github.com/thegh0sts/EAT-LEAD-X360-PORT) and
  [The Bourne Conspiracy](https://github.com/thegh0sts/bourne-conspiracy-x360-recomp) ports.

*Wanted: Weapons of Fate* is a trademark of its owners. This project is not affiliated with or endorsed by Warner
Bros. Interactive Entertainment, GRIN, Universal Pictures or Microsoft.
