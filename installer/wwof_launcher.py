"""
Wanted: Weapons of Fate - PC launcher.

Shows the installer if the game isn't installed yet; otherwise a settings screen and a Play button.
On Play it writes the launcher's settings into wwof.toml (beside wwof.exe) and starts wwof.exe with the
native renderer's environment settings. None of the game's files are changed.

Settings are saved in %LOCALAPPDATA%\\WantedWeaponsOfFatePC\\settings.json.
Adapted from the 007: Quantum of Solace port's launcher (thegh0sts/007-QOS-X360-PORT, 0.2.8), cut to one
program, itself from the Eat Lead and The Bourne Conspiracy ports' launchers.
"""

import json
import mmap
import os
import re
import shutil
import subprocess
import threading
import time
import types
import urllib.request
import webbrowser
import zipfile
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import editions
import launcher_text
import xex_achievements
from launcher_text import tr, tr_label
from wwof_installer import (ACCENT, ACCENT_HOVER, APP_NAME, BG, EDGE, WARN, KNOB, TROUGH, GROUND_TOP, ON_GROUND, ON_GROUND_DIM, TAB_OFF,
                           TAB_OFF_HOVER, UNLIT, UNLIT_HOVER, GroundBar, PosterHeader, IS_WINDOWS, SlimScrollbar,
                           clean_env, data_home, desktop_dir, dropdown, DIM,
                           exe_name, FG, HEAD_FONT, LAUNCHER_HOME, ON_ACCENT, open_path, plugin_glob, TITLE_FONT, TITLE_TEXT,
                           InstallView, install_info_path, make_root, start_game, supported_editions)

VERSION = "0.1.5"
# The last launcher version that changed the game itself: installs built before it are asked to rebuild.
GAME_VERSION = "0.1.5"
RELEASES_API = "https://api.github.com/repos/thegh0sts/wwof-x360-port/releases/latest"
RELEASES_URL = "https://github.com/thegh0sts/wwof-x360-port/releases/latest"
# The release file "Download and update" fetches: the Windows launcher, or the Linux one (the GitHub workflow's
# WantedWeaponsOfFate-linux-x86_64, one program like the .exe).
UPDATE_ASSET = "WantedWeaponsOfFate.exe" if IS_WINDOWS else "WantedWeaponsOfFate-linux-x86_64"
SETTINGS_PATH = LAUNCHER_HOME / "settings.json"
PANEL = "#1d160d"  # the card the settings sit on (wwof_installer.PANEL)

TABS = ("Game setup", "Display", "Graphics", "Audio", "Controls", "Saves", "Achievements", "Credits")
# The Credits tab: (name, what it gave the port, website or None). Names aren't translated; the texts are.
CREDITS = [
    ("ReXGlue SDK", "The recompiler and runtime that turn the Xbox 360 game into a PC program, built from the Xenia "
                    "emulator.", "https://github.com/rexglue/rexglue-sdk"),
    ("Skullburglar", "The native Vulkan renderer and SDK performance patches. BSD 3-Clause licence.",
     "https://github.com/nlwstein/skullburglar"),
    ("Xenia", "The Xbox 360 emulator the SDK's runtime comes from.", "https://xenia.jp"),
    ("AMD FidelityFX", "FSR 1 upscaling and CAS sharpening.", "https://gpuopen.com"),
    ("Launcher", "Adapted from this author's 007: Quantum of Solace, Eat Lead and The Bourne Conspiracy ports.", None),
]
# The game's languages -> XLanguage ids (--user_language). Which of them a disc has: editions/<disc>/disc.json.
LANGUAGES = {name: lang[2] for name, lang in editions.LANGUAGES.items()}  # game language -> XLanguage id

RESOLUTIONS = ["Original (720p)", "1080p", "1440p", "4K"]
# Display mode, one selector (user, 7 Dec 18:01; a Fullscreen switch and a Borderless / Exclusive choice before):
# Fullscreen switches the display itself to the output resolution (the SDK's fullscreen_exclusive, at the screen's
# best refresh rate for it); Borderless covers the screen with a window at the desktop's own display mode (fast
# Alt+Tab, overlays work, the output resolution scaled to the screen; what "Fullscreen" was until 7 Dec); Windowed is
# a window sized to the output resolution (shrunk to fit the screen).
DISPLAY_MODES = ["Fullscreen", "Borderless", "Windowed"]
# Field of view (src/fov.cpp --fov_scale, 11 Dec): every camera's angle times this, so aiming zoom and cutscenes keep
# their changes in proportion.
FOV_SCALES = ["1.0", "1.1", "1.2", "1.3", "1.4"]
# Aiming zoom (src/fov.cpp --aim_zoom, 12 Dec): how much of the game's aiming zoom is kept.
AIM_ZOOMS = ["0.0", "0.5", "0.75", "1.0", "1.25", "1.5"]


def monitor_count():
    """How many screens Windows has (SM_CMONITORS); 1 elsewhere or if it can't tell."""
    try:
        import ctypes
        return max(1, int(ctypes.windll.user32.GetSystemMetrics(80)))
    except (AttributeError, OSError, ValueError):
        return 1


_GPUS = None
_GPU_DETAILS = []  # per card, in Vulkan's order: (name, VkPhysicalDeviceType, video memory in bytes)


def vulkan_gpus():
    """The graphics cards' names in Vulkan's order: the SDK's vulkan_device index is a position in this list. Asked
    of the Vulkan loader (vulkan-1.dll / libvulkan.so.1) through ctypes, once; [] if there's no Vulkan."""
    global _GPUS
    if _GPUS is not None:
        return _GPUS
    _GPUS = []
    try:
        import ctypes

        class InstanceInfo(ctypes.Structure):  # VkInstanceCreateInfo
            _fields_ = [("sType", ctypes.c_int), ("pNext", ctypes.c_void_p), ("flags", ctypes.c_uint32),
                        ("pApplicationInfo", ctypes.c_void_p), ("enabledLayerCount", ctypes.c_uint32),
                        ("ppEnabledLayerNames", ctypes.c_void_p), ("enabledExtensionCount", ctypes.c_uint32),
                        ("ppEnabledExtensionNames", ctypes.c_void_p)]
        vk = ctypes.WinDLL("vulkan-1.dll") if IS_WINDOWS else ctypes.CDLL("libvulkan.so.1")
        vk.vkCreateInstance.restype = ctypes.c_int
        vk.vkCreateInstance.argtypes = [ctypes.POINTER(InstanceInfo), ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
        vk.vkEnumeratePhysicalDevices.restype = ctypes.c_int
        vk.vkEnumeratePhysicalDevices.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint32), ctypes.c_void_p]
        vk.vkGetPhysicalDeviceProperties.restype = None
        vk.vkGetPhysicalDeviceProperties.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        vk.vkGetPhysicalDeviceMemoryProperties.restype = None
        vk.vkGetPhysicalDeviceMemoryProperties.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        vk.vkDestroyInstance.restype = None
        vk.vkDestroyInstance.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        info = InstanceInfo(sType=1)  # VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, no application info or extensions
        instance = ctypes.c_void_p()
        if vk.vkCreateInstance(ctypes.byref(info), None, ctypes.byref(instance)) != 0:
            return _GPUS
        try:
            count = ctypes.c_uint32(0)
            vk.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), None)
            devices = (ctypes.c_void_p * count.value)()
            vk.vkEnumeratePhysicalDevices(instance, ctypes.byref(count), devices)
            for i in range(count.value):
                props = ctypes.create_string_buffer(4096)  # VkPhysicalDeviceProperties is 824 bytes
                vk.vkGetPhysicalDeviceProperties(devices[i], props)
                # deviceName: char[256] after apiVersion, driverVersion, vendorID, deviceID, deviceType.
                name = props.raw[20:276].split(b"\0", 1)[0].decode("utf-8", "replace").strip()
                _GPUS.append(name)
                # Its video memory (007's, for the Play page): the biggest device-local heap
                # (VkPhysicalDeviceMemoryProperties: 32 memory types of 8 bytes after their count, then the heap count
                # and 16 heaps of 16 bytes from offset 264).
                memory = ctypes.create_string_buffer(1024)
                vk.vkGetPhysicalDeviceMemoryProperties(devices[i], memory)
                heaps = int.from_bytes(memory.raw[260:264], "little")
                vram = max([int.from_bytes(memory.raw[264 + 16 * h:272 + 16 * h], "little") for h in range(min(heaps, 16))
                            if int.from_bytes(memory.raw[272 + 16 * h:276 + 16 * h], "little") & 1] or [0])
                _GPU_DETAILS.append((name, int.from_bytes(props.raw[16:20], "little"), vram))
        finally:
            vk.vkDestroyInstance(instance, None)
    except (OSError, AttributeError, ValueError, TypeError):
        pass
    return _GPUS


def game_gpu(choice):
    """(name, video memory in bytes) of the card the game will use: the one picked, else the SDK's Auto pick (the
    first dedicated card, else the first); None without Vulkan. (007's, for the Play page.)"""
    vulkan_gpus()
    if not _GPU_DETAILS:
        return None
    picked = next((d for d in _GPU_DETAILS if d[0] == choice), None) if choice != "Auto" else None
    picked = picked or next((d for d in _GPU_DETAILS if d[1] == 2), _GPU_DETAILS[0])  # 2: a discrete GPU
    return picked[0], picked[2]


def gpu_index(name):
    """The vulkan_device for a card saved by name (names survive a card being added or removed; indices don't):
    -1 (the SDK's pick: a dedicated card first) for Auto or a card that isn't there now."""
    gpus = vulkan_gpus() if name and name != "Auto" else []
    return gpus.index(name) if name in gpus else -1
# Ultrawide output resolutions (experimental; from the Bourne launcher, user 11 Dec): they also set the picture's
# shape: the game draws a wider 720-line picture (--aspect_ratio, src/ultrawide.cpp: 1680 x 720 at 21:9) with the
# cameras widened to match (src/fov.cpp) and the lighting width with it (src/frame_rate.cpp), and the render
# resolutions offered are that shape too (render_scales).
ULTRAWIDE = ["2560×1080 ultrawide (experimental)", "3440×1440 ultrawide (experimental)",
             "3840×1600 ultrawide (experimental)"]
# 16:10 (user, 14 Dec, as Bourne's: laptops and the Steam Deck's 1280x800), experimental: the same --aspect_ratio,
# narrower than 16:9: a 1152 x 720 picture with the cameras' view narrowed to keep their height (src/fov.cpp).
SIXTEEN_TEN = ["1280×800 Steam Deck (experimental)", "1920×1200 (experimental)", "2560×1600 (experimental)"]
RES_FLAG = {"1080p": "1080p", "1440p": "1440p", "4K": "4k"}
RES_SIZE = {"Original (720p)": (1280, 720), "1080p": (1920, 1080), "1440p": (2560, 1440), "4K": (3840, 2160),
            ULTRAWIDE[0]: (2560, 1080), ULTRAWIDE[1]: (3440, 1440), ULTRAWIDE[2]: (3840, 1600),
            SIXTEEN_TEN[0]: (1280, 800), SIXTEEN_TEN[1]: (1920, 1200), SIXTEEN_TEN[2]: (2560, 1600)}
# Screen ratio (Display tab): which list the output resolution is chosen from. 16:10 between the two (14 Dec).
RATIOS = ["16:9", "16:10", "21:9"]
RATIO_RESOLUTIONS = {RATIOS[0]: RESOLUTIONS, RATIOS[1]: SIXTEEN_TEN, RATIOS[2]: ULTRAWIDE}


def is_ultrawide(resolution):
    """An output whose picture isn't 16:9 (ultrawide or 16:10): the game draws its shape (--aspect_ratio). The name
    is from when ultrawide was the only one."""
    return resolution in ULTRAWIDE or resolution in SIXTEEN_TEN


def ratio_of(resolution):
    """The screen ratio an output resolution belongs to."""
    return next((r for r, outs in RATIO_RESOLUTIONS.items() if resolution in outs), RATIOS[0])


def ratio_resolutions(ratio):
    """The output resolutions offered for a screen ratio."""
    return list(RATIO_RESOLUTIONS.get(ratio, RESOLUTIONS))


def resolution_labels(resolutions):
    """Short names on the selector: 720p .. 4K for 16:9, the size for an ultrawide or 16:10 one."""
    short = {"Original (720p)": "720p", "1080p": "1080p", "1440p": "1440p", "4K": "4K"}
    return [short.get(r) or r.split(" ")[0] for r in resolutions]


def picture_width(resolution):
    """The game's 720-line picture width for an output resolution: 1280 for 16:9, wider for ultrawide (720 x the
    screen's shape, to 8 pixels, as src/ultrawide.cpp rounds it)."""
    if not is_ultrawide(resolution):
        return 1280
    w, h = RES_SIZE[resolution]
    return round(720 * w / h / 8) * 8
# Render resolution: the size the native renderer draws at (BOTS_GFX_RENDER_SCALE); the game itself draws 1280x720
# (its lighting at 1120x640, dieselx.cfg). Not tested in this game yet: deferred lighting reads exact pixel positions
# (SDK patch 0012 scales them), so the original stays the default.
SCALES = ["1280×720 (original)", "1920×1080", "2560×1440", "3840×2160 (demanding)"]
SCALE_FACTOR = {SCALES[0]: 1, SCALES[1]: 1.5, SCALES[2]: 2, SCALES[3]: 3}


def render_scales(resolution):
    """Render resolutions offered for an output resolution (Bourne's): the 16:9 list for 16:9 outputs; for an
    ultrawide output, its own shape at 720, 1080 and 1440 lines plus its exact size (no 2160: too demanding)."""
    if not is_ultrawide(resolution):
        return list(SCALES)
    pw = picture_width(resolution)
    w, h = RES_SIZE[resolution]
    out = []
    for k in sorted({1, 1.5, 2, h / 720}):
        label = f"{round(pw * k)}×{round(720 * k)}"
        if k == 1:
            label += " (original height)"
        elif abs(k - h / 720) < 1e-6:
            label += " (your screen)"
        out.append(label)
    return out


def render_labels(scales):
    """Short names on the selector: 720p .. 2160p, "UW 1080p" for an ultrawide one (16:10's by their height)."""
    out = []
    for s in scales:
        width, height = s.split(" ")[0].split("×")
        wide = s not in SCALES and int(width) / int(height) > 2
        out.append(("UW " if wide else "") + f"{height}p")
    return out


def scale_factor(label):
    """The render scale a render-resolution label stands for (its height / 720)."""
    if label in SCALE_FACTOR:
        return SCALE_FACTOR[label]
    try:
        return int(label.split("×")[1].split()[0]) / 720
    except (IndexError, ValueError):
        return 1


def matching_scale(resolution, label):
    """The render resolution for this output closest to an earlier choice (by render scale)."""
    options = render_scales(resolution)
    if label in options:
        return label
    want = scale_factor(label)
    return min(options, key=lambda o: abs(scale_factor(o) - want))
# SMAA 1x (native 0121, BOTS_GFX_SMAA): smoother edges than no AA without FXAA's blur (A/B 29 Nov).
AA = ["Off", "SMAA", "FXAA"]  # "FXAA (strong)" dropped in 0.2.5 (saved choice becomes FXAA)
# How the picture is scaled to the window (the runtime presenter's --present_effect, Vulkan and D3D12 alike): AMD
# FidelityFX FSR 1 (EASU upscaling + RCAS sharpening) or CAS (sharpening). Spatial only: FSR 2/3 need motion vectors,
# which the native renderer doesn't make.
UPSCALING = ["Bilinear (original)", "AMD FSR 1", "AMD CAS (sharpen only)"]
UPSCALING_EFFECT = {UPSCALING[1]: "fsr", UPSCALING[2]: "cas"}
FXAA_MODE = {"FXAA": "1"}
TEXTURE_FILTERING = ["Game's own", "Anisotropic 4x", "Anisotropic 8x", "Anisotropic 16x"]
ANISOTROPY = {TEXTURE_FILTERING[1]: 4, TEXTURE_FILTERING[2]: 8, TEXTURE_FILTERING[3]: 16}
# Frame rate (src/frame_rate.cpp: --frame_rate), in this order (user, 3 Dec). 30 and 60 are the game's own wait for
# the display (dieselx.cfg's vsync_interval 2 / 1; 60 is the console's); 90 and 120 are the host frame limiter with
# no game wait (frame_pacing.cpp, from Bourne); Uncapped neither (ran without problems in a first test, 3 Dec 2026).
FPS = ["30", "60 (original)", "90", "120", "Uncapped"]
FPS_RATE = {FPS[0]: 30, FPS[1]: 60, FPS[2]: 90, FPS[3]: 120, FPS[4]: 0}
# V-sync, a Disabled | Enabled selector (user, 12 Dec; a switch until then, on by default). Saved as "on" / "off":
# an older settings file's true / false isn't one of them, so it starts at the new default, Disabled.
VSYNC = ["off", "on"]
# Skip intro videos and Achievement pop-ups: Disabled | Enabled selectors too (user, 12 Dec; switches until then).
# Saved as "off" / "on" (hide_achievements keeps its name, so it's "on" when the pop-ups are Disabled); an older
# settings file's true / false is carried over by load_settings.
OFF_ON = ["off", "on"]
FPS_COUNTER = ["Off", "FPS", "Detailed (frame times, GPU, CPU, memory)"]
# Input device (Controls tab; back in the launcher 6 Dec, user, after mouse look, keyboard prompts and the title
# menu's hold-to-quit were tested). Auto: a controller and the keyboard and mouse together (since 18 Dec, user, for
# 0.1.5; controller only until then); the prompts follow the one used last, a pad's matching its kind. The SDK merges
# every device into player 1 (shared_pads, on by default), so the keyboard doesn't take a pad's place.
# Keyboard and mouse: --mnk_mode --mnk_mouse (src/kbm_binds.cpp keys, src/mouse_look.cpp direct mouse look); the
# prompts follow the last input (keys from prompts/keyboard.txt, or a pad's buttons if one is used). Xbox /
# PlayStation controller: a controller with those prompts fixed (src/pad_prompts.cpp --pad_prompts). Only the chosen
# device's settings are shown (user 6 Dec 09:52).
INPUT_DEVICES = ["Auto", "Keyboard and mouse", "Xbox controller", "PlayStation controller"]
INPUT_PROMPTS = {"Auto": "auto", "Keyboard and mouse": "auto", "Xbox controller": "xbox",
                 "PlayStation controller": "playstation"}
# The setting before 6 Dec: button_prompts Auto / Xbox / PlayStation (controller only).
OLD_BUTTON_PROMPTS = {"Auto": "Auto", "Xbox": "Xbox controller", "PlayStation": "PlayStation controller"}
# Default keys (src/kbm_binds.cpp SetDefaults; keybind_* in wwof.toml change them).
# The control maps (Settings > Control maps; user, 14 Dec, as 007's): the 360 pad's layout (StrategyWiki "Controls", as
# src/kbm_binds.cpp has it) with the PlayStation names beside the Xbox ones, and the keys src/kbm_binds.cpp gives the
# keyboard and mouse (from the PC version's own, compiled/x360/settings/default_controls1.xmb).
PAD_MAP = [
    ("Left stick", "Left stick", "Move"),
    ("Right stick", "Right stick", "Look and aim"),
    ("RT", "R2", "Fire"),
    ("LT", "L2", "Aim"),
    ("RB", "R1", "Curve a bullet (hold, steer, let go)"),
    ("LB", "L1", "Switch weapon"),
    ("A", "Cross", "Cover / evade / confirm"),
    ("B", "Circle", "Melee / back"),
    ("X", "Square", "Reload"),
    ("Y", "Triangle", "Acrobatic move / human shield"),
    ("D-pad", "D-pad", "Menus"),
    ("Back", "Touch pad", "Objectives"),
    ("Start", "Options", "Pause"),
]
KBM_MAP = [
    ("W A S D", "Move"),
    ("Mouse", "Look and aim"),
    ("Left click", "Fire"),
    ("Right click", "Aim"),
    ("Shift", "Curve a bullet (hold, steer with the mouse, let go)"),
    ("Tab", "Switch weapon"),
    ("Space / Enter", "Cover / evade / confirm"),
    ("E / Backspace", "Melee / back"),
    ("R", "Reload"),
    ("Q / F", "Acrobatic move / human shield"),
    ("Arrow keys", "Menus"),
    ("T", "Objectives"),
    ("Esc", "Pause"),
]
# Gameplay Enhancements the launcher can force on (src/cheats.cpp): the five the game applies in play, which are also the
# ones that disable achievements. The game's names; its other enhancements (characters, game modes, Cinematic Mode) are
# chosen in its own menus once unlocked.
CHEATS = {
    "cheat_health_improvement": ("Health Improvement", "Wesley can take a lot more damage before he dies."),
    "cheat_super_weapons": ("Super Weapons", "Every level starts with upgraded weapons. From the next level or "
                                             "checkpoint load."),
    "cheat_unlimited_ammo": ("Unlimited Ammo", "Firing never runs out of ammo."),
    "cheat_unlimited_adrenaline": ("Unlimited Adrenaline", "Adrenaline never runs out: curve bullets and use "
                                                           "bullet time as much as you like."),
    "cheat_one_shot_one_kill": ("One Shot One Kill", "Any shot that hits an enemy kills them."),
}
# Play as (Cheats tab; player request via the user, 18 Dec; src/player_character.cpp --player_character): the player
# units quick.bundle has that the game never picks (Sloan, Arana), and Spider (cheat16 in the game). Game's choice:
# the game's own (its character enhancements included).
PLAYER_CHARACTERS = ["game", "cathy", "airplanebodyguard", "brummel", "caroline",  "cross", "crossKillerSuit", "immortal", "immortalbandaged", "immortalscarred", "janice", "henchman1", "pekwarski", "russian", "sloan", "arana", "spider", "swatleader", "swatleaderalt", "wesley", "wesleyKillerBody", "wesleyKillerSuit"]
# Arana is Spider (Spanish; user, 18 Dec): the boss's model (spiderGirl, beings_player_arana, unused). The game's own
# "Spider" skin (spider, beings_player_spider, cheat16) is an unused male variant based on concept art in the games files. (user, 18 Dec 17:50)
# Arana and Cathy borrow player_spider's unit with their own models (src/player_character.cpp, 18 Dec 18:10); Pekwarski
# and Caroline borrow player_bodyguard's, and the Immortal's unmasked / scarred heads player_immortal's (20 Dec).
PLAYER_CHARACTER_LABELS = ["Game's choice", "Alyse", "Bodyguard (Airplane)", "Brummel", "Caroline", "Cross", "Cross (Killer Suit)", "The Immortal", "The Immortal (Bandaged)", "The Immortal (Scarred)", "Janice", "Nightmare (Red Hood)", "Pekwarski", "The Russian", "Sloan", "The Spider (Araña)", "The Spider (Original)", "SWAT Leader", "SWAT Leader (FEAR)", "Wesley (Civilian)", "Wesley (Unmasked)", "Wesley (Killer Suit)"]
KBM_KEYS = ("W A S D move, mouse looks, left button shoots, right button aims, Shift curves a bullet (hold, steer "
            "with the mouse, let go), Space or Enter jumps / confirms, E or Backspace takes cover / goes back, R "
            "reloads, Q or F picks up, Tab switches weapon, T shows objectives, Esc pauses, arrow keys move in menus.")
# Render threads (Graphics tab): 1 = the renderer alone (original), 2 = plus the draw-recording thread (native patch
# 0093, BOTS_GFX_RECORD_THREAD), 3 = plus the texture worker (native patch 0099, BOTS_GFX_WORKER), 4 = plus the upload
# worker (native patch 0103, BOTS_GFX_UPLOAD_WORKER). Each includes the ones before it. Auto (default, user 27 Nov)
# picks by the PC's logical processors: the game itself keeps several busy too.
RENDER_THREADS = ["Auto", "1 (original)", "2", "3", "4"]
# Audio buffer: how many of the game's audio frames (256 samples, 5.3 ms) the runtime queues ahead of the sound
# device (audio_maxqframes, 4-64; the runtime's default 8). More rides out CPU hitches that otherwise run the queue
# dry (crackling, gaps: "SDLCallback: no frames queued" in the log), at the cost of a little delay. (From Bourne.)
AUDIO_BUFFER = ["Normal", "Large", "Largest"]
AUDIO_FRAMES = {"Normal": 8, "Large": 16, "Largest": 32}
# From the 007 launcher (user, 11 Dec): the speaker setup (src/audio_options.cpp: Auto as Windows' speaker setup,
# else the SDK's stereo fold, tools/sdk-patches/0042; Headphones with the rear channels quieter), dialogue boost and
# mute in the background.
SPEAKERS = ["Auto", "Stereo", "Headphones"]
SPEAKERS_CVAR = {"Auto": "auto", "Stereo": "stereo", "Headphones": "headphones"}


def auto_render_threads():
    n = os.cpu_count() or 4
    return 4 if n >= 12 else 3 if n >= 8 else 2 if n >= 4 else 1


def render_thread_count(value):
    if value == "Auto" or value not in RENDER_THREADS:
        return auto_render_threads()
    return 1 if value == RENDER_THREADS[1] else int(value)
DEFAULTS = {
    "display_mode": "Borderless",
    "monitor": "0",   # the SDK's monitor, as text (a choice's value): "0" the main screen, "2" the second...
    "gpu": "Auto",    # a card's name from vulkan_gpus(), or Auto
    "resolution": "1080p",
    # The original picture by default: render scales, AA and forced anisotropy aren't tested in this game yet.
    "render_scale": SCALES[0],
    "screen_ratio": "16:9",  # follows the saved output resolution (load_settings)
    "aa": "Off",
    "upscaling": UPSCALING[0],
    "texture_filtering": "Game's own",
    # Draw recording, texture and upload workers (native 0093, 0099, 0103), as many as the PC has room for.
    "render_threads": "Auto",
    "audio_buffer": "Normal",
    "speakers": "Auto",
    "dialogue_boost": False,
    "background_mute": True,
    "combat_music": True,  # the levels' combat music during fights (user request, 18 Dec; src/combat_music.cpp)
    # The native renderer's own brightness curve (wwof_app.h --brightness), on top of the game's slider: 100 = as
    # the game draws it.
    "brightness": 100,
    "fps": FPS[1],
    "vsync": "off",
    "fps_counter": "Off",
    "hide_achievements": "off",
    # The act and game mode on the player's Discord profile (user, 14 Dec; src/discord_presence.cpp).
    "discord_presence": True,
    # Gameplay Enhancements (the game's cheat codes) always on (user, 14 Dec; src/cheats.cpp). Off by default.
    "cheat_health_improvement": False,
    "cheat_super_weapons": False,
    "cheat_unlimited_ammo": False,
    "cheat_unlimited_adrenaline": False,
    "cheat_one_shot_one_kill": False,
    "cheat_unlock_all": False,  # every enhancement unlocked in the game's menus (14 Dec 21:16)
    "player_character": "game",  # src/player_character.cpp, a PLAYER_CHARACTERS value (18 Dec)
    "skip_intro": "off",  # src/skip_intro.cpp: the four logo videos at start-up (11 Dec)
    "fov": "1.0",         # src/fov.cpp: field of view multiplier, a FOV_SCALES value
    "aim_zoom": "1.0",    # src/fov.cpp: aiming zoom kept, an AIM_ZOOMS value
    "full_res_lighting": False,  # src/frame_rate.cpp: 3D image and lighting at 1280x720, not 1120x640 (11 Dec)
    "motion_blur": True,  # src/skip_intro.cpp: off keeps the level setup from switching the blur effect on (12 Dec)
    "language": "English",
    "deadzone": 0,
    "vibration": True,
    # Gyro aiming (user, 14 Dec, from the 007 port; src/mouse_look.cpp, SDK patch 0043): on, only while aiming (left
    # trigger), speed in % (100: the view turns as far as the controller), invert up/down. PlayStation pads only.
    "gyro_enabled": False,
    "gyro_ads": False,
    "gyro_sensitivity": 100,
    "gyro_invert": False,
    "input_device": "Auto",
    # Keyboard and mouse: mouse look speed in % (mnk_sensitivity 1.0 = 100: mouse_look_scale 0.03 degrees a count).
    "mouse_sensitivity": 100,
    # Keyboard and mouse: how fast the mouse bends a curved bullet, in % (src/mouse_look.cpp mouse_curve_range: 400
    # counts for the full bend at 100; user 12 Dec).
    "curve_sensitivity": 100,
    "mouse_invert": False,
    "close_on_play": True,
    # Renderer status lines every 10 s instead of every minute (BOTS_GFX_STATS_FRAMES, native 0122).
    "detailed_logs": False,
    # The launcher's own language (launcher_text.py): the game's, or English as a backup when the game isn't in
    # English (launcher_language()). Older settings' "same" or another code fall back to the game's.
    "launcher_language": "",
}


# --------------------------------------------------------------------------
# Settings and the install
# --------------------------------------------------------------------------

def version_key(tag):
    """'v0.1.0-1' -> (0, 1, 0, 1): numbers to compare; anything else in the tag counts as 0."""
    tag = tag.strip().lstrip("vV")
    main, _, build = tag.partition("-")
    nums = []
    for part in main.split("."):
        digits = "".join(c for c in part if c.isdigit())
        nums.append(int(digits) if digits else 0)
    nums += [0] * (3 - len(nums))
    digits = "".join(c for c in build if c.isdigit())
    return tuple(nums[:3]) + (int(digits) if digits else 0,)


def latest_release(timeout=5):
    """(tag, page URL, WantedWeaponsOfFate.exe download URL or None) of the newest GitHub release, or None."""
    req = urllib.request.Request(RELEASES_API, headers={"Accept": "application/vnd.github+json",
                                                        "User-Agent": f"WantedWeaponsOfFatePC-launcher/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        exe = next((a.get("browser_download_url") for a in data.get("assets", [])
                    if a.get("name", "").lower() == UPDATE_ASSET.lower()), None)
        return data["tag_name"], data.get("html_url") or RELEASES_URL, exe
    except Exception:  # offline, rate-limited, no release yet: no update notice, nothing else
        return None


def download_file(url, dest, progress, timeout=30):
    """Downloads url to dest (via a .part file), calling progress(fraction or None)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": f"WantedWeaponsOfFatePC-launcher/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(part, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk:
                break
            f.write(chunk)
            done += len(chunk)
            progress(done / total if total else None)
    part.replace(dest)


def load_settings():
    s = dict(DEFAULTS)
    try:
        saved = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        s.update(saved)
        if "input_device" not in saved:  # a settings file from before 6 Dec: carry its button prompts over
            s["input_device"] = OLD_BUTTON_PROMPTS.get(saved.get("button_prompts"), "Auto")
        if "display_mode" not in saved:  # before 7 Dec 18:01: a Fullscreen switch (+ Fullscreen mode for a while)
            s["display_mode"] = ("Windowed" if saved.get("fullscreen") is False else
                                 "Fullscreen" if saved.get("fullscreen_mode") == "Exclusive" else "Borderless")
    except (OSError, ValueError, AttributeError):
        pass
    for key in ("skip_intro", "hide_achievements"):  # switches until 12 Dec: true / false
        if isinstance(s.get(key), bool):
            s[key] = "on" if s[key] else "off"
    for old in ("button_prompts", "fullscreen", "fullscreen_mode"):
        s.pop(old, None)
    for key, values in (("resolution", RESOLUTIONS + ULTRAWIDE + SIXTEEN_TEN), ("aa", AA), ("upscaling", UPSCALING),
                        ("texture_filtering", TEXTURE_FILTERING), ("fps", FPS), ("fps_counter", FPS_COUNTER),
                        ("render_threads", RENDER_THREADS),
                        ("audio_buffer", AUDIO_BUFFER), ("speakers", SPEAKERS), ("input_device", INPUT_DEVICES),
                        ("display_mode", DISPLAY_MODES), ("fov", FOV_SCALES), ("vsync", VSYNC), ("skip_intro", OFF_ON), ("hide_achievements", OFF_ON),
                        ("aim_zoom", AIM_ZOOMS)):
        if s.get(key) not in values:
            s[key] = DEFAULTS[key]
    if not isinstance(s.get("gpu"), str):
        s["gpu"] = "Auto"
    s["render_scale"] = matching_scale(s["resolution"], s.get("render_scale") or SCALES[0])
    s["screen_ratio"] = ratio_of(s["resolution"])  # follows the saved output
    for key, lo, hi in (("brightness", 50, 200), ("deadzone", 0, 40), ("mouse_sensitivity", 10, 300),
                        ("curve_sensitivity", 25, 300), ("gyro_sensitivity", 50, 300),
                        ("monitor", 0, 16)):
        try:
            s[key] = min(hi, max(lo, int(s[key])))
        except (TypeError, ValueError):
            s[key] = DEFAULTS[key]
    s["monitor"] = str(s["monitor"])  # a choice: compared as text
    return s


def save_settings(s):
    LAUNCHER_HOME.mkdir(parents=True, exist_ok=True)
    SETTINGS_PATH.write_text(json.dumps(s, indent=2), encoding="utf-8")


def load_install():
    try:
        info = json.loads(install_info_path().read_text(encoding="utf-8"))
        if Path(info["exe"]).is_file() and (Path(info["game"]) / "default.xex").is_file():
            return info
    except (OSError, ValueError, KeyError):
        pass
    return None


def save_install(exe, game, root=None, edition_id=None):
    """Remembers the install, its disc ("edition", editions/) and that this launcher's version built it ("version")."""
    LAUNCHER_HOME.mkdir(parents=True, exist_ok=True)
    # "version" is the game version built (GAME_VERSION, wwof.exe's marker), not the launcher's: a launcher-only
    # release (0.1.2: launcher 0.1.2, game 0.1.1) recorded 0.1.2, and every start then said wwof.exe wasn't the game
    # this install built (user, 11 Dec).
    info = {"exe": str(exe), "game": str(game), "root": str(root or Path(exe).parent), "version": GAME_VERSION}
    if edition_id:
        info["edition"] = edition_id
    install_info_path().write_text(json.dumps(info, indent=2), encoding="utf-8")
    return info


def built_version(info):
    return (info or {}).get("version") or "0.0.0"


def installer_start_language(s, info):
    """The installer's language when it opens: a reinstall in the launcher's, a first install in Windows' language,
    each only if the installer offers it (the supported discs' languages), else English."""
    codes = editions.installer_codes(supported_editions())
    edition = install_edition(info) if info else None
    if edition and len(edition.languages) == 1:
        return edition.codes[0]  # a one-language disc: always its language, whatever the launcher shows (user, 4 Dec)
    for code in ((launcher_language(s, info),) if info else ()) + (launcher_text.system_language(),):
        if code in codes and code in launcher_text.LANGUAGE_CODES:
            return code
    return "en"


def install_edition(info):
    """The installed game's disc (editions.Edition): saved by the installer, else read from its default.xex. None
    for a game folder that isn't a supported disc (an install from before the disc check)."""
    eds = supported_editions()
    if info and info.get("edition"):
        found = next((e for e in eds if e.id == info["edition"]), None)
        if found:
            return found
    try:
        xex = (Path(info["game"]) / "default.xex").read_bytes() if info else None
    except (OSError, KeyError):
        xex = None
    return editions.identify(eds, xex).edition if xex else None


def game_languages(info):
    """The installed game's languages (English for an install of an unknown disc)."""
    e = install_edition(info)
    return e.languages if e else ["English"]


def game_language(s, info):
    """The game's language: the one chosen at install when the disc has several, else the disc's only one."""
    langs = game_languages(info)
    return s.get("language") if s.get("language") in langs else langs[0]


def launcher_choices(s, info):
    """The launcher's languages in its header: the game's language, with English as a backup when the game isn't in
    English. A game in English: English alone (no buttons)."""
    code = editions.language_code(game_language(s, info))
    return [c for c in (code, "en") if c in launcher_text.LANGUAGE_CODES] if code != "en" else ["en"]


def launcher_language(s, info):
    """The launcher's language: the one picked in the header if the game's languages allow it, else the game's."""
    choices = launcher_choices(s, info)
    pick = s.get("launcher_language")
    return pick if pick in choices else choices[0]


# --------------------------------------------------------------------------
# The game's user data: saves, achievements, logs
# --------------------------------------------------------------------------

def documents_dir():
    """Where ReXGlue keeps a game's user data folder: Windows' Documents (FOLDERID_Documents), Linux's
    XDG_DATA_HOME / ~/.local/share (rex::filesystem::GetUserFolder). None if it can't be found."""
    if not IS_WINDOWS:
        return data_home()
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("d1", wintypes.DWORD), ("d2", wintypes.WORD), ("d3", wintypes.WORD), ("d4", ctypes.c_ubyte * 8)]

    docs = GUID(0xFDD39AD0, 0x238F, 0x46AF, (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85, 0x48, 0x03, 0x69, 0xC7))
    out = ctypes.c_wchar_p()
    try:
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(docs), 0, None, ctypes.byref(out)) != 0:
            return None
        return Path(out.value)
    except (OSError, AttributeError):
        return None
    finally:
        if out:
            ctypes.windll.ole32.CoTaskMemFree(out)


def logs_dir(info) -> Path:
    return Path(info.get("root") or Path(info["exe"]).parent)


def user_data_dir(info) -> Path:
    """Where the game keeps its saves and achievements: a user_data_root set in wwof.toml, else the
    runtime's default, Documents\\wwof (Linux: ~/.local/share/wwof)."""
    exe = Path(info["exe"])
    try:
        m = re.search(r'^\s*user_data_root\s*=\s*["\']([^"\']+)["\']', (exe.parent / "wwof.toml").read_text(
            encoding="utf-8", errors="replace"), re.M)
        if m:
            return Path(m.group(1))
    except OSError:
        pass
    docs = documents_dir() or Path.home() / "Documents"
    return docs / "wwof"


def install_summary(s, info) -> str:
    """The Game setup tab's line under the install's folder: which disc it was installed from and the game's language
    (user, 4 Dec: helps with bug reports now that there are several discs). Empty for an unknown disc."""
    edition = install_edition(info)
    if not edition:
        return ""
    return "\n" + tr("Disc: {edition} (media ID {id})", edition=tr(edition.name), id=edition.media_id) + "\n" + \
        tr("Game language: {language}", language=tr(game_language(s, info)))


# Folders in the user data that aren't saves: a backup leaves them out and a restore leaves them alone.
NOT_SAVES = ("cache", "backups")


def backup_saves(info, suffix="") -> Path:
    """Zips the game's user data, leaving out caches and older backups, to <user data>\\backups."""
    root = user_data_dir(info)
    if not root.is_dir():
        raise OSError(f"{root} doesn't exist yet: start the game once first")
    out = root / "backups" / time.strftime(f"saves-%Y%m%d-%H%M%S{suffix}.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in root.rglob("*"):
            rel = path.relative_to(root)
            if rel.parts and rel.parts[0] in NOT_SAVES:
                continue
            if path.is_file():
                z.write(path, rel)
    return out


def saves_backup_entries(path: Path):
    """A backup's files, checked before anything is replaced: relative paths only, none under cache/ or backups/.
    Raises ValueError for a zip that isn't a saves backup."""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
    if not names:
        raise ValueError("empty")
    for n in names:
        parts = Path(n.replace("\\", "/")).parts
        if n.startswith(("/", "\\")) or ":" in n or ".." in parts or (parts and parts[0] in NOT_SAVES):
            raise ValueError(n)
    return names


def restore_saves(info, backup: Path) -> Path:
    """Puts a backup made by backup_saves back: the current saves are backed up first (..._before-restore.zip, the
    returned path), then everything in the user data but cache/ and backups/ is replaced by the backup's files."""
    root = user_data_dir(info)
    saves_backup_entries(backup)
    before = backup_saves(info, "_before-restore") if root.is_dir() else None
    for child in list(root.iterdir()) if root.is_dir() else []:
        if child.name in NOT_SAVES:
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    with zipfile.ZipFile(backup) as z:
        z.extractall(root)
    return before


def game_running(info) -> bool:
    """wwof.exe of any install is running (a restore under a running game would be overwritten by it)."""
    names = ("wwof.exe",) if IS_WINDOWS else ("wwof",)
    try:
        if IS_WINDOWS:
            out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True, errors="replace",
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=10).stdout.lower()
            return any(f'"{n}"' in out for n in names)
        out = subprocess.run(["ps", "-eo", "comm="], capture_output=True, text=True, timeout=10).stdout.split()
        return any(n in out for n in names)
    except (OSError, subprocess.SubprocessError):
        return False


def save_display_name(header: Path):
    """A save's name: XCONTENT_DATA's display name (UTF-16BE, at offset 8) in the runtime's <name>.header."""
    try:
        data = header.read_bytes()[8:8 + 256]
        name = data.decode("utf-16-be", errors="ignore").split("\0", 1)[0].strip()
        return name or None
    except OSError:
        return None


def list_saves(root: Path):
    """The game's saved games: <user data>\\<profile>\\<title id>\\00000001\\<file name>\\, newest first."""
    saves = []
    if not root.is_dir():
        return saves
    for folder in root.glob("*/*/00000001/*"):
        if not folder.is_dir():
            continue
        files = [f for f in folder.rglob("*") if f.is_file()]
        modified = max([f.stat().st_mtime for f in files] or [folder.stat().st_mtime])
        header = folder.parent.parent / "Headers" / "00000001" / (folder.name + ".header")
        saves.append({"path": folder, "name": save_display_name(header) or folder.name, "modified": modified,
                      "size": sum(f.stat().st_size for f in files)})
    return sorted(saves, key=lambda s: s["modified"], reverse=True)


def load_achievements(info, language=1):
    """The game's achievements (src/achievement_list.cpp writes the list on every start, xex_achievements.py on
    the launcher's first opening) with their unlock times, or None before either."""
    folder = user_data_dir(info) / "achievements"
    lists = sorted(folder.glob("*-list.json")) if folder.is_dir() else []
    if not lists:
        return None
    data = json.loads(lists[0].read_text(encoding="utf-8"))
    unlocked = {}
    try:
        text = (folder / f"{data.get('title_id', '')}.toml").read_text(encoding="utf-8", errors="replace")
        for m in re.finditer(r"\[unlocked\.(\d+)\]\s*filetime\s*=\s*(\d+)", text):
            unlocked[int(m.group(1))] = int(m.group(2))
    except OSError:
        pass
    for a in data.get("achievements", []):
        ft = unlocked.get(int(a["id"]))
        a["unlocked"] = None if ft is None else time.localtime(max(0, (ft - 116444736000000000) // 10_000_000))
        a["icon_path"] = folder / a["icon"] if a.get("icon") else None
        for key, plural in (("name", "names"), ("description", "descriptions"),
                            ("locked_description", "locked_descriptions")):
            texts = a.get(plural) or {}
            a[key] = texts.get(str(language)) or texts.get("1") or a.get(key, "")
    return data["achievements"]


def rotate_game_log(log: Path):
    """Start each game session with a fresh log: the runtime appends to its log file, so it grew with every session.
    The last session's is kept as game.previous.log. (From Bourne 0.3.8.)"""
    try:
        if log.is_file():
            os.replace(log, log.with_name(log.stem + ".previous.log"))
    except OSError:
        pass  # in use or read-only: the game appends to it as before


def save_crash_report(info) -> Path:
    """Zip the game logs (this session's and the last), the newest crash files, the game's settings file (wwof.toml)
    and the launcher settings onto the desktop."""
    root = logs_dir(info)
    exe_logs = Path(info["exe"]).parent / "logs"
    logs = [root / f"game{suffix}" for suffix in (".log", ".previous.log")]
    files = [p for p in logs + game_tomls(info) + [root / "install.log", SETTINGS_PATH, install_info_path()]
             if p.is_file()]
    crash = sorted(exe_logs.glob("crash-*.*"), key=lambda p: p.stat().st_mtime, reverse=True) if exe_logs.is_dir() else []
    if crash:
        stem = crash[0].stem  # crash-<pid>: the newest crash's .txt and .dmp
        files += [p for p in crash if p.stem == stem]
    desktop = desktop_dir()
    if not desktop.is_dir():
        desktop = Path.home()
    out = desktop / f"WantedWeaponsOfFate-report-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.name)
    return out


# --------------------------------------------------------------------------
# Starting the game
# --------------------------------------------------------------------------

def window_size(s, screen):
    """Window size for windowed mode: the output size, shrunk (keeping its shape) to fit 85% of the screen."""
    w, h = RES_SIZE.get(s["resolution"], (1280, 720))
    if screen:
        sw, sh = int(screen[0] * 0.85), int(screen[1] * 0.85)
        k = min(1.0, sw / w, sh / h)
        if k < 1.0:
            w, h = int(w * k) // 2 * 2, int(h * k) // 2 * 2
    return w, h


def game_args(s, screen=None):
    """The command-line flags the launcher passes: the renderer only. Every other setting the launcher owns goes into
    wwof.toml instead (game_cvars, sync_game_toml): the command line outranks the toml in the runtime, so a hand edit
    of the toml would look ignored (from 007 0.2.5 / Bourne 0.3.8)."""
    return ["--gpu_plugin", "native"]


def game_cvars(s, screen=None) -> dict:
    """The runtime settings (cvars) the launcher owns, with explicit values, defaults included, so a setting turned
    back to its default here also replaces an older value in the toml. Each is a setting this build has: the SDK's
    (display, input, audio), the app's (wwof_app.h: FPS counter, pop-ups, brightness) or the game hooks'
    (src/frame_rate.cpp: frame_rate)."""
    c = {}
    # Always explicit: the runtime's own default is fullscreen. --resolution (a preset) also sizes the window, so
    # it's used full screen only; windowed, the game's output size and the window size are set separately.
    full = s.get("display_mode") != "Windowed"
    # Ultrawide (src/ultrawide.cpp): the picture's shape; 0 keeps the game's 16:9. The video mode is the output's
    # size, so the presenter fits the wider picture to the screen without bars.
    ultrawide = is_ultrawide(s["resolution"])
    c["aspect_ratio"] = RES_SIZE[s["resolution"]][0] / RES_SIZE[s["resolution"]][1] if ultrawide else 0.0
    c["fullscreen"] = full
    c["resolution"] = RES_FLAG[s["resolution"]] if full and not ultrawide and s["resolution"] in RES_FLAG else ""
    if ultrawide or (not full and s["resolution"] in RES_FLAG):
        c["video_mode_width"], c["video_mode_height"] = RES_SIZE[s["resolution"]]
    else:
        c["video_mode_width"], c["video_mode_height"] = 1280, 720  # the runtime's defaults
    c["window_width"], c["window_height"] = (0, 0) if full else window_size(s, screen)
    c["fullscreen_exclusive"] = s.get("display_mode") == "Fullscreen"
    c["monitor"] = int(s.get("monitor", 0))
    c["vulkan_device"] = gpu_index(s.get("gpu"))
    # Frame rate (src/frame_rate.cpp) and the runtime's V-sync (the presenter waiting for the screen's refresh).
    c["frame_rate"] = FPS_RATE.get(s.get("fps"), 60)
    c["vsync_interval"] = -1  # by hand only: an older launcher's value would otherwise outrank frame_rate
    c["vsync"] = s.get("vsync") == "on"
    c["discord_presence"] = bool(s.get("discord_presence", True))
    for key in list(CHEATS) + ["cheat_unlock_all"]:
        c[key] = bool(s.get(key, False))
    c["player_character"] = s.get("player_character") if s.get("player_character") in PLAYER_CHARACTERS else "game"
    counter = s.get("fps_counter", "Off")
    c["show_fps"] = counter != "Off"
    c["show_fps_detail"] = counter.startswith("Detailed")
    c["achievement_popups"] = s.get("hide_achievements") not in ("on", True)
    c["skip_intro"] = s.get("skip_intro") in ("on", True)
    c["speakers"] = SPEAKERS_CVAR.get(s.get("speakers"), "auto")
    c["dialogue_boost"] = bool(s.get("dialogue_boost"))
    c["background_mute"] = bool(s.get("background_mute", True))
    c["combat_music"] = bool(s.get("combat_music", True))
    c["fov_scale"] = float(s.get("fov", "1.0"))
    c["aim_zoom"] = float(s.get("aim_zoom", "1.0"))
    c["full_res_lighting"] = bool(s.get("full_res_lighting"))
    c["motion_blur"] = bool(s.get("motion_blur", True))
    c["brightness"] = int(s.get("brightness", 100)) / 100  # the native renderer's last pass
    # FSR / CAS need FidelityFX, which only the Windows SDK has (tools/build_sdk.sh leaves it out on Linux).
    c["present_effect"] = UPSCALING_EFFECT.get(s.get("upscaling"), "bilinear") if IS_WINDOWS else "bilinear"
    c["user_language"] = LANGUAGES.get(game_language(s, load_install()), 1)  # the disc's / the one chosen at install
    c["audio_maxqframes"] = AUDIO_FRAMES.get(s.get("audio_buffer"), 8)
    # Controls: an extra dead zone on both sticks (the SDK's, as a fraction; 0 leaves the game's own) and rumble.
    deadzone = int(s.get("deadzone", 0)) / 100
    c["left_stick_deadzone_percentage"] = deadzone
    c["right_stick_deadzone_percentage"] = deadzone
    c["vibration"] = bool(s.get("vibration", True))
    device = s.get("input_device", "Auto")
    kbm = device in ("Auto", "Keyboard and mouse")  # the keyboard and mouse are on with Auto too (18 Dec)
    c["pad_prompts"] = INPUT_PROMPTS.get(device, "auto")
    c["mnk_mode"] = kbm
    c["mnk_mouse"] = kbm
    c["mnk_sensitivity"] = int(s.get("mouse_sensitivity", 100)) / 100 if kbm else 1.0
    c["mouse_invert"] = bool(s.get("mouse_invert")) and kbm
    c["mouse_curve_range"] = round(400.0 * 100 / max(25, int(s.get("curve_sensitivity", 100)))) if kbm else 400
    # Gyro aiming: with Auto or a PlayStation controller (Xbox pads have no gyro); the SDK's pad_gyro turns the
    # sensor on. 1 always, 2 while aiming (the left trigger).
    gyro = 0
    if s.get("gyro_enabled") and device in ("Auto", "PlayStation controller"):
        gyro = 2 if s.get("gyro_ads") else 1
    c["pad_gyro"] = gyro != 0
    c["gyro_aim"] = gyro
    c["gyro_sensitivity"] = int(s.get("gyro_sensitivity", 100)) / 100
    c["gyro_invert"] = bool(s.get("gyro_invert", False))
    return c


def toml_literal(value) -> str:
    """A value as the runtime's toml writes it: true/false, whole numbers, decimals with a point, quoted strings."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        text = f"{value:.6g}"
        return text if any(ch in text for ch in ".en") else text + ".0"
    return json.dumps(str(value))


_TOML_LINE = re.compile(r'^\s*([A-Za-z0-9_]+)\s*=\s*(.*?)\s*$')


def _toml_value(text: str):
    """The value of a top-level `name = value` line (what the runtime's settings save writes), or None."""
    text = text.strip()
    if text.startswith('"'):
        try:
            return json.JSONDecoder().raw_decode(text)[0]
        except ValueError:
            return None
    if text.startswith("'"):
        end = text.find("'", 1)
        return text[1:end] if end > 0 else None
    text = text.split("#", 1)[0].strip()
    if text in ("true", "false"):
        return text == "true"
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return None


# A TOML basic string's escapes, matched in order: group 1 is a backslash starting none of them (\T in D:\The_...).
_TOML_ESCAPE = re.compile(r'\\(?:[btnfr"\\]|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8})|(\\)')


def repair_toml_line(line: str):
    """A `name = "..."` line with invalid escapes, rewritten with the string escaped, or None if the line is fine.
    Up to 0.2.5 the game's debug menu saved Windows paths unescaped (log_file = "D:\\Games\\...", SDK patch 0036
    fixes that), so the whole wwof.toml failed to parse and the game ignored every setting in it (found
    in the Bourne port: its GitHub issue 24)."""
    line_match = _TOML_LINE.match(line)
    if not line_match or line.lstrip().startswith("#"):
        return None
    text = line_match.group(2)
    if len(text) < 2 or not text.startswith('"') or text.startswith('"""'):
        return None
    end = text.rfind('"')
    if end <= 0 or not any(m.group(1) for m in _TOML_ESCAPE.finditer(text[1:end])):
        return None
    return f"{line_match.group(1)} = {toml_literal(text[1:end])}" + (" " + text[end + 1:].strip() if text[end + 1:].strip() else "")


# The release wwof.exe was built as: src/version_log.cpp keeps "WWOF_EXE_VERSION=<release>" in the exe.
# Used to warn when wwof.exe isn't the build this install made (from Bourne 0.3.10, GitHub issue 24 there: an old
# tbc.exe copied from another install into the folder the new launcher started).
EXE_VERSION_MARKER = b"WWOF_EXE_VERSION="
FIRST_MARKED_VERSION = "0.1.0"


def exe_version(exe: Path):
    """The release in wwof.exe's version marker, or None (no marker: built before 0.1.0, or unreadable)."""
    try:
        with open(exe, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as m:
            at = m.find(EXE_VERSION_MARKER)
            if at < 0:
                return None
            start = at + len(EXE_VERSION_MARKER)
            end = m.find(b"\0", start, start + 32)
            text = m[start:end if end > 0 else start + 32].decode("ascii", "replace")
            return text if text and all(c.isalnum() or c in ".-" for c in text) else None
    except (OSError, ValueError):
        return None


def exe_mismatch(info):
    """(found, expected) when wwof.exe isn't the build this install recorded: its marker names another release, or it
    has none though the install was built with a launcher whose builds have one. None when it matches or can't be
    told."""
    expected = built_version(info)
    exe = Path((info or {}).get("exe", ""))
    if not exe.is_file():
        return None
    found = exe_version(exe)
    # An install recorded by a launcher-only release (the launcher's version, newer than the game it built): the game
    # it built is GAME_VERSION.
    if version_key(expected) > version_key(GAME_VERSION):
        expected = GAME_VERSION
    if found is None:  # no marker: only a mismatch if this install's build should have one
        return (None, expected) if version_key(expected) >= version_key(FIRST_MARKED_VERSION) else None
    return None if version_key(found)[:3] == version_key(expected)[:3] else (found, expected)


# Which runtime settings (wwof.toml) each launcher setting sets: a launcher setting touched since the last Play
# (TOUCHED) has its runtime settings written at Play, even if it was set back to the same value (clicking a setting is
# the way to make the game use it again after the debug menu changed it), and a runtime setting kept from the toml is
# shown under the launcher setting it belongs to. (From Bourne 0.3.10.)
_DISPLAY_CVARS = ("fullscreen", "resolution", "video_mode_width", "video_mode_height", "window_width", "window_height",
                  "fullscreen_exclusive", "aspect_ratio")
LAUNCHER_CVARS = {
    "monitor": ("monitor",),
    "gpu": ("vulkan_device",),
    "display_mode": _DISPLAY_CVARS,
    "resolution": _DISPLAY_CVARS,
    "screen_ratio": _DISPLAY_CVARS,
    "fps": ("frame_rate", "vsync_interval"),
    "vsync": ("vsync",),
    "fps_counter": ("show_fps", "show_fps_detail"),
    "hide_achievements": ("achievement_popups",),
    "skip_intro": ("skip_intro",),
    "discord_presence": ("discord_presence",),
    "cheat_health_improvement": ("cheat_health_improvement",),
    "cheat_super_weapons": ("cheat_super_weapons",),
    "cheat_unlimited_ammo": ("cheat_unlimited_ammo",),
    "cheat_unlimited_adrenaline": ("cheat_unlimited_adrenaline",),
    "cheat_one_shot_one_kill": ("cheat_one_shot_one_kill",),
    "cheat_unlock_all": ("cheat_unlock_all",),
    "player_character": ("player_character",),
    "fov": ("fov_scale",),
    "aim_zoom": ("aim_zoom",),
    "full_res_lighting": ("full_res_lighting",),
    "motion_blur": ("motion_blur",),
    "brightness": ("brightness",),
    "upscaling": ("present_effect",),
    "language": ("user_language",),
    "audio_buffer": ("audio_maxqframes",),
    "speakers": ("speakers",),
    "dialogue_boost": ("dialogue_boost",),
    "background_mute": ("background_mute",),
    "combat_music": ("combat_music",),
    "deadzone": ("left_stick_deadzone_percentage", "right_stick_deadzone_percentage"),
    "vibration": ("vibration",),
    "input_device": ("pad_prompts", "mnk_mode", "mnk_mouse", "mnk_sensitivity", "mouse_invert", "mouse_curve_range",
                     "pad_gyro", "gyro_aim"),
    "mouse_sensitivity": ("mnk_sensitivity",),
    "mouse_invert": ("mouse_invert",),
    "curve_sensitivity": ("mouse_curve_range",),
    "gyro_enabled": ("pad_gyro", "gyro_aim"),
    "gyro_ads": ("gyro_aim",),
    "gyro_sensitivity": ("gyro_sensitivity",),
    "gyro_invert": ("gyro_invert",),
}
# Launcher settings touched since the last Play (module level: kept when the window is drawn again in another
# language), and whether "Use the launcher's settings" asked for all of them to be written at the next Play.
TOUCHED = set()
FORCE_ALL = {"on": False}


def touched_cvars(keys) -> set:
    return {name for key in keys for name in LAUNCHER_CVARS.get(key, ())}


# Runtime settings set together by one launcher setting: a change to any of them counts as a change to all (so
# switching the FPS counter from Detailed to FPS also writes show_fps, which a debug-menu save may have left out).
CVAR_GROUPS = [
    ("show_fps", "show_fps_detail"),
    ("left_stick_deadzone_percentage", "right_stick_deadzone_percentage"),
    _DISPLAY_CVARS,
]


def sync_game_toml(path: Path, wanted: dict, state: dict, force=(), write=True):
    """Put the launcher's settings into the game's toml (wwof.toml beside wwof.exe), which the runtime reads at start and its debug menu saves to. The most recent change wins:
    - a setting changed in the toml since the last sync (by hand, or from the debug menu) is kept, and stays kept at
      later syncs, until the launcher's own setting for it is changed;
    - a setting changed in the launcher since the last sync is written, with the others in its CVAR_GROUPS group,
      and so are the settings in `force` (touched in the launcher, or all with "Use the launcher's settings");
    - a setting missing from the file is written if the launcher's setting changed since the last sync, or the
      file is new; otherwise it was removed from the file since the last sync, and stays out (the debug menu's
      save leaves out settings at their defaults, so a setting changed back to its default there is missing:
      re-adding it would undo that change).
    Everything else in the file is kept as it is. (From Bourne 0.3.8 and 0.3.10.)

    `state` (settings key "toml_written", one entry per toml) is the last sync's {"launcher": what the launcher
    wanted, "file": what the file then held}, as toml literals (a setting left out of the file has no "file" entry).
    Returns (new state, kept, defaulted): `kept` names the settings whose value in the toml isn't the launcher's,
    `defaulted` the ones left out of it (the game's default; mostly settings at their default anyway, as the debug
    menu leaves out every one: the launcher shows only how many). With write=False the file isn't changed (what Play
    would do, for the settings tabs' notes)."""
    last_launcher, last_file = (state or {}).get("launcher", {}), (state or {}).get("file", {})
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        existed = True
    except FileNotFoundError:
        lines, existed = [], False
    table = next((i for i, line in enumerate(lines) if line.lstrip().startswith("[")), len(lines))
    for i in range(len(lines)):  # tables too: one bad line anywhere fails the whole file
        fixed = repair_toml_line(lines[i])
        if fixed is not None:
            lines[i] = fixed
    found = {}
    for i in range(table):
        m = _TOML_LINE.match(lines[i])
        if m and not lines[i].lstrip().startswith("#"):
            found[m.group(1)] = (i, _toml_value(m.group(2)))
    new_launcher, new_file, kept, added, defaulted = {}, {}, [], [], []
    changed = {name for name, value in wanted.items()
               if name not in last_launcher or toml_literal(value) != last_launcher[name]} | set(force)
    for group in CVAR_GROUPS:
        if changed & set(group):
            changed |= set(group)
    for name, value in wanted.items():
        want = toml_literal(value)
        new_launcher[name] = want
        launcher_changed = name in changed
        if name not in found and existed and not launcher_changed:
            defaulted.append(name)  # removed from the toml since the last sync (at its default in the debug menu)
            continue
        if name not in found or found[name][1] is None:
            if name in found:
                lines[found[name][0]] = f"{name} = {want}"
            else:
                added.append(f"{name} = {want}")
            new_file[name] = want
            continue
        index, current = found[name]
        have = toml_literal(current)
        if launcher_changed or have == want:
            if have != want:
                lines[index] = f"{name} = {want}"
            new_file[name] = want
        else:
            new_file[name] = have  # changed in the toml (now or before), not in the launcher since: keep it
            kept.append(name)
    if added:
        head = lines[:table]
        if not head:
            head = ["# Runtime settings. The launcher writes its own settings here; a setting changed here (or from",
                    "# the game's debug menu) is kept until it's changed again in the launcher."]
        lines = head + added + lines[table:]
    if write:
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {"launcher": new_launcher, "file": new_file}, kept, defaulted


def game_tomls(info):
    """The runtime settings file the launcher writes: wwof.toml beside wwof.exe."""
    return [Path(info["exe"]).parent / "wwof.toml"]


def game_env(s):
    """The native renderer's settings, read from the environment: render resolution, FXAA, texture filtering.
    (wwof.exe sets BOTS_GFX_NESTED_DRAWS itself, src/wwof_app.h; it's here too.)"""
    env = {"BOTS_GFX_NESTED_DRAWS": "1"}
    # A hair over the exact scale, so 1600 / 720 gives 1600 lines rather than 1599.
    k = scale_factor(s.get("render_scale"))
    env["BOTS_GFX_RENDER_SCALE"] = f"{k:g}" if k in (1, 1.5, 2, 3) else f"{k + 1e-6:.6f}"
    if s.get("aa") in FXAA_MODE:
        env["BOTS_GFX_FXAA"] = FXAA_MODE[s["aa"]]
    env["BOTS_GFX_SMAA"] = "1" if s.get("aa") == "SMAA" else "0"
    # The renderer's status lines (native-plugin/patches/0122): every 600 frames (10 s at 60 FPS) with Detailed logs,
    # else every 3600 (a minute). They were most of a long session's log.
    env["BOTS_GFX_STATS_FRAMES"] = "600" if s.get("detailed_logs") else "3600"
    aniso = ANISOTROPY.get(s.get("texture_filtering"), 0)
    if aniso:
        env["BOTS_GFX_FORCE_ANISO"] = str(aniso)
    threads = render_thread_count(s.get("render_threads"))
    env["BOTS_GFX_RECORD_THREAD"] = "1" if threads >= 2 else "0"
    env["BOTS_GFX_WORKER"] = "1" if threads >= 3 else "0"
    env["BOTS_GFX_UPLOAD_WORKER"] = "1" if threads >= 4 else "0"
    return env


def shader_cache_dir(info) -> Path:
    """The native renderer's pipeline cache (built at the first start from the game's files, native patch 0027)."""
    return user_data_dir(info) / "cache" / "native"


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------

def link_button(parent, text, cmd):
    """A small gold button: the installer's secondary actions."""
    return tk.Button(parent, text=text, command=cmd, font=("Segoe UI", 9), fg=ON_ACCENT, bg=ACCENT,
                     activebackground=ACCENT_HOVER, activeforeground=ON_ACCENT, bd=0, padx=10, pady=3, cursor="hand2")


def text_link(parent, text, cmd, bg=None, font=("Segoe UI", 9, "underline")):
    """A link in the text (007's, 6 Dec): light gold, underlined, the hand cursor."""
    label = tk.Label(parent, text=text, font=font, fg=ACCENT_HOVER, bg=bg or PANEL, cursor="hand2")
    label.bind("<Button-1>", lambda _e: cmd())
    return label


def wrapping(label, width=660):
    """A label whose text wraps at a fixed width (007's, 13 Dec: wrapping at whatever width the layout gave the label
    could keep the layout changing for ever on a real screen, and the window has a fixed size anyway)."""
    label.configure(anchor="w", justify="left", wraplength=width)
    return label


# The launcher's layout since 14 Dec (user: "copy the new launcher design from qos while keeping the existing colour
# theme"; 007's of 13 Dec, after VODKA's launcher): a sidebar (Play, Settings, Saves, Achievements, Credits, the
# version), the page on a card beside it, and a footer with the status, the last save and Play. Settings has
# underlined sub-tabs, a search box and one column of rows: a setting's name with its description always shown, its
# control on the right (segmented buttons, drop-downs, sliders). Settings are saved as they change. The colours are
# still the key art's: gold on warm near-black (wwof_installer).
SETTINGS_TABS = ("Game setup", "Display", "Graphics", "Audio", "Controls", "Control maps", "Cheats")
NAV = ("Play", "Settings", "Saves", "Achievements", "Credits")
HEADING_FONT = (HEAD_FONT, 24)
SECTION_FONT = (HEAD_FONT, 10)
NAME_FONT = ("Segoe UI Semibold", 11)
DESC_FONT = ("Segoe UI", 9)
CONTROL_FONT = ("Segoe UI", 9)
SIDEBAR_WIDTH = 214
# The width of a settings row: the window (1000) less the sidebar, the card's margins and the scroll bar.
ROW_WIDTH = 680
# Segmented buttons (every choice side by side) up to this many choices and characters, else a drop-down.
SEGMENT_COUNT = 5
SEGMENT_CHARS = 32
# Colours the new controls need on top of the installer's (all from the same warm, dark palette).
EDGE_HOVER = "#7a5d38"   # a faded tab name (no search matches), a border under the mouse
TRACK_OFF = TROUGH       # a slider's empty trough
ODD_ROW = "#241b10"      # every other row of the saves list, a shade lighter than the card
READY = "#7fbf6a"        # the status dot when all is well


def field_colour():
    """The face of the controls: the window's colour, darker than the card (as 007's dark theme)."""
    return BG


def line_colour():
    return UNLIT_HOVER


def ready_colour():
    return READY


def round_rect(canvas, x0, y0, x1, y1, r, **kw):
    """A rectangle with round corners on a canvas (a smoothed polygon)."""
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    points = (x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1, x0, y1,
              x0, y1 - r, x0, y0 + r, x0, y0)
    return canvas.create_polygon(points, smooth=True, **kw)


def nav_icon(canvas, name, x, y, colour):
    """The sidebar's icons (16 px, 007's): play, sliders, a page, a cup, an i in a circle."""
    def line(*points, **kw):
        canvas.create_line(*[p + (x if i % 2 == 0 else y) for i, p in enumerate(points)], fill=colour, width=1.5,
                           capstyle="round", joinstyle="round", **kw)
    if name == "Play":
        canvas.create_polygon(x + 4, y + 3, x + 13, y + 8, x + 4, y + 13, fill=colour, outline="")
    elif name == "Settings":
        for row, knob in ((4, 5), (8, 11), (12, 7)):
            line(2, row, 14, row)
            canvas.create_oval(x + knob - 2, y + row - 2, x + knob + 2, y + row + 2, fill=BG, outline=colour,
                               width=1.5)
    elif name == "Saves":
        line(3, 2, 10, 2, 13, 5, 13, 14, 3, 14, 3, 2)
    elif name == "Achievements":
        line(4, 2, 12, 2, 12, 6, 10, 9, 8, 10, 6, 9, 4, 6, 4, 2)
        line(8, 10, 8, 13)
        line(5, 14, 11, 14)
    else:
        canvas.create_oval(x + 2, y + 2, x + 14, y + 14, outline=colour, width=1.5)
        line(8, 7, 8, 11)
        line(8, 5, 8, 5.5)


class NavItem(tk.Canvas):
    """A sidebar item: its icon and name; a lighter rounded box behind the open one (and under the mouse)."""

    def __init__(self, parent, name, text, command):
        self.font = tkfont.Font(parent, font=("Segoe UI", 11))
        self.font_open = tkfont.Font(parent, font=("Segoe UI Semibold", 11))
        height = self.font.metrics("linespace") + 18
        super().__init__(parent, height=height, width=SIDEBAR_WIDTH - 28, bg=BG, highlightthickness=0, bd=0,
                         cursor="hand2", takefocus=1)
        self.name, self.text, self.command = name, text, command
        self.on = self.hover = self.focused = False
        self.bind("<Configure>", lambda _e: self.draw())
        self.bind("<Enter>", lambda _e: self._set(hover=True))
        self.bind("<Leave>", lambda _e: self._set(hover=False))
        self.bind("<FocusIn>", lambda _e: self._set(focused=True))
        self.bind("<FocusOut>", lambda _e: self._set(focused=False))
        for key in ("<Button-1>", "<space>", "<Return>"):
            self.bind(key, lambda _e: (self.command(), "break")[1])

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.draw()

    def set_open(self, on):
        self._set(on=on)

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), int(self["height"])
        if w <= 1:
            return
        if self.on or self.hover:
            round_rect(self, 0, 0, w - 1, h - 1, 8, fill=PANEL if self.on else TAB_OFF_HOVER, outline="")
        if self.focused:
            round_rect(self, 1, 1, w - 2, h - 2, 8, fill="", outline=ACCENT_HOVER)
        nav_icon(self, self.name, 14, h // 2 - 8, ACCENT if self.on else DIM)
        self.create_text(42, h // 2, text=self.text, anchor="w", fill=FG if self.on else DIM,
                         font=self.font_open if self.on else self.font)


class PillButton(tk.Canvas):
    """A button with round corners. style: "field" (the controls' face), "accent" (gold, Play) or "outline" (a thin
    border). Click, or Space/Return when it has the keyboard."""

    def __init__(self, parent, text, command, bg, style="field", font=CONTROL_FONT, padx=14, pady=7, icon=None):
        self.font = tkfont.Font(parent, font=font)
        self.text, self.command, self.style, self.icon = text, command, style, icon
        self.padx, self.pady = padx, pady
        self.hover = self.focused = False
        width, height = self._size()
        super().__init__(parent, width=width, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.bind("<Configure>", lambda _e: self.draw())
        self.bind("<Enter>", lambda _e: self._set(hover=True))
        self.bind("<Leave>", lambda _e: self._set(hover=False))
        self.bind("<FocusIn>", lambda _e: self._set(focused=True))
        self.bind("<FocusOut>", lambda _e: self._set(focused=False))
        self.bind("<ButtonRelease-1>", lambda _e: (self.command(), "break")[1])
        for key in ("<space>", "<Return>"):
            self.bind(key, lambda _e: (self.command(), "break")[1])

    def _size(self):
        icon = 22 if self.icon else 0
        return self.font.measure(self.text) + 2 * self.padx + icon, self.font.metrics("linespace") + 2 * self.pady

    def set_text(self, text):
        self.text = text
        width, height = self._size()
        self.configure(width=width, height=height)
        self.draw()

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.draw()

    def draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 1:
            w, h = self._size()
        if self.style == "accent":
            fill, outline, colour = ACCENT_HOVER if self.hover else ACCENT, "", ON_ACCENT
        elif self.style == "outline":
            fill, outline, colour = UNLIT if self.hover else self["bg"], EDGE, FG
        else:
            fill, outline, colour = UNLIT if self.hover else field_colour(), "", FG
        round_rect(self, 0, 0, w - 1, h - 1, 8, fill=fill, outline=outline)
        if self.focused:
            round_rect(self, 1, 1, w - 2, h - 2, 8, fill="", outline=ACCENT_HOVER if self.style != "accent" else FG)
        x = w // 2
        if self.icon == "play":
            text_w = self.font.measure(self.text)
            left = (w - text_w - 22) // 2
            self.create_polygon(left, h / 2 - 6, left + 11, h / 2, left, h / 2 + 6, fill=colour, outline="")
            x = left + 22 + text_w // 2
        self.create_text(x, h // 2, text=self.text, fill=colour, font=self.font)


class Segmented(tk.Canvas):
    """A setting's few choices side by side on one rounded field, the chosen one lit in gold (007's, after VODKA's).
    current() gives the chosen index, choose(i) picks one; redrawn when var changes. Left/Right when it has the
    keyboard. set_labels() replaces the choices (the output and render resolutions follow the screen ratio; Bourne's)."""

    def __init__(self, parent, bg, labels, current, choose, var):
        self.font = tkfont.Font(parent, font=CONTROL_FONT)
        self.bold = tkfont.Font(parent, font=CONTROL_FONT + ("bold",))
        self.current, self.choose = current, choose
        height = self.font.metrics("linespace") + 22
        super().__init__(parent, width=10, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.hover, self.focused = None, False
        self.bind("<Motion>", lambda e: self._hover(self._at(e.x)))
        self.bind("<Leave>", lambda _e: self._hover(None))
        self.bind("<FocusIn>", lambda _e: self._focus(True))
        self.bind("<FocusOut>", lambda _e: self._focus(False))
        self.bind("<Button-1>", self._click)
        self.bind("<Left>", lambda _e: self._step(-1))
        self.bind("<Right>", lambda _e: self._step(1))
        var.trace_add("write", lambda *_: self.draw())
        self.set_labels(labels)

    def set_labels(self, labels):
        self.labels = list(labels)
        self.widths = [self.bold.measure(x) + 24 for x in self.labels]
        self.configure(width=sum(self.widths) + 8 + 2 * (len(self.labels) - 1))
        self.draw()

    def _at(self, x):
        left = 4
        for i, w in enumerate(self.widths):
            if left <= x < left + w + 2:
                return i
            left += w + 2
        return None

    def _hover(self, i):
        if i != self.hover:
            self.hover = i
            self.draw()

    def _focus(self, on):
        self.focused = on
        self.draw()

    def _click(self, e):
        i = self._at(e.x)
        if i is not None and i != self.current():
            self.choose(i)
        self.focus_set()
        return "break"

    def _step(self, d):
        i = max(0, min(len(self.labels) - 1, self.current() + d))
        if i != self.current():
            self.choose(i)
        return "break"

    def draw(self):
        try:
            self.delete("all")
        except tk.TclError:
            return
        w, h = int(self["width"]), int(self["height"])
        round_rect(self, 0, 0, w - 1, h - 1, 8, fill=field_colour(),
                   outline=ACCENT_HOVER if self.focused else "")
        lit = self.current()
        x = 4
        for i, (label, bw) in enumerate(zip(self.labels, self.widths)):
            if i == lit:
                round_rect(self, x, 4, x + bw, h - 5, 6, fill=ACCENT, outline="")
            elif i == self.hover:
                round_rect(self, x, 4, x + bw, h - 5, 6, fill=UNLIT, outline="")
            self.create_text(x + bw / 2, h / 2, text=label, fill=ON_ACCENT if i == lit else FG,
                             font=self.bold if i == lit else self.font)
            x += bw + 2


class Dropdown(tk.Canvas):
    """A drop-down on a rounded field: the chosen label and a chevron; a click opens the list just under it. Up/Down
    change it and Space/Return open the list when it has the keyboard. set_labels() replaces the choices."""

    WIDTH = 220

    def __init__(self, parent, bg, labels, current, choose, var):
        self.font = tkfont.Font(parent, font=CONTROL_FONT)
        self.current, self.choose = current, choose
        height = self.font.metrics("linespace") + 20
        super().__init__(parent, width=self.WIDTH, height=height, bg=bg, highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.hover = self.focused = False
        self.bind("<Enter>", lambda _e: self._set(hover=True))
        self.bind("<Leave>", lambda _e: self._set(hover=False))
        self.bind("<FocusIn>", lambda _e: self._set(focused=True))
        self.bind("<FocusOut>", lambda _e: self._set(focused=False))
        self.bind("<Button-1>", self.open_list)
        for key in ("<space>", "<Return>"):
            self.bind(key, self.open_list)
        self.bind("<Up>", lambda _e: (self._pick(self.current() - 1), "break")[1])
        self.bind("<Down>", lambda _e: (self._pick(self.current() + 1), "break")[1])
        var.trace_add("write", lambda *_: self.draw())
        self.refresh = self.draw
        self.set_labels(labels)

    def set_labels(self, labels):
        self.labels = list(labels)
        self.configure(width=max(self.WIDTH, min(320, max([self.font.measure(x) for x in self.labels] or [0]) + 52)))
        self.draw()

    def _set(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
        self.draw()

    def _pick(self, i):
        if 0 <= i < len(self.labels) and i != self.current():
            self.choose(i)

    def draw(self):
        try:
            self.delete("all")
        except tk.TclError:
            return
        w, h = int(self["width"]), int(self["height"])
        round_rect(self, 0, 0, w - 1, h - 1, 8, fill=UNLIT if self.hover else field_colour(),
                   outline=ACCENT_HOVER if self.focused else "")
        i = self.current()
        self.create_text(14, h / 2, text=self.labels[i] if 0 <= i < len(self.labels) else "", anchor="w", fill=FG,
                         font=self.font)
        x, y = w - 20, h / 2
        self.create_line(x - 4, y - 2, x, y + 2, x + 4, y - 2, fill=DIM, width=1.6, capstyle="round",
                         joinstyle="round")

    def open_list(self, _=None):
        """The choices in a borderless window as wide as the field, just under it (above it when it wouldn't fit on
        the screen), the current one lit. A click picks; a click outside or Escape closes it."""
        self.focus_set()
        popup = tk.Toplevel(self)
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        frame = tk.Frame(popup, bg=EDGE, padx=1, pady=1)
        frame.pack(fill="both", expand=True)
        inner = tk.Frame(frame, bg=field_colour(), pady=4)
        inner.pack(fill="both", expand=True)
        rows, lit = [], [self.current()]

        def paint():
            for j, row in enumerate(rows):
                on = j == lit[0]
                row.config(bg=ACCENT if on else field_colour(), fg=ON_ACCENT if on else FG)

        def close(_=None):
            if popup.winfo_exists():
                popup.grab_release()
                popup.destroy()
            if self.winfo_exists():
                self.focus_set()
            return "break"

        def choose_row(j):
            close()
            self._pick(j)
            return "break"

        for j, label in enumerate(self.labels):
            row = tk.Label(inner, text=label, font=CONTROL_FONT, anchor="w", padx=14, pady=5, cursor="hand2")
            row.pack(fill="x", padx=4)
            row.bind("<Enter>", lambda _, j=j: (lit.__setitem__(0, j), paint()))
            row.bind("<ButtonRelease-1>", lambda _, j=j: choose_row(j))
            rows.append(row)
        paint()

        def outside(event):
            inside = popup.winfo_containing(event.x_root, event.y_root)
            if inside is None or inside.winfo_toplevel() is not popup:
                close()

        def move(step):
            lit[0] = max(0, min(len(rows) - 1, lit[0] + step))
            paint()
            return "break"

        popup.bind("<Button-1>", outside)
        popup.bind("<Escape>", close)
        popup.bind("<Up>", lambda _: move(-1))
        popup.bind("<Down>", lambda _: move(1))
        popup.bind("<Return>", lambda _: choose_row(lit[0]))
        popup.update_idletasks()
        width, height = self.winfo_width(), popup.winfo_reqheight()
        x, y = self.winfo_rootx(), self.winfo_rooty() + self.winfo_height() + 4
        if y + height > self.winfo_screenheight():
            y = self.winfo_rooty() - height - 4
        popup.geometry(f"{width}x{height}+{x}+{y}")
        popup.focus_set()
        popup.grab_set()
        return "break"


class Group:
    """Rows of a settings page, one under another: the page itself, or a block in it that can be hidden (the
    controller's settings, the keyboard's). page is the SettingsPage its rows are searched with."""

    def __init__(self, frame, page):
        self.frame, self.page, self.next = frame, page, 0
        frame.columnconfigure(0, weight=1)

    def place(self, widget, **kw):
        widget.grid(row=self.next, column=0, sticky="ew", **kw)
        self.next += 1
        return widget


class SettingsPage(Group):
    """A page of setting rows in a scrolling area. items: its rows and headings, for the search."""

    def __init__(self, frame, name, canvas):
        super().__init__(frame, self)
        self.name, self.canvas = name, canvas
        self.items, self.keys, self.section = [], [], None


class SubTab(tk.Frame):
    """A Settings tab: its name over a gold underline when open. set_count(n) adds the search's matches."""

    def __init__(self, parent, text, command, size=11):
        super().__init__(parent, bg=PANEL, cursor="hand2")
        self.text, self.on, self.count, self.size = text, False, None, size
        self.label = tk.Label(self, text=text, font=("Segoe UI", size), fg=DIM, bg=PANEL, cursor="hand2")
        self.label.pack(pady=(0, 7))
        self.line = tk.Frame(self, bg=PANEL, height=3)
        self.line.pack(fill="x")
        for w in (self, self.label):
            w.bind("<Button-1>", lambda _e: command())
            w.bind("<Enter>", lambda _e: self.label.configure(fg=FG))
            w.bind("<Leave>", lambda _e: self.draw())

    def set_open(self, on):
        self.on = on
        self.draw()

    def set_count(self, n):
        self.count = n
        self.draw()

    def draw(self):
        text = self.text if self.count is None else f"{self.text} ({self.count})"
        faded = self.count == 0
        self.label.configure(text=text, fg=FG if self.on else (EDGE_HOVER if faded else DIM),
                             font=("Segoe UI Semibold", self.size) if self.on else ("Segoe UI", self.size))
        self.line.configure(bg=ACCENT if self.on else PANEL)


class SettingsView(tk.Frame):
    def __init__(self, master, info, on_reinstall, on_locate, on_language=None, settings=None, saved=None):
        super().__init__(master, bg=BG)
        self.info = info
        self.s = dict(settings) if settings else load_settings()
        self.on_language = on_language
        self.vars, self.combo_values, self.combo_labels, self.controls = {}, {}, {}, {}
        self.name_cells = {}  # each setting's text cell, for the "set in wwof.toml" notes under it
        self.override_labels = {}
        self.scrollers = {}
        self.bind_all("<MouseWheel>", self._wheel)
        self.bind_all("<Button-4>", lambda e: self._wheel(e, 120))
        self.bind_all("<Button-5>", lambda e: self._wheel(e, -120))
        # The game's language decides the launcher's; when it isn't English, English is offered as a backup for the
        # launcher's text only (never the game's). A game in English offers no choice (user, 4 Dec).
        choices = launcher_choices(self.s, info)
        self.s["language"] = game_language(self.s, info)
        self.vars["launcher_language"] = tk.StringVar(value=launcher_language(self.s, info))
        self.needs_rebuild = version_key(built_version(info)) < version_key(GAME_VERSION)
        self.exe_mismatch = None if self.needs_rebuild else exe_mismatch(info)
        # The footer's resting status (007's, 14 Dec): "Reinstall needed" while the game is older than this launcher
        # or isn't this install's wwof.exe, else "Ready to play".
        self.idle_status = tr("Reinstall needed") if self.needs_rebuild or self.exe_mismatch else tr("Ready to play")
        self.status = tk.StringVar(value=self.idle_status)
        self._update_shown = False

        # The footer: the status and the last save on the left, Play on the right.
        foot = tk.Frame(self, bg=BG, height=76)
        foot.pack(side="bottom", fill="x")
        foot.pack_propagate(False)
        tk.Frame(foot, bg=line_colour(), height=1).pack(side="top", fill="x")
        PillButton(foot, tr("Play"), self.play, BG, style="accent", font=("Segoe UI Semibold", 12), padx=40,
                   pady=11, icon="play").pack(side="right", padx=(0, 24))
        left = tk.Frame(foot, bg=BG)
        left.pack(side="left", fill="both", expand=True, padx=(24, 16))
        line = tk.Frame(left, bg=BG)
        line.pack(side="top", anchor="w", pady=(15, 0))
        dot = tk.Canvas(line, width=10, height=10, bg=BG, highlightthickness=0)
        dot.pack(side="left", padx=(0, 9))
        status = tk.Label(line, textvariable=self.status, font=("Segoe UI", 10), fg=FG, bg=BG, anchor="w",
                          justify="left", wraplength=560)
        status.pack(side="left")
        if self.needs_rebuild or self.exe_mismatch:
            text_link(line, tr("Reinstall now"), on_reinstall, bg=BG, font=("Segoe UI", 10, "underline")).pack(
                side="left", padx=(12, 0))
        self.last_save_label = tk.Label(left, text="", font=("Segoe UI", 9), fg=DIM, bg=BG, anchor="w")
        self.last_save_label.pack(side="top", anchor="w", padx=(19, 0), pady=(2, 0))

        def show_status(*_):
            text = self.status.get()
            colour = ready_colour() if text == tr("Ready to play") else WARN if text == tr("Reinstall needed") \
                else ACCENT
            dot.delete("all")
            dot.create_oval(1, 1, 9, 9, fill=colour, outline="")
            # A long message takes the last save's line.
            status.configure(font=("Segoe UI", 10) if len(self.status.get()) < 80 else ("Segoe UI", 9))
        self.status.trace_add("write", show_status)
        show_status()

        top = tk.Frame(self, bg=BG)
        top.pack(side="top", fill="both", expand=True)
        self._sidebar(top)
        main = tk.Frame(top, bg=PANEL)
        main.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=(14, 0))
        if self.needs_rebuild:
            self._banner(main, tr("Your game was built with {built}; this launcher is {version}. Reinstall to rebuild "
                                  "the game with this version's changes.", built=built_version(info), version=VERSION),
                         tr("Reinstall now"), on_reinstall)
        # wwof.exe isn't the build this install made, e.g. copied in from an older install (Bourne's GitHub issue 24).
        if self.exe_mismatch:
            found, expected = self.exe_mismatch
            self._banner(main, tr("wwof.exe isn't the game this install built: it's {found}, the install is "
                                  "{expected}. It may have been copied from another install. Reinstall to rebuild it.",
                                  found=found or tr("an older build"), expected=expected),
                         tr("Reinstall now"), on_reinstall)
        self.pages_frame = tk.Frame(main, bg=PANEL)
        self.pages_frame.pack(fill="both", expand=True)
        self.pages, self.settings_pages, self.tab_labels = {}, {}, {}

        self._build_settings(info, on_reinstall, on_locate, choices)
        self._build_play_page()  # after the settings: its quick settings share their variables
        self._build_saves()
        page = self._plain_page("Achievements")
        self.achievements_box = tk.Frame(page, bg=PANEL)
        self.achievements_box.pack(fill="both", expand=True)
        self._build_credits()

        self.check_updates(manual=False)
        self.check_achievements()
        self.refresh_last_save()
        # Again when the launcher comes back to the front, e.g. after a play session with it left open.
        top_level = self.winfo_toplevel()
        # Skipped once this view is gone (redrawn in another language, or swapped for the installer): the binding
        # stays on the window and the old view's labels no longer exist (user, 18 Dec: TclError on focus).
        top_level.bind("<FocusIn>", lambda e: (self.refresh_last_save(), self.refresh_overrides())
                       if e.widget is top_level and self.winfo_exists() else None, add="+")
        # A launcher setting clicked is written at the next Play, even if set back to the same value (TOUCHED). Added
        # after the window is built, so only the player's own changes (and what they cause) count. Every change is
        # saved half a second later (007's, 13 Dec: no Save settings button).
        self._save_pending = None
        for key, var in self.vars.items():
            if key in LAUNCHER_CVARS:
                var.trace_add("write", lambda *_, k=key: self._touched(k))
            var.trace_add("write", lambda *_: self._autosave())
        self._override_pending = False
        self.refresh_overrides()
        self.saved = saved if saved is not None else self._snapshot()
        opening = self.s.get("open_page")  # a redraw (the launcher language) comes back to the page it was on
        self.s.pop("open_page", None)
        self.show_tab(opening if opening in NAV or opening in SETTINGS_TABS else "Play")

    # layout ---------------------------------------------------------------
    def _sidebar(self, parent):
        side = tk.Frame(parent, bg=BG, width=SIDEBAR_WIDTH)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        inner = tk.Frame(side, bg=BG)
        inner.pack(fill="both", expand=True, padx=14, pady=(24, 16))
        # The title as the logo has it: WANTED in gold, Weapons of Fate under it.
        tk.Label(inner, text="WANTED", font=(HEAD_FONT, 28), fg=ACCENT, bg=BG, anchor="w").pack(anchor="w", padx=10)
        tk.Label(inner, text="WEAPONS OF FATE", font=(HEAD_FONT, 12), fg=FG, bg=BG, anchor="w").pack(
            anchor="w", padx=11)
        badge = tk.Label(inner, text=tr("PC PORT"), font=(HEAD_FONT, 9), fg=ON_ACCENT, bg=ACCENT, padx=7, pady=2)
        badge.pack(anchor="w", padx=11, pady=(10, 20))
        self.nav_items = {}
        for name in NAV:
            item = NavItem(inner, name, tr(name), lambda n=name: self.show_tab(n))
            item.pack(fill="x", pady=2)
            self.nav_items[name] = item
        box = tk.Frame(inner, bg=PANEL, padx=14, pady=10)
        box.pack(side="bottom", fill="x")
        tk.Label(box, text=f"v{VERSION}", font=("Segoe UI Semibold", 10), fg=FG, bg=PANEL).pack(side="left")
        self.update_link = text_link(box, tr("Check for updates"), lambda: self.check_updates(manual=True),
                                     font=("Segoe UI", 9))
        self.update_link.pack(side="right")
        self.version_box = box

    def _banner(self, parent, text, button=None, cmd=None):
        """A gold box at the top of the page for something the player should fix (rebuild, the wrong wwof.exe)."""
        box = tk.Frame(parent, bg=ACCENT)
        box.pack(side="top", fill="x", padx=24, pady=(16, 0))
        if button:
            PillButton(box, button, cmd, ACCENT, style="field", font=("Segoe UI Semibold", 9)).pack(
                side="right", padx=10, pady=8)
        wrapping(tk.Label(box, text=text, font=("Segoe UI", 9, "bold"), fg=ON_ACCENT, bg=ACCENT), 560).pack(
            side="left", fill="x", expand=True, padx=12, pady=8)

    def _heading(self, parent, title, subtitle=None):
        tk.Label(parent, text=tr(title), font=HEADING_FONT, fg=FG, bg=PANEL, anchor="w").pack(fill="x")
        if subtitle:
            wrapping(tk.Label(parent, text=tr(subtitle), font=("Segoe UI", 10), fg=DIM, bg=PANEL)).pack(
                fill="x", pady=(2, 0))

    def _plain_page(self, name, heading=True):
        """A page of the sidebar: its heading, then whatever the caller puts in the frame returned."""
        page = tk.Frame(self.pages_frame, bg=PANEL, padx=36, pady=24)
        page.place(relx=0, rely=0, relwidth=1, relheight=1)
        if heading:
            self._heading(page, name)
        body = tk.Frame(page, bg=PANEL)
        body.pack(fill="both", expand=True, pady=(14 if heading else 0, 0))
        self.pages[name] = page
        return body

    def _scroll_area(self, parent, name):
        """A scrolling column (its scroll bar's thumb shown only when the contents don't fit); returns the frame
        inside."""
        holder = tk.Frame(parent, bg=PANEL)
        canvas = tk.Canvas(holder, bg=PANEL, highlightthickness=0, bd=0)
        bar = SlimScrollbar(holder, canvas.yview, PANEL)
        inner = tk.Frame(canvas, bg=PANEL)
        window = canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=bar.set)
        # The scroll bar always keeps its room, its thumb hidden when everything fits (007's, 13 Dec: showing and
        # hiding it changed the column's width, which rewrapped the descriptions, which could show or hide it again).
        bar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        drawn = bar.draw

        def draw_bar():
            drawn()
            if bar.first <= 0 and bar.last >= 1:
                bar.itemconfigure(bar.thumb, fill=PANEL)
        bar.draw = draw_bar

        def fit(_=None):
            canvas.configure(scrollregion=(0, 0, inner.winfo_reqwidth(), inner.winfo_reqheight()))
            if inner.winfo_reqheight() <= canvas.winfo_height():
                canvas.yview_moveto(0)

        inner.bind("<Configure>", fit)
        canvas.bind("<Configure>", lambda e: (canvas.itemconfigure(window, width=e.width - 4), fit()))
        self.scrollers[name] = canvas
        return holder, inner, canvas

    def _wheel(self, event, delta=None):
        canvas = self.scrollers.get(self.s.get("tab"))
        delta = delta if delta is not None else event.delta
        try:
            if canvas is None or not canvas.winfo_exists():
                return
            first, last = canvas.yview()
            if first > 0 or last < 1:
                canvas.yview_scroll(-1 * (delta // 120 or (1 if delta > 0 else -1)), "units")
        except tk.TclError:  # a view the launcher has already swapped out
            pass

    def show_tab(self, name):
        """Opens a sidebar page, or Settings at one of its tabs."""
        if name in SETTINGS_TABS:
            self.pages["Settings"].tkraise()
            self.settings_pages[name].holder.tkraise()
            for n, label in self.tab_labels.items():
                label.set_open(n == name)
            self.settings_tab = name
            page = "Settings"
            self.s["tab"] = name
        else:
            page = name
            self.pages[name].tkraise()
            self.s["tab"] = self.settings_tab if name == "Settings" else name
        if name == "Saves":
            self.refresh_saves()
        elif name == "Achievements":
            self.refresh_achievements()
        for n, item in self.nav_items.items():
            item.set_open(n == page)
        self.open_page = name

    # pages ----------------------------------------------------------------
    def _build_play_page(self):
        """Play (007's, 13 Dec, after VODKA's): the last save, then the most used settings, the same settings as on
        the Settings tabs, and a line about the PC."""
        page = tk.Frame(self.pages_frame, bg=PANEL, padx=36, pady=24)
        page.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.pages["Play"] = page
        if launcher_text.language() != "en":
            tk.Label(page, text=tr("Translated by AI, not yet checked by native speakers."), font=("Segoe UI", 8),
                     fg=DIM, bg=PANEL, anchor="w").pack(side="bottom", fill="x", pady=(8, 0))
        holder, body, canvas = self._scroll_area(page, "Play")
        holder.pack(fill="both", expand=True)
        card = tk.Frame(body, bg=BG, padx=20, pady=16)
        card.pack(fill="x")
        tk.Label(card, text=tr("Last save").upper(), font=SECTION_FONT, fg=DIM, bg=BG, anchor="w").pack(fill="x")
        self.play_save = tk.Label(card, text="", font=("Segoe UI Semibold", 15), fg=FG, bg=BG, anchor="w")
        self.play_save.pack(fill="x", pady=(4, 0))
        self.play_save_date = tk.Label(card, text="", font=("Segoe UI", 9), fg=DIM, bg=BG, anchor="w")
        self.play_save_date.pack(fill="x")
        # An update, when there is one (_show_update).
        self.play_update = tk.Frame(body, bg=PANEL)
        self.play_update.pack(fill="x", pady=(12, 0))
        # Quick settings: a heading with "All settings" at its right, then the rows.
        head = tk.Frame(body, bg=PANEL)
        head.pack(fill="x", pady=(10, 0))
        top = tk.Frame(head, bg=PANEL)
        top.pack(fill="x", pady=(0, 6))
        text_link(top, tr("All settings") + " →", lambda: self.show_tab("Settings"),
                  font=("Segoe UI Semibold", 9)).pack(side="right")
        tk.Label(top, text=tr("Quick settings").upper(), font=SECTION_FONT, fg=DIM, bg=PANEL, anchor="w").pack(
            side="left")
        tk.Frame(head, bg=line_colour(), height=1).pack(fill="x")
        rows = tk.Frame(body, bg=PANEL)
        rows.pack(fill="x")
        # Under the quick settings (007's): the graphics card the game will use and its memory, the game's folder,
        # and whether the game was built for this launcher.
        system = tk.Frame(page, bg=PANEL)
        system.pack(side="bottom", fill="x", pady=(10, 0), before=holder)
        gpu_dot = tk.Canvas(system, width=9, height=9, bg=PANEL, highlightthickness=0)
        gpu_dot.pack(side="left", padx=(0, 7))
        gpu_label = tk.Label(system, font=("Segoe UI", 9), fg=DIM, bg=PANEL)
        gpu_label.pack(side="left", padx=(0, 22))

        def show_gpu(*_):
            found = game_gpu(self.vars["gpu"].get() if "gpu" in self.vars else self.s.get("gpu", "Auto"))
            gpu_dot.delete("all")
            gpu_dot.create_oval(1, 1, 8, 8, fill=ready_colour() if found else WARN, outline="")
            if found:
                name, vram = found
                gpu_label.configure(text=name + (f" · {vram / 2 ** 30:.1f} GiB" if vram else ""))
            else:
                gpu_label.configure(text=tr("No Vulkan graphics card found"))
        show_gpu()
        if "gpu" in self.vars:
            self.vars["gpu"].trace_add("write", show_gpu)
        folder = tk.Canvas(system, width=14, height=12, bg=PANEL, highlightthickness=0, cursor="hand2")
        folder.create_line(1, 2, 5, 2, 6, 4, 13, 4, 13, 11, 1, 11, 1, 2, fill=DIM, width=1.3, joinstyle="round")
        folder.pack(side="left", padx=(0, 6))
        link = tk.Label(system, text=tr("Game folder"), font=("Segoe UI", 9), fg=DIM, bg=PANEL, cursor="hand2")
        link.pack(side="left", padx=(0, 22))
        for w in (folder, link):
            w.bind("<Button-1>", lambda _e: self._open_folder(Path(self.info["game"])))
        build_dot = tk.Canvas(system, width=9, height=9, bg=PANEL, highlightthickness=0)
        build_dot.create_oval(1, 1, 8, 8, fill=WARN if self.needs_rebuild or self.exe_mismatch else ready_colour(),
                              outline="")
        build_dot.pack(side="left", padx=(0, 7))
        tk.Label(system, text=tr("Reinstall needed") if self.needs_rebuild or self.exe_mismatch else
                 tr("Game build {version}", version=built_version(self.info)), font=("Segoe UI", 9), fg=DIM,
                 bg=PANEL).pack(side="left")
        quick = SettingsPage(rows, "Play", canvas)
        self._choice(quick, "display_mode", "Display mode", DISPLAY_MODES,
                     desc="Borderless is quick to Alt+Tab out of. Fullscreen switches your screen to the output "
                          "resolution.")
        self._choice(quick, "resolution", "Output resolution", self.combo_values["resolution"],
                     resolution_labels, desc="The size of the picture on your screen.")
        self._choice(quick, "render_scale", "Render resolution (sharper, slower)", self.combo_values["render_scale"],
                     render_labels, desc="What the renderer draws the game's 720p at.")
        self._choice(quick, "fps", "Frame rate", FPS, ["30", "60", "90", "120", "∞"],
                     desc="60 is the original. 90, 120 and ∞ (uncapped) are new.")
        self._choice(quick, "input_device", "Input device", INPUT_DEVICES, ["Auto", "KBM", "XBOX", "PS"],
                     desc="Auto takes a controller or the keyboard and mouse, with the buttons on screen to match.")

    def _settings_page(self, name):
        holder, inner, canvas = self._scroll_area(self.settings_area, name)
        holder.place(relx=0, rely=0, relwidth=1, relheight=1)
        page = SettingsPage(inner, name, canvas)
        page.holder = holder
        self.settings_pages[name] = page
        return page

    def _build_settings(self, info, on_reinstall, on_locate, choices):
        outer = tk.Frame(self.pages_frame, bg=PANEL, padx=36, pady=24)
        outer.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.pages["Settings"] = outer
        self._heading(outer, "Settings", "Saved as you change them. The game uses them the next time it starts.")
        # The tabs: underlined, the open one in gold.
        tabs = tk.Frame(outer, bg=PANEL)
        tabs.pack(fill="x", pady=(16, 0))
        tk.Frame(outer, bg=line_colour(), height=1).pack(fill="x")
        # All in one row: the longer translations get less room between them, then a smaller size.
        for size, gap in ((11, 22), (11, 14), (10, 12), (9, 10)):
            font = tkfont.Font(self, font=("Segoe UI Semibold", size))
            if sum(font.measure(tr(n) + " (00)") + gap for n in SETTINGS_TABS) <= ROW_WIDTH:
                break
        for name in SETTINGS_TABS:
            label = SubTab(tabs, tr(name), lambda n=name: self.show_tab(n), size)
            label.pack(side="left", padx=(0, gap))
            self.tab_labels[name] = label
        # Search, the saved mark, Reset tab.
        tools = tk.Frame(outer, bg=PANEL)
        tools.pack(fill="x", pady=(12, 4))
        reset = text_link(tools, "↺ " + tr("Reset tab"), self.reset_tab, font=("Segoe UI", 9))
        reset.pack(side="right")
        mark = tk.Frame(tools, bg=PANEL)
        mark.pack(side="right", padx=(0, 18))
        self.saved_dot = tk.Canvas(mark, width=9, height=9, bg=PANEL, highlightthickness=0)
        self.saved_dot.pack(side="left", padx=(0, 6))
        self.saved_text = tk.Label(mark, text=tr("Saved"), font=("Segoe UI", 9), fg=DIM, bg=PANEL)
        self.saved_text.pack(side="left")
        self._show_saved(True)
        self._search_box(tools).pack(side="left", fill="x", expand=True, padx=(0, 18))
        self.settings_area = tk.Frame(outer, bg=PANEL)
        self.settings_area.pack(fill="both", expand=True)
        self.no_results = tk.Label(outer, text="", font=DESC_FONT, fg=DIM, bg=PANEL, anchor="w")
        self.settings_tab = "Game setup"

        # Game setup ("Game files" until 12 Dec, user) -----------------------------
        page = self._settings_page("Game setup")
        self._section(page, "Install")
        row = self._row(page, "Install location", str(info['game']) + install_summary(self.s, info))
        self._buttons_in(row, [(tr("Install again..."), on_reinstall), (tr("Locate install..."), on_locate)])
        self._remark(page, "Install again builds the game again from your disc image or extracted folder, after a "
                           "problem or for another disc. Locate install uses a game already installed somewhere else, "
                           "such as after moving it. Your saves and settings stay either way.")
        self._section(page, "Game")
        # Skip intro videos and Achievement pop-ups here since 12 Dec (user; on Display until then).
        self._choice(page, "skip_intro", "Skip intro videos", OFF_ON, ["Disabled", "Enabled"],
                     desc="Skips the Universal, Warner Bros., Top Cow and GRIN logos when the game starts. The short "
                          "legal screen still shows while the game loads.")
        self._choice(page, "hide_achievements", "Achievement pop-ups", ["on", "off"], ["Disabled", "Enabled"])
        self._toggle(page, "discord_presence", "Discord activity",
                     "While Discord is running, your profile shows the act you're playing and the game mode.")
        row = self._row(page, "Shader cache", "The renderer's pipelines, kept so later starts are quicker. Clearing "
                        "makes the next start build them again (a little slower at first).")
        self._buttons_in(row, [(tr("Clear and rebuild"), self.clear_shader_cache)])
        row = self._row(page, "Game settings file (wwof.toml)",
                        "A setting changed in wwof.toml or in the game's debug menu is kept until you change it here; "
                        "the setting shows a note while it is. This puts all of the launcher's settings back into it "
                        "at the next Play.")
        self._buttons_in(row, [(tr("Use the launcher's settings"), self.use_launcher_settings)])
        self._section(page, "Launcher")
        if len(choices) > 1:
            names = [launcher_text.NATIVE_NAMES.get(c, c) for c in choices]
            row = self._row(page, "Launcher language")
            Segmented(row.ctl, PANEL, names, lambda: choices.index(self.vars["launcher_language"].get())
                      if self.vars["launcher_language"].get() in choices else 0,
                      lambda i: self._launcher_language(choices[i]), self.vars["launcher_language"]).pack()
        self._toggle(page, "close_on_play", "Close launcher when the game starts")
        self._section(page, "Updates")
        row = self._row(page, tr("Launcher {version}", version=VERSION))
        self._buttons_in(row, [(tr("Check for updates"), lambda: self.check_updates(manual=True))])
        # An update's details: the new version, Download and update, What's new.
        self.update_row = row.extra()
        self._section(page, "Help")
        row = self._row(page, "Open logs", "If the game crashes or misbehaves: the logs show what happened, and a "
                        "crash report gathers them into one file to send with a bug report.")
        self._buttons_in(row, [(tr("Open logs"), self.open_logs), (tr("Save crash report"), self.crash_report)])
        self._toggle(page, "detailed_logs", "Detailed logs",
                     "The renderer's status lines every 10 seconds instead of every minute. Turn on when a developer "
                     "asks for logs. Each start begins a new log; the one before is kept as game.previous.log.")

        # Display -------------------------------------------------------------
        page = self._settings_page("Display")
        self._section(page, "Window")
        self._choice(page, "display_mode", "Display mode", DISPLAY_MODES,
                     desc="Fullscreen switches your screen to the output resolution: the screen may go black for a "
                          "moment at the start and on Alt+Tab. Borderless covers the screen and keeps your desktop's "
                          "resolution: quick to Alt+Tab out of. Windowed plays in a window the size of the output "
                          "resolution.")
        # The screen (the SDK's monitor): shown when Windows has more than one, or one was picked before. 1 isn't
        # offered: the SDK's 1 is the primary screen, as 0 is.
        screens = monitor_count()
        saved_screen = int(self.s.get("monitor", "0"))
        if screens > 1 or saved_screen > 1:
            values = ["0"] + [str(n) for n in range(2, max(screens, saved_screen) + 1)]
            labels = [tr("Main")] + [tr("Screen {n}", n=n) for n in values[1:]]
            self._choice(page, "monitor", "Screen", values, labels, listed=True,
                         desc="The screen the game opens on, in Windows' order (Settings > System > Display numbers "
                              "them).")
        # Screen ratio, then the output resolutions of that shape (Bourne's, user 11 Dec).
        self._choice(page, "screen_ratio", "Screen ratio", RATIOS,
                     desc="Your screen's shape. 16:10 and 21:9 (ultrawide) are experimental: the game draws a "
                          "picture of that shape with the view narrowed or widened to match, and the menus and HUD "
                          "spread to its edges.")
        self._choice(page, "resolution", "Output resolution", ratio_resolutions(self.s["screen_ratio"]),
                     resolution_labels, desc="The size of the picture on your screen.")
        self._choice(page, "vsync", "V-sync", VSYNC, ["Disabled", "Enabled"],
                     desc="Off can smooth heavy scenes, with some tearing.")
        self._section(page, "Picture")
        self._choice(page, "render_scale", "Render resolution (sharper, slower)", render_scales(self.s["resolution"]),
                     render_labels,
                     desc="The game draws at 720p; the render resolution is what the native renderer draws it at. "
                          "Output resolution is the size of the picture on your screen. Higher render resolutions are "
                          "new in this game: report anything that looks wrong at them.")
        self._choice(page, "aa", "Anti-aliasing", AA, ["Off", "SMAA", "FXAA"])
        if IS_WINDOWS:  # the Linux SDK is built without FidelityFX (tools/build_sdk.sh)
            self._choice(page, "upscaling", "Upscaling", UPSCALING, ["Bilinear", "FSR 1", "CAS"],
                         desc="How the picture is scaled to your screen. FSR 1 upscales with sharper edges than "
                              "bilinear: best with a render resolution below the output (e.g. 1440p on a 4K screen).")
        # Field of view (11 Dec; src/fov.cpp) and aiming zoom (12 Dec; --aim_zoom).
        self._choice(page, "fov", "Field of view", FOV_SCALES, ["Original", "+10%", "+20%", "+30%", "+40%"],
                     desc="Widens every camera's view: more of the scene on screen, things a little smaller. Aiming "
                          "and cutscenes widen too, in proportion.")
        self._choice(page, "aim_zoom", "Aiming zoom", AIM_ZOOMS, ["None", "50%", "75%", "Original", "125%", "150%"],
                     desc="How far the view zooms in while you aim: Original is the game's, None keeps the normal "
                          "view, 150% zooms in further.")
        self.vars["resolution"].trace_add("write", lambda *_: self._display_changed())
        self.vars["screen_ratio"].trace_add("write", lambda *_: self._display_changed())
        self._section(page, "Frame rate")
        self._choice(page, "fps", "Frame rate", FPS, ["30", "60", "90", "120", "∞"],  # ∞: uncapped
                     desc="60 is the original. 90, 120 and ∞ (uncapped) are new: report anything that runs too "
                          "fast or too slow. With V-sync on, the frame rate stays at or below your screen's refresh "
                          "rate.")
        self._section(page, "Overlays")
        self._choice(page, "fps_counter", "FPS counter", FPS_COUNTER, ["Off", "FPS", "Detailed"])

        # Graphics ------------------------------------------------------------
        page = self._settings_page("Graphics")
        self._section(page, "Picture")
        self._slider(page, "brightness", "Brightness (%)", 50, 200, 5,
                     "On top of the game's own brightness setting (Options in the game). Black and white stay as "
                     "they are.")
        self._choice(page, "texture_filtering", "Texture filtering", TEXTURE_FILTERING,
                     ["Original", "4x", "8x", "16x"],
                     desc="Keeps floors and walls sharp at an angle. The HUD and text keep the game's own filtering.")
        self._toggle(page, "full_res_lighting", "Full-resolution lighting",
                     "The game draws its 3D scene and lighting at 1120x640 and stretches it to 720p. On: the full "
                     "1280x720 (sharper, a little slower), multiplied by the render resolution as before.")
        self._toggle(page, "motion_blur", "Motion blur",
                     "The game's blur on fast movement. Off for a sharper picture while things move. Depth of field "
                     "isn't adjustable yet.")
        self._section(page, "Performance")
        self._choice(page, "render_threads", "Render threads", RENDER_THREADS, ["Auto", "1", "2", "3", "4"],
                     desc=tr("2 records the drawing on a second thread: faster in busy scenes. 3 also copies textures "
                             "on a third thread, for fewer hitches when areas load. 4 also copies the game's changing "
                             "data on a fourth. Auto picks {n} on this PC. Go back to 1 if the picture flickers or "
                             "objects go missing.", n=auto_render_threads()))
        # The graphics card (user, 7 Dec; the SDK's vulkan_device), saved by name. Shown whenever Vulkan lists a card,
        # or a card was picked before.
        gpus = vulkan_gpus()
        if gpus or self.s.get("gpu", "Auto") != "Auto":
            values = ["Auto"] + [g for g in gpus if g]
            if self.s.get("gpu") not in values:
                values.append(self.s["gpu"])  # a card that isn't there now: kept, and Auto is used
            short = ["Auto"] + [g if len(g) <= 36 else g[:35] + "…" for g in values[1:]]
            self._choice(page, "gpu", "Graphics card", values, short, listed=True,
                         desc="Auto uses a dedicated graphics card before a built-in one. Pick one if the game starts "
                              "on the wrong card (laptops with two).")

        # Audio ---------------------------------------------------------------
        # No game language setting: the disc decides it, or on a multi-language disc the choice made in the
        # installer (a reinstall changes it). User, 4 Dec.
        page = self._settings_page("Audio")
        self._section(page, "Output")
        self._choice(page, "speakers", "Speaker setup", SPEAKERS,
                     desc="Auto follows Windows: 5.1 when your sound device is set up for surround, otherwise stereo. "
                          "Stereo always mixes down to two speakers. Headphones does the same with the sounds from "
                          "behind you quieter.")
        self._choice(page, "audio_buffer", "Audio buffer", AUDIO_BUFFER,
                     desc="Raise if the sound crackles or cuts out: the game gets more time to prepare its sound. "
                          "Each step adds a little delay (Normal about 40 ms, Large 85 ms, Largest 170 ms).")
        self._section(page, "Mix")
        self._toggle(page, "dialogue_boost", "Dialogue boost",
                     "Speech clearer over gunfire and music: voices stay as loud, everything else goes a little "
                     "quieter.")
        self._toggle(page, "background_mute", "Mute in the background",
                     "No sound while you're in another window (Alt+Tab); it comes back when you return to the game.")
        self._toggle(page, "combat_music", "Combat music",
                     "The music that takes over during every fight. Disabled, the level's own music keeps playing "
                     "through fights.")

        # Controls ------------------------------------------------------------
        page = self._settings_page("Controls")
        self._section(page, "Input")
        self._choice(page, "input_device", "Input device", INPUT_DEVICES, ["Auto", "KBM", "XBOX", "PS"],
                     desc="Auto plays with a controller or the keyboard and mouse: the buttons on screen follow the "
                          "one you used last, Xbox or PlayStation to match your controller.")
        # Only the chosen device's settings are shown: controller ones for Auto, Xbox and PlayStation, keyboard ones
        # for keyboard and mouse (user, 6 Dec).
        pad = self._group(page)
        self.pad_settings = pad.frame
        self._section(pad, "Controller")
        self._slider(pad, "deadzone", "Extra stick dead zone (%)", 0, 40, 1,
                     "On top of the game's own; raise it if the camera or Wesley drifts on his own. 0: the game's "
                     "alone.")
        self._toggle(pad, "vibration", "Controller vibration")
        # Gyro aiming (user, 14 Dec, from the 007 port): its own block, so it can go with an Xbox controller picked
        # (Xbox pads have no gyro) and say "PS only" under Auto (_input_device_changed).
        gyro = self._group(pad)
        self.gyro_block = gyro.frame
        self.gyro_heading = self._section(gyro, "Gyro aiming")
        self._toggle(gyro, "gyro_enabled", "Gyro aiming",
                     "Aim by turning the controller: a DualShock 4 or DualSense (Xbox controllers have no gyro). If "
                     "Steam is running, turn Steam Input off for the game, or Steam keeps the gyro.")
        # The other gyro settings show only while Gyro aiming is on.
        more = self._group(gyro)
        self._toggle(more, "gyro_ads", "Only while aiming", "The gyro turns the view only while L2 is held.")
        self._slider(more, "gyro_sensitivity", "Gyro sensitivity (%)", 50, 300, 10,
                     "100 turns the view as far as the controller turns.")
        self._toggle(more, "gyro_invert", "Invert gyro up/down")

        def gyro_shown(*_):
            if self.vars["gyro_enabled"].get():
                more.frame.grid()
            else:
                more.frame.grid_remove()
        self.vars["gyro_enabled"].trace_add("write", gyro_shown)
        gyro_shown()
        kbm = self._group(page)
        self.kbm_settings = kbm.frame
        self._section(kbm, "Keyboard and mouse")
        self._slider(kbm, "mouse_sensitivity", "Mouse sensitivity (%)", 10, 300, 5,
                     "How fast the camera turns with the mouse. 100 is the default.")
        self._toggle(kbm, "mouse_invert", "Invert mouse up/down")
        # Curving a bullet with the mouse (user, 12 Dec): keyboard and mouse only, like the rest of this group.
        self._slider(kbm, "curve_sensitivity", "Curve sensitivity (%)", 25, 300, 5,
                     "How far the mouse bends a curved bullet while you hold Shift: higher bends it with less "
                     "movement. 100 is the default.")
        self._remark(kbm, "The prompts show your keys, or a controller's buttons while you use one. Hold the back key "
                          "(E) on the title menu to quit. Every key is on the Control maps tab.")
        self.vars["input_device"].trace_add("write", lambda *_: self._input_device_changed())
        self._input_device_changed()

        # Control maps (user, 14 Dec, as 007's): the controller's, with the Xbox and PlayStation names side by side,
        # and the keyboard's.
        maps = self._settings_page("Control maps")
        self._section(maps, "Controller map")
        self._pad_table(maps.place(tk.Frame(maps.frame, bg=PANEL), pady=(10, 4)))
        self._section(maps, "Keyboard and mouse map")
        self._control_map(maps.place(tk.Frame(maps.frame, bg=PANEL), pady=(10, 4)), KBM_MAP)

        # Cheats (user, 14 Dec): the game's Gameplay Enhancements always on, without their codes (src/cheats.cpp).
        page = self._settings_page("Cheats")
        self._remark(page, "The game's Gameplay Enhancements (its cheat codes), without entering a code. While any "
                           "of the five below is on, achievements can't be earned, as in the game.")
        self._section(page, "Unlocks")
        self._toggle(page, "cheat_unlock_all", "Unlock all enhancements",
                     "As if every code were entered and every enhancement earned: the characters and the special "
                     "suit, Headshot, Close Combat and Time Attack (Start New Game), Cinematic Mode (Options) and the "
                     "pause menu's Gameplay Enhancements. Not saved to your profile: off again, they're locked again.")
        self._section(page, "Play as")
        self._choice(page, "player_character", "Character", PLAYER_CHARACTERS, PLAYER_CHARACTER_LABELS,
                     desc="Every level starts as this character, whatever the game's own character choice. Sloan, "
                          "Spider (Araña), Cathy, Pekwarski and Caroline are characters from the game's files it "
                          "never lets you play. From the next level or checkpoint load.", listed=True)
        self._section(page, "Always on")
        for key, (name, desc) in CHEATS.items():
            self._toggle(page, key, name, desc)

    def _build_saves(self):
        """Saves (007's): the summary with the four buttons, then the saves as a striped table."""
        box = self._plain_page("Saves")
        self.saves_label = wrapping(tk.Label(box, text="", font=("Segoe UI", 9), fg=DIM, bg=PANEL))
        self.saves_label.pack(fill="x")
        row = tk.Frame(box, bg=PANEL)
        row.pack(fill="x", pady=(10, 0))
        for i, (text, cmd) in enumerate(((tr("Open saves folder"), self.open_saves),
                                         (tr("Back up saves"), self.backup_saves),
                                         (tr("Restore saves..."), self.restore_saves),
                                         (tr("Refresh"), self.refresh_saves))):
            PillButton(row, text, cmd, PANEL).pack(side="left", padx=(0 if i == 0 else 8, 0))
        style = ttk.Style(self)
        style.configure("Saves.Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, rowheight=32,
                        borderwidth=0, relief="flat", font=("Segoe UI", 9))
        style.layout("Saves.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])  # no border
        style.configure("Saves.Treeview.Heading", font=SECTION_FONT, background=PANEL,
                        foreground=DIM, relief="flat", borderwidth=0, padding=(6, 8))
        style.map("Saves.Treeview.Heading", background=[("active", PANEL)], relief=[("active", "flat")])
        style.map("Saves.Treeview", background=[("selected", UNLIT_HOVER)], foreground=[("selected", FG)])
        tree_box = tk.Frame(box, bg=PANEL)
        tree_box.pack(fill="both", expand=True, pady=(16, 0))
        self.saves_tree = ttk.Treeview(tree_box, style="Saves.Treeview", show="headings",
                                       columns=("name", "modified", "size"))
        self.saves_tree.tag_configure("odd", background=ODD_ROW)  # every other row a shade lighter
        for col, text, width in (("name", "Save", 300), ("modified", "Last saved", 150), ("size", "Size", 70)):
            anchor = "e" if col == "size" else "w"
            self.saves_tree.heading(col, text=tr(text, "column").upper(), anchor=anchor)
            self.saves_tree.column(col, width=width, anchor=anchor, stretch=col != "size")
        bar = SlimScrollbar(tree_box, self.saves_tree.yview, PANEL)
        self.saves_tree.configure(yscrollcommand=bar.set)
        self.saves_tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.saves_tree.bind("<Double-1>", lambda e: self.open_save_folder())

    def _build_credits(self):
        """Credits: what the port is built on, as in the README's "Credits and licences"."""
        body = self._plain_page("Credits")
        holder, inner, _ = self._scroll_area(body, "Credits")
        holder.pack(fill="both", expand=True)
        for title, text, url in CREDITS:
            row = tk.Frame(inner, bg=PANEL)
            row.pack(fill="x")
            line = tk.Frame(row, bg=PANEL)
            line.pack(fill="x", pady=10)
            if url:
                text_link(line, url.split("://", 1)[-1], lambda u=url: webbrowser.open(u)).pack(
                    side="right", anchor="n", padx=(24, 0))
            tk.Label(line, text=title, font=NAME_FONT, fg=FG, bg=PANEL, anchor="w").pack(fill="x")
            wrapping(tk.Label(line, text=tr(text), font=DESC_FONT, fg=DIM, bg=PANEL), 480).pack(fill="x", pady=(2, 0))
            tk.Frame(row, bg=line_colour(), height=1).pack(fill="x")
        wrapping(tk.Label(inner, text=tr("Wanted: Weapons of Fate is a trademark of its owners. This project is not "
                                         "affiliated with or endorsed by Warner Bros. Interactive Entertainment, GRIN, "
                                         "Universal Pictures or Microsoft."), font=("Segoe UI", 8), fg=DIM,
                          bg=PANEL)).pack(fill="x", pady=(16, 0))

    # rows -----------------------------------------------------------------
    def _group(self, parent):
        """A block of rows in a page that can be hidden as one (frame.grid_remove())."""
        frame = parent.place(tk.Frame(parent.frame, bg=PANEL))
        return Group(frame, parent.page)

    def _section(self, group, text, remark=None):
        """A group's heading: small capitals over a line. remark: a sentence under it about the whole group."""
        frame = tk.Frame(group.frame, bg=PANEL)
        label = tk.Label(frame, text=tr(text).upper(), font=SECTION_FONT, fg=ACCENT, bg=PANEL, anchor="w")
        label.pack(fill="x", pady=(22 if group.next or group is not group.page else 6, 6))
        if remark:
            wrapping(tk.Label(frame, text=tr(remark), font=DESC_FONT, fg=DIM, bg=PANEL)).pack(fill="x", pady=(0, 6))
        tk.Frame(frame, bg=line_colour(), height=1).pack(fill="x")
        group.place(frame)
        item = {"frame": frame, "section": True, "text": f"{tr(text)} {text}".lower(), "visible": []}
        group.page.items.append(item)
        group.page.section = item
        # The gyro heading's text changes with the input device (_input_device_changed).
        label.set_text = lambda t: label.configure(text=t.upper())
        return label

    def _remark(self, group, text, colour=None):
        """A sentence on its own about the page or the row above it (hidden while searching)."""
        label = wrapping(tk.Label(group.frame, text=tr(text), font=DESC_FONT, fg=colour or ACCENT_HOVER, bg=PANEL))
        group.place(label, pady=(10, 4))
        group.page.items.append({"frame": label, "remark": True, "text": ""})

    def _row(self, group, name, desc=None, key=None):
        """A setting's row: its name and description on the left, its control (row.ctl) on the right, a line under
        it. row.extra() is a frame under both for longer contents (an update)."""
        row = tk.Frame(group.frame, bg=PANEL)
        line = tk.Frame(row, bg=PANEL)
        line.pack(fill="x", pady=10)
        ctl = tk.Frame(line, bg=PANEL)
        ctl.pack(side="right", padx=(24, 0))
        text = tk.Frame(line, bg=PANEL)
        text.pack(side="left", fill="x", expand=True)
        name_text = tr(name)
        tk.Label(text, text=name_text, font=NAME_FONT, fg=FG, bg=PANEL, anchor="w", justify="left").pack(fill="x")
        desc_text = tr(desc) if desc else ""
        desc_label = None
        if desc:
            desc_label = wrapping(tk.Label(text, text=desc_text, font=DESC_FONT, fg=DIM, bg=PANEL))
            desc_label.pack(fill="x", pady=(2, 0))
        separator = tk.Frame(row, bg=line_colour(), height=1)
        separator.pack(side="bottom", fill="x")
        group.place(row)
        holder = types.SimpleNamespace(frame=row, ctl=ctl, text=text)

        def fit():
            # Once the control is made: the description wraps in the room the row leaves beside it.
            try:
                room = max(220, ROW_WIDTH - ctl.winfo_reqwidth() - 24)
                text.wrap = room
                if desc_label is not None:
                    desc_label.configure(wraplength=room)
            except tk.TclError:
                pass
        self.after_idle(fit)

        def extra():
            frame = tk.Frame(row, bg=PANEL)
            frame.pack(fill="x", pady=(0, 10), before=separator)
            return frame
        holder.extra = extra
        words = " ".join({name_text, str(getattr(name_text, "english", name)), desc_text,
                          str(getattr(desc_text, "english", desc or ""))}).lower()
        if group.page.section is not None:  # "keyboard sensitivity" finds Mouse sensitivity under Keyboard and mouse
            words += " " + group.page.section["text"]
        group.page.items.append({"frame": row, "text": words, "section_item": group.page.section})
        if key:
            self.name_cells[key] = text
            group.page.keys.append(key)
        return holder

    def _buttons_in(self, row, buttons):
        for i, (text, cmd) in enumerate(buttons):
            PillButton(row.ctl, text, cmd, PANEL).pack(side="left", padx=(0 if i == 0 else 8, 0))

    def _choice(self, group, key, text, values, labels=None, desc=None, listed=False):
        """A settings row choosing one of a few values: side by side when they're few and short, else a drop-down.
        labels: the words shown (translated), shorter than the saved values, which stay as they were so existing
        settings keep working; or a function giving them for a list of values (the resolutions, whose values change
        with the screen ratio: _set_combo_values). A second row for a setting (Play's quick settings) shares its
        variable and follows the same values."""
        values = list(values)
        fresh = key not in self.vars
        if fresh:
            self.vars[key] = tk.StringVar(value=self.s[key] if self.s[key] in values else DEFAULTS[key])
            self.combo_values[key] = values
            self.combo_labels[key] = labels if callable(labels) else (lambda vals, fixed=list(labels or values): fixed)
            self.controls[key] = []
        v = self.vars[key]
        row = self._row(group, text, desc, key if fresh else None)
        shown = self._choice_labels(key)
        current = lambda: self.combo_values[key].index(v.get()) if v.get() in self.combo_values[key] else 0
        choose = lambda i: v.set(self.combo_values[key][i])
        if not listed and len(shown) <= SEGMENT_COUNT and sum(len(x) for x in shown) <= SEGMENT_CHARS:
            control = Segmented(row.ctl, PANEL, shown, current, choose, v)
        else:
            control = Dropdown(row.ctl, PANEL, shown, current, choose, v)
        control.pack()
        self.controls[key].append(control)
        return row

    def _choice_labels(self, key):
        return [tr_label(x) for x in self.combo_labels[key](self.combo_values[key])]

    def _set_combo_values(self, key, values):
        values = list(values)
        if values == self.combo_values.get(key):
            return
        self.combo_values[key] = values
        for control in self.controls.get(key, ()):
            control.set_labels(self._choice_labels(key))

    def _toggle(self, group, key, text, desc=None):
        """An on/off setting: Disabled | Enabled segments (user, 12 Dec: every on/off setting a selector)."""
        fresh = key not in self.vars
        if fresh:
            self.vars[key] = tk.BooleanVar(value=bool(self.s[key]))
        v = self.vars[key]
        row = self._row(group, text, desc, key if fresh else None)
        Segmented(row.ctl, PANEL, [tr("Disabled"), tr("Enabled")], lambda: 1 if v.get() else 0,
                  lambda i: v.set(i == 1), v).pack()
        return row

    def _slider(self, group, key, text, lo, hi, step, desc=None):
        fresh = key not in self.vars
        if fresh:
            self.vars[key] = tk.IntVar(value=int(self.s[key]))
        v = self.vars[key]
        row = self._row(group, text, desc, key if fresh else None)
        unit = "°" if "degrees" in text else "%" if "(%)" in text else ""
        self._slide_bar(row.ctl, v, lo, hi, step, unit).pack()

    def _slide_bar(self, parent, v, lo, hi, step, unit=""):
        """A slider: a thin trough, gold up to a round gold knob, the value on the right. Click or drag anywhere on
        it; Left/Right (and the wheel) move one step when it has the keyboard."""
        holder = tk.Frame(parent, bg=PANEL)
        bar = tk.Canvas(holder, height=24, width=180, bg=PANEL, highlightthickness=1, highlightbackground=PANEL,
                        highlightcolor=ACCENT_HOVER, cursor="hand2", takefocus=1)
        bar.pack(side="left")
        value = tk.Label(holder, font=("Segoe UI Semibold", 10), fg=FG, bg=PANEL, width=5, anchor="e")
        value.pack(side="left", padx=(6, 0))
        pad = 9

        def clamp(x):
            x = lo + round((x - lo) / step) * step
            return max(lo, min(hi, x))

        def draw(*_):
            try:
                cur = clamp(int(v.get()))
            except (tk.TclError, ValueError):
                cur = lo
            w = max(bar.winfo_width() - 2, 40)
            x0, x1, y = pad, w - pad, 12
            x = x0 + (x1 - x0) * (cur - lo) / (hi - lo) if hi > lo else x0
            bar.delete("all")
            round_rect(bar, x0, y - 2, x1, y + 2, 2, fill=TRACK_OFF, outline="")
            round_rect(bar, x0, y - 2, x, y + 2, 2, fill=ACCENT, outline="")
            bar.create_oval(x - 8, y - 8, x + 8, y + 8, fill=ACCENT, outline=KNOB, width=2)
            value.config(text=f"{cur}{unit}")

        def pick(e):
            w = max(bar.winfo_width() - 2, 40)
            frac = (e.x - pad) / max(w - 2 * pad, 1)
            v.set(clamp(lo + frac * (hi - lo)))
            bar.focus_set()
            return "break"

        def nudge(d):
            v.set(clamp(int(v.get()) + d * step))
            return "break"

        bar.bind("<Button-1>", pick)
        bar.bind("<B1-Motion>", pick)
        bar.bind("<Left>", lambda _e: nudge(-1))
        bar.bind("<Right>", lambda _e: nudge(1))
        bar.bind("<Configure>", draw)
        v.trace_add("write", draw)
        draw()
        return holder

    def _control_map(self, frame, rows, columns=2):
        """A control map: (control, action) pairs in two columns (007's)."""
        half = (len(rows) + columns - 1) // columns
        for column in (1, 4)[:columns]:  # the action columns take the spare room
            frame.columnconfigure(column, weight=1)
        for i, (control, action) in enumerate(rows):
            r, c = i % half, (i // half) * 3
            tk.Label(frame, text=tr(control), font=("Segoe UI", 9, "bold"), fg=FG, bg=PANEL, anchor="w"
                     ).grid(row=r, column=c, sticky="w", padx=(0, 10), pady=3)
            tk.Label(frame, text=tr(action), font=("Segoe UI", 9), fg=DIM, bg=PANEL, anchor="w", justify="left",
                     wraplength=210).grid(row=r, column=c + 1, sticky="w", padx=(0, 28), pady=3)

    def _pad_table(self, frame):
        """The controller map with both controllers' names side by side (007's): Xbox, PlayStation, what it does."""
        frame.columnconfigure(2, weight=1)
        for col, head in enumerate(("XBOX", "PLAYSTATION")):
            tk.Label(frame, text=head, font=SECTION_FONT, fg=DIM, bg=PANEL, anchor="w").grid(
                row=0, column=col, sticky="w", padx=(0, 28), pady=(0, 4))
        for r, (xbox, ps, action) in enumerate(PAD_MAP, start=1):
            for col, (text, font, colour) in enumerate(((tr(xbox), ("Segoe UI", 9, "bold"), FG),
                                                        (tr(ps), ("Segoe UI", 9, "bold"), FG),
                                                        (tr(action), ("Segoe UI", 9), DIM))):
                tk.Label(frame, text=text, font=font, fg=colour, bg=PANEL, anchor="w").grid(
                    row=r, column=col, sticky="w", padx=(0, 28), pady=3)

    def _input_device_changed(self):
        device = self.vars["input_device"].get()
        # Auto: both groups (a controller and the keyboard and mouse, 18 Dec).
        if device in ("Auto", "Keyboard and mouse"):
            self.kbm_settings.grid()
        else:
            self.kbm_settings.grid_remove()
        if device == "Keyboard and mouse":
            self.pad_settings.grid_remove()
        else:
            self.pad_settings.grid()
        # Gyro aiming: PlayStation pads only (007's): hidden for Xbox, labelled "PS only" under Auto.
        if device == "Xbox controller":
            self.gyro_block.grid_remove()
        else:
            self.gyro_block.grid()
            self.gyro_heading.set_text(tr("Gyro aiming (PS only)") if device == "Auto" else tr("Gyro aiming"))

    def _display_changed(self):
        """Keep the output and render resolutions consistent with the screen ratio and each other (Bourne's)."""
        if "render_scale" not in self.controls:
            return  # still building the page
        outputs = ratio_resolutions(self.vars["screen_ratio"].get())
        self._set_combo_values("resolution", outputs)
        if self.vars["resolution"].get() not in outputs:
            # The other ratio's output was chosen: its counterpart (1440p <-> 3440x1440), else the ratio's default.
            fallback = {RATIOS[1]: SIXTEEN_TEN[1], RATIOS[2]: ULTRAWIDE[1]}
            self.vars["resolution"].set(fallback.get(self.vars["screen_ratio"].get(), "1440p"))
            return  # the trace comes back here
        resolution = self.vars["resolution"].get()
        self._set_combo_values("render_scale", render_scales(resolution))
        wanted = matching_scale(resolution, self.vars["render_scale"].get())
        if wanted != self.vars["render_scale"].get():
            self.vars["render_scale"].set(wanted)

    # search, saving -------------------------------------------------------
    def _search_box(self, parent):
        frame = tk.Frame(parent, bg=field_colour(), padx=12, pady=8, highlightthickness=1,
                         highlightbackground=field_colour(), highlightcolor=ACCENT_HOVER)
        glass = tk.Canvas(frame, width=15, height=15, bg=field_colour(), highlightthickness=0)
        glass.create_oval(1, 1, 11, 11, outline=DIM, width=1.6)
        glass.create_line(10, 10, 14, 14, fill=DIM, width=1.6, capstyle="round")
        glass.pack(side="left", padx=(0, 10))
        self.search = tk.StringVar()
        entry = tk.Entry(frame, textvariable=self.search, font=("Segoe UI", 10), bg=field_colour(), fg=FG, bd=0,
                         relief="flat", insertbackground=FG, highlightthickness=0)
        entry.pack(side="left", fill="x", expand=True)
        hint = tk.Label(frame, text=tr("Find a setting…"), font=("Segoe UI", 10), fg=DIM, bg=field_colour())

        def placeholder(*_):
            if self.search.get() or entry is entry.focus_get():
                hint.place_forget()
            else:
                hint.place(in_=entry, x=0, rely=0.5, anchor="w")
        entry.bind("<FocusIn>", lambda _e: (frame.configure(highlightbackground=ACCENT_HOVER), placeholder()))
        entry.bind("<FocusOut>", lambda _e: (frame.configure(highlightbackground=field_colour()), placeholder()))
        entry.bind("<Escape>", lambda _e: self.search.set(""))
        hint.bind("<Button-1>", lambda _e: entry.focus_set())
        self.search.trace_add("write", lambda *_: (placeholder(), self._filter()))
        self.after_idle(placeholder)
        return frame

    def _filter(self):
        """Shows only the rows whose name or description has the search's words, on every settings tab; each tab's
        name says how many it has, and a tab without any is skipped to one with some."""
        words = self.search.get().lower().split()
        counts = {}
        for name, page in self.settings_pages.items():
            n = 0
            for item in page.items:
                if item.get("section"):
                    item["visible"] = []
                    continue
                shown = not item.get("remark") if words else True
                if not item.get("remark"):
                    shown = all(w in item["text"] for w in words)
                    if shown:
                        n += 1
                        if item.get("section_item") is not None:
                            item["section_item"]["visible"].append(item)
                if shown:
                    item["frame"].grid()
                else:
                    item["frame"].grid_remove()
            for item in page.items:
                if item.get("section"):
                    if not words or item["visible"]:
                        item["frame"].grid()
                    else:
                        item["frame"].grid_remove()
            counts[name] = n
            page.canvas.yview_moveto(0)
        for name, label in self.tab_labels.items():
            label.set_count(counts[name] if words else None)
        if words and not counts.get(self.settings_tab):
            best = next((n for n in SETTINGS_TABS if counts.get(n)), None)
            if best:
                self.show_tab(best)
        if words and not any(counts.values()):
            self.no_results.configure(text=tr("No settings match “{query}”.", query=self.search.get().strip()))
            self.no_results.place(in_=self.settings_area, x=0, y=16)
        else:
            self.no_results.place_forget()

    def _autosave(self):
        if self._save_pending:
            self.after_cancel(self._save_pending)
        self._show_saved(False)
        self._save_pending = self.after(500, self._save_now)

    def _save_now(self):
        self._save_pending = None
        try:
            save_settings(self.collect())
        except OSError as e:
            self.status.set(tr("Couldn't save the settings: {error}", error=e))
            return
        self.saved = self._snapshot()
        self._show_saved(True)

    def _show_saved(self, saved):
        try:
            self.saved_dot.delete("all")
            self.saved_dot.create_oval(1, 1, 8, 8, fill=ready_colour() if saved else EDGE, outline="")
            self.saved_text.configure(text=tr("Saved") if saved else tr("Saving…"))
        except (tk.TclError, AttributeError):
            pass

    def reset_tab(self):
        """↺ Reset tab: the open settings tab's settings back to their defaults (asked first)."""
        page = self.settings_pages[self.settings_tab]
        if not messagebox.askyesno(tr("Reset tab"), tr("Put the {tab} settings back to their defaults?",
                                                        tab=tr(self.settings_tab))):
            return
        for key in page.keys:
            if key in self.vars and key in DEFAULTS and key != "launcher_language":
                self.vars[key].set(DEFAULTS[key])

    def _touched(self, key):
        TOUCHED.add(key)
        if not self._override_pending:  # once per burst of changes (one click can set several settings)
            self._override_pending = True
            self.after_idle(self.refresh_overrides)

    def _toml_preview(self):
        """What Play would do to wwof.toml now: (kept names, the file's values)."""
        s = dict(self.collect())
        screen = (self.winfo_screenwidth(), self.winfo_screenheight())
        wanted = game_cvars(s, screen)
        force = set(wanted) if FORCE_ALL["on"] else touched_cvars(TOUCHED)
        toml = game_tomls(self.info)[0]
        state, kept, _ = sync_game_toml(toml, wanted, (s.get("toml_written") or {}).get(toml.name) or {}, force,
                                        write=False)
        return kept, state["file"]

    def refresh_overrides(self):
        """Under each launcher setting that wwof.toml overrides (a value kept from there), a note with the value the
        game will use (Bourne's GitHub issue 24: Frame rate showed 30 but the toml's frame_rate = 60 was used)."""
        self._override_pending = False
        if not self.winfo_exists():  # redrawn in another language since this was scheduled
            return
        try:
            kept, values = self._toml_preview()
        except (OSError, KeyError, ValueError, IndexError):
            kept, values = [], {}
        for key, cell in self.name_cells.items():
            names = [n for n in LAUNCHER_CVARS.get(key, ()) if n in kept]
            label = self.override_labels.get(key)
            if not names:
                if label:
                    label.pack_forget()
                continue
            text = tr("Set in wwof.toml, which the game uses: {values}. Click this setting to use the launcher's value "
                      "again.", values=", ".join(f"{n} = {values.get(n, '?')}" for n in names))
            if label is None:
                label = wrapping(tk.Label(cell, font=("Segoe UI", 8, "bold"), fg=ACCENT_HOVER, bg=PANEL),
                                 getattr(cell, "wrap", 400))
                self.override_labels[key] = label
            label.configure(text=text)
            label.pack(fill="x", pady=(2, 0))

    def use_launcher_settings(self):
        FORCE_ALL["on"] = True
        self.refresh_overrides()
        self.status.set(tr("At the next Play, all of the launcher's settings go into wwof.toml, replacing settings "
                           "changed there or in the game's debug menu."))

    def _launcher_language(self, choice):
        """A launcher language picked: saved at once on its own, then the launcher is drawn again in it."""
        self.vars["launcher_language"].set(choice)
        try:
            stored = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            stored = dict(DEFAULTS)
        stored["launcher_language"] = choice
        try:
            save_settings(stored)
        except OSError:
            pass
        saved = json.loads(self.saved)
        saved["launcher_language"] = choice
        self.saved = json.dumps(saved, sort_keys=True, default=str)
        if self.on_language:
            self.s["open_page"] = self.open_page
            self.after_idle(self.on_language, self.collect(), self.saved)

    def _open_folder(self, folder):
        try:
            open_path(folder)
        except OSError as e:
            messagebox.showerror(tr("Game folder"), tr("Couldn't open the folder: {error}", error=e))

    # actions --------------------------------------------------------------
    def collect(self):
        for k, v in self.vars.items():
            self.s[k] = v.get()
        return self.s

    def reset(self):
        for k, v in self.vars.items():
            if k != "launcher_language":
                v.set(DEFAULTS[k])

    def check_achievements(self):
        """No achievement list yet: read it from default.xex (xex_achievements.py) in the background, so the
        Achievements tab doesn't wait for the game's first start."""
        folder = user_data_dir(self.info) / "achievements"
        try:
            lists = sorted(folder.glob("*-list.json")) if folder.is_dir() else []
            current = bool(lists) and all("names" in a for a in
                                          json.loads(lists[0].read_text(encoding="utf-8")).get("achievements", []))
        except (OSError, ValueError, AttributeError):
            current = False
        xex = Path(self.info["game"]) / "default.xex"
        if current or not xex.is_file():
            return
        result = {}

        def work():
            try:
                result["path"] = xex_achievements.export(xex, user_data_dir(self.info))
            except Exception as e:
                result["error"] = e
            result["done"] = True

        threading.Thread(target=work, daemon=True).start()
        self.after(300, self._poll_achievements, result, 100)

    def _poll_achievements(self, result, tries):
        try:
            if not self.winfo_exists():
                return
            if not result.get("done"):
                if tries > 0:
                    self.after(300, self._poll_achievements, result, tries - 1)
                return
            if result.get("path"):
                self.refresh_achievements()
        except tk.TclError:
            pass

    def check_updates(self, manual):
        result = {}
        threading.Thread(target=lambda: result.update(found=latest_release(), done=True), daemon=True).start()
        if manual:
            self.status.set(tr("Checking for updates..."))
        self.after(300, self._poll_update, result, manual, 40)

    def _poll_update(self, result, manual, tries):
        try:
            if not self.winfo_exists():
                return
            if not result.get("done"):
                if tries > 0:
                    self.after(300, self._poll_update, result, manual, tries - 1)
                elif manual:
                    self.status.set(tr("Couldn't reach GitHub to check for updates."))
                return
            found = result.get("found")
            if found and version_key(found[0]) > version_key(VERSION):
                self._show_update(*found)
                if manual:
                    self.status.set(tr("Version {version} is out: \"Download and update\" on the Game setup tab.",
                                       version=found[0].lstrip('vV')))
            elif manual:
                self.status.set(tr("You have the latest version ({version}).", version=VERSION) if found
                                else tr("Couldn't reach GitHub to check for updates."))
        except tk.TclError:
            pass

    def _show_update(self, tag, url, exe_url=None):
        """An update (007's, 13 Dec): the sidebar's version box says so (it opens Game setup), and Game setup's
        Updates row and the Play page show the new version, Download and update and What's new."""
        if self._update_shown:
            return
        self._update_shown = True
        version = tag.lstrip("vV")
        if self.idle_status == tr("Ready to play"):
            self.idle_status = tr("{version} available (you have {current})", version=version, current=VERSION)
            if self.status.get() == tr("Ready to play"):
                self.status.set(self.idle_status)
        self.update_link.configure(text=tr("Update available") + f": {version}", font=("Segoe UI", 9, "bold"))
        self.update_link.bind("<Button-1>", lambda _e: self.show_tab("Game setup"))
        for row in (self.update_row, self.play_update):
            for child in row.winfo_children():
                child.destroy()
            card = tk.Frame(row, bg=BG, padx=16, pady=12)
            card.pack(fill="x")
            tk.Label(card, text=tr("{version} available (you have {current})", version=version, current=VERSION),
                     font=("Segoe UI Semibold", 10), fg=ACCENT_HOVER, bg=BG).pack(side="left")
            text_link(card, tr("What's new"), lambda: webbrowser.open(url), bg=BG).pack(side="right")
            if exe_url:
                PillButton(card, tr("Download and update"), lambda: self.download_update(version, exe_url), BG,
                           style="accent", font=("Segoe UI Semibold", 9), padx=12, pady=5).pack(side="right",
                                                                                               padx=(0, 14))

    def download_update(self, version, exe_url):
        dest = LAUNCHER_HOME / "updates" / (f"WantedWeaponsOfFate-{version}.exe" if IS_WINDOWS else
                                            f"WantedWeaponsOfFate-{version}")
        state = {"frac": None, "done": False, "error": None}

        def work():
            try:
                download_file(exe_url, dest, lambda f: state.update(frac=f))
            except Exception as e:
                state["error"] = e
            state["done"] = True

        def poll():
            try:
                if not self.winfo_exists():
                    return
            except tk.TclError:
                return
            if not state["done"]:
                f = state["frac"]
                self.status.set(tr("Downloading {version}...", version=version) +
                                (f" {int(f * 100)}%" if f is not None else ""))
                self.after(250, poll)
                return
            if state["error"]:
                self.status.set(tr("Download failed ({error}). Use \"What's new\" to download it yourself.",
                                   error=state['error']))
                return
            self.status.set(tr("Downloaded {version} to {folder}.", version=version, folder=dest.parent))
            if messagebox.askyesno(tr("Update"), tr("{version} is downloaded.\n\nStart it now? This launcher closes, "
                                                    "and the new one asks you to reinstall the game (pick your disc "
                                                    "image) so the game is rebuilt with the update.",
                                                    version=version)):
                try:
                    if not IS_WINDOWS:
                        dest.chmod(0o755)
                    subprocess.Popen([str(dest)], cwd=str(dest.parent), env=clean_env(),
                                     start_new_session=not IS_WINDOWS)
                except OSError as e:
                    messagebox.showerror(tr("Update"), tr("Couldn't start {file}: {error}", file=dest, error=e))
                    return
                self.winfo_toplevel().destroy()

        threading.Thread(target=work, daemon=True).start()
        self.status.set(tr("Downloading {version}...", version=version))
        self.after(250, poll)

    def open_logs(self):
        folder = logs_dir(self.info)
        try:
            open_path(folder)
        except OSError as e:
            messagebox.showerror(tr("Open logs"), tr("Couldn't open {folder}: {error}", folder=folder, error=e))

    def clear_shader_cache(self):
        """Deletes the native renderer's pipeline cache: the next start builds it again."""
        import shutil
        folder = shader_cache_dir(self.info)
        title = tr("Shader cache")
        if not folder.is_dir():
            self.status.set(tr("The shader cache is already empty: it's built at the next start."))
            return
        if not messagebox.askyesno(title, tr("Delete the shader cache? The next start builds it again "
                                             "(a few seconds longer).")):
            return
        try:
            shutil.rmtree(folder)
        except OSError as e:
            messagebox.showerror(title, tr("Couldn't delete {folder}: {error}\nIs the game still "
                                           "running?", folder=folder, error=e))
            return
        self.status.set(tr("Shader cache cleared: it's built again at the next start."))

    def open_saves(self):
        folder = user_data_dir(self.info)
        try:
            folder.mkdir(parents=True, exist_ok=True)
            open_path(folder)
        except OSError as e:
            messagebox.showerror(tr("Saves"), tr("Couldn't open {folder}: {error}", folder=folder, error=e))

    def backup_saves(self):
        try:
            out = backup_saves(self.info)
        except (OSError, zipfile.BadZipFile) as e:
            messagebox.showerror(tr("Back up saves"), tr("Couldn't back up the saves: {error}", error=e))
            return
        messagebox.showinfo(tr("Back up saves"), tr("Saved {file} to {folder}.\n\nTo put it back, use Restore saves... "
                                                    "on this tab.", file=out.name, folder=out.parent))
        try:
            open_path(out.parent)
        except OSError:
            pass

    def restore_saves(self):
        """Restore saves... (user, 4 Dec): pick a backup, confirm, and it replaces the saves; the current ones are
        backed up first, so a restore can itself be undone."""
        title = tr("Restore saves")
        if game_running(self.info):
            messagebox.showerror(title, tr("Close the game first: it's still running."))
            return
        folder = user_data_dir(self.info) / "backups"
        path = filedialog.askopenfilename(title=tr("Choose a saves backup"),
                                          initialdir=str(folder) if folder.is_dir() else None,
                                          filetypes=[(tr("Saves backups"), "*.zip"), (tr("All files"), "*.*")])
        if not path:
            return
        backup = Path(path)
        try:
            saves_backup_entries(backup)
        except (OSError, ValueError, zipfile.BadZipFile):
            messagebox.showerror(title, tr("{file} isn't a saves backup made by the launcher.", file=backup.name))
            return
        if not messagebox.askyesno(title, tr("Replace your saves with the backup {file}?\n\nYour current saves are "
                                             "backed up first, so you can go back to them.", file=backup.name)):
            return
        try:
            before = restore_saves(self.info, backup)
        except (OSError, ValueError, zipfile.BadZipFile) as e:
            messagebox.showerror(title, tr("Couldn't restore the saves: {error}", error=e))
            self.refresh_saves()
            return
        self.refresh_saves()
        messagebox.showinfo(title, tr("Restored {file}.", file=backup.name) + (
            "\n\n" + tr("Your saves from before are in {backup}.", backup=before) if before else ""))

    def refresh_saves(self):
        root = user_data_dir(self.info)
        self.saves_tree.delete(*self.saves_tree.get_children())
        self.save_paths = {}
        saves = list_saves(root)
        for i, save in enumerate(saves):
            iid = str(i)
            self.save_paths[iid] = save["path"]
            self.saves_tree.insert("", "end", iid=iid, tags=("odd",) if i % 2 else (), values=(
                save["name"], self._saved_at(save), tr("{n} KB", n=f"{save['size'] / 1024:.0f}")))
        where = tr("Saves folder: {folder}", folder=root)
        count = (tr("{n} saved game. ", n=1) if len(saves) == 1 else tr("{n} saved games. ", n=len(saves))) if saves \
            else tr("No saved games yet. ")
        self.saves_label.configure(text=count + where + "\n" + tr("Double-click a save to open its folder."))
        self.refresh_last_save(saves)

    def _saved_at(self, save):
        t = time.localtime(save["modified"])
        return self._date(t) + time.strftime("  %H:%M", t)

    def refresh_last_save(self, saves=None):
        """The newest save: in the footer, and on the Play page with when it was made."""
        if saves is None:
            saves = list_saves(user_data_dir(self.info))
        if not saves:
            self.last_save_label.configure(text="")
            self.play_save.configure(text=tr("No saved games yet. ").strip())
            self.play_save_date.configure(text="")
            return
        t = time.localtime(saves[0]["modified"])
        self.last_save_label.configure(text=tr("Last save: {mission}", mission=f"{saves[0]['name']} \u00b7 "
                                                                                f"{self._date(t)}"))
        self.play_save.configure(text=saves[0]["name"])
        self.play_save_date.configure(text=self._saved_at(saves[0]))

    @staticmethod
    def _date(t):
        months = tr("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split()
        return f"{t.tm_mday} {months[t.tm_mon - 1]} {t.tm_year}"

    def open_save_folder(self):
        sel = self.saves_tree.selection()
        if sel and sel[0] in self.save_paths:
            try:
                open_path(self.save_paths[sel[0]])
            except OSError as e:
                messagebox.showerror(tr("Saves"), tr("Couldn't open the folder: {error}", error=e))

    def refresh_achievements(self):
        box = self.achievements_box
        for child in box.winfo_children():
            child.destroy()
        try:
            items = load_achievements(self.info, LANGUAGES.get(game_language(self.s, self.info), 1))
        except (OSError, ValueError, KeyError) as e:
            tk.Label(box, text=tr("Couldn't read the achievements: {error}", error=e), font=("Segoe UI", 10), fg=FG,
                     bg=PANEL).pack(anchor="w")
            return
        if not items:
            tk.Label(box, text=tr("Start the game once (to the title screen) and its achievements appear here."),
                     font=("Segoe UI", 10), fg=FG, bg=PANEL).pack(anchor="w")
            return
        got = [a for a in items if a["unlocked"]]
        score = sum(int(a["gamerscore"]) for a in got)
        total = sum(int(a["gamerscore"]) for a in items)
        tk.Label(box, text=tr("{got} of {total} unlocked    {score} of {max} G", got=len(got), total=len(items),
                              score=score, max=total), font=("Segoe UI", 11, "bold"),
                 fg=FG, bg=PANEL, anchor="w").pack(fill="x", pady=(0, 8))
        outer = tk.Frame(box, bg=PANEL)
        outer.pack(fill="both", expand=True)
        canvas = tk.Canvas(outer, bg=PANEL, highlightthickness=0)
        bar = SlimScrollbar(outer, canvas.yview, PANEL)
        rows = tk.Frame(canvas, bg=PANEL)
        rows.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        window = canvas.create_window((0, 0), window=rows, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(window, width=e.width))
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        self.scrollers["Achievements"] = canvas
        self.achievement_images = []
        items = sorted(got, key=lambda a: time.mktime(a["unlocked"]), reverse=True) + \
            [a for a in items if not a["unlocked"]]
        for a in items:
            bg = BG if a["unlocked"] else PANEL
            row = tk.Frame(rows, bg=bg, padx=8, pady=6)
            row.pack(fill="x", pady=2)
            icon = None
            if a.get("icon_path") and a["icon_path"].is_file():
                try:
                    icon = tk.PhotoImage(file=str(a["icon_path"]))
                    if icon.width() >= 64:
                        icon = icon.subsample(max(1, icon.width() // 48))
                    self.achievement_images.append(icon)
                except tk.TclError:
                    icon = None
            holder = tk.Frame(row, bg=bg, width=48, height=48)
            holder.grid(row=0, column=0, rowspan=2, padx=(0, 10))
            holder.grid_propagate(False)
            if icon:
                tk.Label(holder, image=icon, bg=bg).place(relx=0.5, rely=0.5, anchor="center")
            dim = not a["unlocked"]
            tk.Label(row, text=a["name"], font=("Segoe UI", 10, "bold"), fg=DIM if dim else FG, bg=bg,
                     anchor="w").grid(row=0, column=1, sticky="w")
            desc = a["description"] if a["unlocked"] or not a.get("locked_description") else a["locked_description"]
            tk.Label(row, text=desc, font=("Segoe UI", 9), fg=DIM, bg=bg, anchor="w", justify="left",
                     wraplength=420).grid(row=1, column=1, sticky="w")
            when = tr("Unlocked {date}", date=self._date(a["unlocked"])) if a["unlocked"] else tr("Locked")
            tk.Label(row, text=f"{a['gamerscore']} G", font=("Segoe UI", 10, "bold"),
                     fg=ACCENT_HOVER if a["unlocked"] else DIM, bg=bg).grid(row=0, column=2, sticky="e", padx=(10, 0))
            tk.Label(row, text=when, font=("Segoe UI", 8), fg=DIM, bg=bg).grid(row=1, column=2, sticky="e", padx=(10, 0))
            row.columnconfigure(1, weight=1)

    def crash_report(self):
        try:
            out = save_crash_report(self.info)
        except OSError as e:
            messagebox.showerror(tr("Crash report"), tr("Couldn't save the report: {error}", error=e))
            return
        messagebox.showinfo(tr("Crash report"), tr("Saved {file} to {folder}.\n\nAttach it when you report a problem. "
                                                   "It contains the game log, your launcher settings and any crash "
                                                   "dump (no game files).", file=out.name, folder=out.parent))

    def save(self):
        """Saves the settings now (they're saved half a second after each change anyway)."""
        if self._save_pending:
            self.after_cancel(self._save_pending)
        self._save_now()

    def _snapshot(self) -> str:
        return json.dumps({k: v for k, v in self.collect().items() if k not in ("tab", "open_page")}, sort_keys=True,
                          default=str)

    def unsaved(self) -> bool:
        return self._snapshot() != getattr(self, "saved", None)

    def confirm_close(self) -> bool:
        """Closing: a change still waiting for its save is saved first (nothing to ask since 14 Dec, 007's)."""
        if self.unsaved():
            try:
                self.save()
            except tk.TclError:
                pass
        return True

    def quit_launcher(self):
        if self.confirm_close():
            self.winfo_toplevel().destroy()

    def play(self):
        if self.needs_rebuild and not messagebox.askyesno(
                tr("Play"), tr("The game hasn't been rebuilt for {version} yet, so this version's changes aren't "
                               "in it, and its new settings may not work.\n\nPlay anyway? (Reinstall now to rebuild "
                               "it.)", version=VERSION)):
            return
        if self.exe_mismatch and not messagebox.askyesno(
                tr("Play"), tr("wwof.exe isn't the game this install built, so settings and fixes may not match.\n\n"
                               "Play anyway? (Reinstall now to rebuild it.)")):
            return
        s = self.collect()
        save_settings(s)
        self.saved = self._snapshot()
        exe, game = Path(self.info["exe"]), Path(self.info["game"])
        if not any(exe.parent.glob(plugin_glob("native"))):
            messagebox.showerror(tr("Play"), tr("The native renderer (rexgpu-native) isn't next to wwof.exe. "
                                                "Reinstall to rebuild the game."))
            return
        log = logs_dir(self.info) / "game.log"
        screen = (self.winfo_screenwidth(), self.winfo_screenheight())
        rotate_game_log(log)
        summary = tr("Game started.")
        written = s.get("toml_written") or {}
        cvars = game_cvars(s, screen)
        force = set(cvars) if FORCE_ALL["on"] else touched_cvars(TOUCHED)
        kept_all, defaulted_all = [], []
        for toml in game_tomls(self.info):
            try:
                written[toml.name], kept, defaulted = sync_game_toml(toml, cvars, written.get(toml.name) or {}, force)
            except OSError as e:
                messagebox.showerror(tr("Play"), tr("Couldn't write the game's settings file, {name} ({error}). Is "
                                                    "the game already running?", name=toml.name, error=e))
                return
            kept_all += [k for k in kept if k not in kept_all]
            defaulted_all += [k for k in defaulted if k not in defaulted_all]
        TOUCHED.clear()
        FORCE_ALL["on"] = False
        s["toml_written"] = written
        save_settings(s)
        self.saved = self._snapshot()
        self.refresh_overrides()
        if kept_all:
            summary += " " + tr("Kept from the game's settings file: {names}", names=", ".join(kept_all))
        if defaulted_all:
            summary += " " + tr("{count} at the game's defaults (left out of the game's settings file).",
                                count=len(defaulted_all))
        args = [str(exe), "--game_data_root", str(game)] + game_args(s, screen) + ["--log_file", str(log)]
        try:
            # The working folder is the exe's: the renderer finds its files there.
            start_game(args, exe.parent, game_env(s))
        except OSError as e:
            messagebox.showerror(tr("Play"), tr("Couldn't start the game: {error}", error=e))
            return
        self.status.set(summary)
        if s["close_on_play"]:
            self.after(800, self.winfo_toplevel().destroy)


class Launcher:
    def __init__(self):
        self.root = make_root(APP_NAME)
        # A fixed size: the pages scroll instead (user, 25 Nov). Set per view (_size).
        self.root.resizable(False, False)
        self.view = None
        s = load_settings()
        info = load_install()
        launcher_text.set_language(launcher_language(s, info) if info else installer_start_language(s, None))
        if info:
            self.show_settings(info)
        else:
            self.show_install(first_time=True)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _size(self, settings):
        """The settings' sidebar layout (007's, 14 Dec) is 1000x780; the installer keeps 980x730, its artwork's width
        (art/header_S.png, ground.png)."""
        width, height = (1000, 780) if settings else (980, 730)
        self.root.geometry(f"{width}x{min(height, self.root.winfo_screenheight() - 80)}")

    def _swap(self, view):
        self._size(isinstance(view, SettingsView))
        if self.view:
            self.view.destroy()
        self.view = view
        view.pack(fill="both", expand=True)

    def show_settings(self, info, settings=None, saved=None):
        self._swap(SettingsView(self.root, info, on_reinstall=lambda: self.show_install(), on_locate=self.locate,
                                on_language=lambda s, done: self._relabel(info, s, done), settings=settings,
                                saved=saved))

    def _relabel(self, info, s, saved):
        launcher_text.set_language(launcher_language(s, info))
        self.show_settings(info, settings=s, saved=saved)

    def show_install(self, first_time=False, iso="", folder=None, language=None, game_language=None):
        info = load_install()
        default = Path(info["root"]) if info and info.get("root") else None
        back = None if first_time else (lambda: self.show_settings(load_install()))
        language = language or installer_start_language(load_settings(), info)
        iso = iso or (load_settings().get("last_source", "") if info else "")  # a reinstall: the disc used last
        launcher_text.set_language(language)
        view = InstallView(self.root, on_installed=self.installed, on_back=back, default_dir=default,
                           on_language=lambda code, iso, folder, game: self.show_install(
                               first_time, iso=iso, folder=folder, language=code, game_language=game),
                           language_choice=language, iso=iso, game_language=game_language)
        if folder:
            view.dir_var.set(folder)
        if first_time:
            link_button(view, tr("Already installed? Locate wwof.exe..."), self.locate
                        ).pack(anchor="w", padx=28, pady=(8, 0))
        self._swap(view)

    def installed(self, exe, game, root, edition_id=None, game_language_=None):
        """After an install: the game's language is the one chosen (or the disc's), and the launcher starts in it,
        unless the same disc and language were installed before (a reinstall keeps the launcher's language)."""
        before = load_install()
        same = before and before.get("edition") == edition_id
        source = self.view.iso_var.get() if isinstance(self.view, InstallView) else ""
        info = save_install(exe, game, root, edition_id)
        s = load_settings()
        if game_language_:
            same = same and s.get("language") == game_language_
            s["language"] = game_language_
        if not same:
            s["launcher_language"] = editions.language_code(game_language(s, info))
        if source:
            s["last_source"] = source
        try:
            save_settings(s)
        except OSError:
            pass
        launcher_text.set_language(launcher_language(s, info))
        self.show_settings(info)

    def locate(self):
        exe = filedialog.askopenfilename(title=tr("Locate wwof.exe"),
                                         filetypes=[("wwof.exe", "wwof.exe"), (tr("Programs"), "*.exe")] if IS_WINDOWS
                                         else [("wwof", "wwof"), (tr("All files"), "*")])
        if not exe:
            return
        game = filedialog.askdirectory(title=tr("Choose the extracted game folder (the one with default.xex)"))
        if not game:
            return
        if not (Path(game) / "default.xex").is_file():
            messagebox.showerror(tr("Locate"), tr("That folder doesn't contain default.xex."))
            return
        self.show_settings(save_install(exe, game))

    def on_close(self):
        if isinstance(self.view, SettingsView) and not self.view.confirm_close():
            return
        if isinstance(self.view, InstallView) and self.view.busy():
            if not messagebox.askyesno(tr("Install running"), tr("An install is still running. Quit anyway?\nRunning "
                                                                 "the launcher again will pick up where it left off.")):
                return
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    Launcher().run()
