# wwof - ReXGlue Recompiled Project (Wanted: Weapons of Fate)
#
# SDK boilerplate lives in generated/rexglue.cmake. Based on the Blood Stone port's CMakeLists.txt (3 Dec 2026).

cmake_minimum_required(VERSION 3.25)
project(wwof LANGUAGES CXX)

# The release number, shown in the log's first line (version_log.cpp).
set(WWOF_RELEASE "0.1.4")

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(generated/rexglue.cmake)

# Sources
set(WWOF_SOURCES
    src/main.cpp
    src/crash_win.cpp
    src/version_log.cpp
    src/achievement_list.cpp
    src/bink_trace.cpp
    src/frame_rate.cpp
    src/frame_pacing.cpp
    src/pad_prompts.cpp
    src/keyboard_prompts.cpp
    src/renderer_defaults.cpp
    src/kbm_binds.cpp
    src/mouse_look.cpp
    src/menu_quit.cpp
    src/skip_intro.cpp
    src/fov.cpp
    src/ultrawide.cpp
    src/audio_options.cpp
    src/discord_presence.cpp
    src/script_dump.cpp
    src/cheats.cpp
    src/combat_music.cpp
    src/player_character.cpp
    src/unit_lookup_guard.cpp
)

if(WIN32)
    add_executable(wwof WIN32 ${WWOF_SOURCES})
else()
    add_executable(wwof ${WWOF_SOURCES})
endif()

# The FidelityFX DLL is optional with SDK patch 0037 (see below): then the SDK doesn't copy it beside wwof.exe.
file(STRINGS "${rexglue_DIR}/rexglue_helpers.cmake" WWOF_FFX_OPTIONAL REGEX "REXGLUE_COPY_FIDELITYFX")
if(WWOF_FFX_OPTIONAL)
    set(REXGLUE_COPY_FIDELITYFX OFF)
endif()

# No GPU plugin staged by the SDK: the game uses only the native renderer, copied beside wwof.exe below (the SDK is
# built without its Xenos plugin, tools\sdk-patches\0035).
rexglue_setup_target(wwof)

target_compile_definitions(wwof PRIVATE WWOF_VERSION="${WWOF_RELEASE}")

# AMD FidelityFX runtime DLL (amd_fidelityfx_dx12*.dll, 5 MB). With SDK patch 0037 the runtime delay-loads it and
# only present_effect=fsr2/fsr3 (not offered by the launcher) would use it, falling back to fsr without it; fsr and
# cas are the SDK's own shaders. So it's left out of the game folder (WWOF_FFX_OPTIONAL, set before
# rexglue_setup_target), and copies left there by earlier builds are removed, with the old Xenos plugin. An older
# SDK imports it at start-up: then it's still copied. The stock SDK doesn't have it at all.
get_filename_component(WWOF_SDK_BIN "${rexglue_DIR}/../../../bin" ABSOLUTE)
if(WIN32 AND WWOF_FFX_OPTIONAL)
    add_custom_command(TARGET wwof POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E rm -f
            $<TARGET_FILE_DIR:wwof>/amd_fidelityfx_dx12.dll
            $<TARGET_FILE_DIR:wwof>/amd_fidelityfx_dx12drel.dll
            $<TARGET_FILE_DIR:wwof>/rexgpu-xenos.dll
            $<TARGET_FILE_DIR:wwof>/rexgpu-xenosrd.dll
        COMMENT "Removing unused DLLs from earlier builds")
elseif(WIN32)
    file(GLOB WWOF_FFX_DLLS "${WWOF_SDK_BIN}/amd_fidelityfx_dx12*.dll")
    if(WWOF_FFX_DLLS)
        add_custom_command(TARGET wwof POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different ${WWOF_FFX_DLLS} $<TARGET_FILE_DIR:wwof>
            COMMENT "Copying FidelityFX runtime")
    endif()
endif()

# Skullburglar's native Vulkan renderer (--gpu_plugin=native), when the SDK was built with it
# (tools\build_native.bat). Copied when the build runs; the copy script is
# written into the build folder.
# The plugin's file: rexgpu-native[rd].dll in the SDK's bin\ on Windows, librexgpu-native[rd].so in its lib/ on Linux.
set(WWOF_NATIVE_POSTFIX "$<$<CONFIG:RelWithDebInfo>:rd>$<$<CONFIG:Debug>:d>")
if(WIN32)
    set(WWOF_NATIVE_PLUGIN "${WWOF_SDK_BIN}/rexgpu-native${WWOF_NATIVE_POSTFIX}.dll")
elseif(APPLE)
    set(WWOF_NATIVE_PLUGIN "${WWOF_SDK_BIN}/../lib/librexgpu-native${WWOF_NATIVE_POSTFIX}.dylib")
else()
    set(WWOF_NATIVE_PLUGIN "${WWOF_SDK_BIN}/../lib/librexgpu-native${WWOF_NATIVE_POSTFIX}.so")
    # FidelityFX's Vulkan library (FSR / CAS output filters), when the SDK was built with it.
    file(GLOB WWOF_FFX_VK "${WWOF_SDK_BIN}/../lib/libamd_fidelityfx_vk*.so")
    if(WWOF_FFX_VK)
        add_custom_command(TARGET wwof POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different ${WWOF_FFX_VK} $<TARGET_FILE_DIR:wwof>
            COMMENT "Copying FidelityFX runtime")
    endif()
    # The SDK stages its shared runtime (librexruntime, libTracyClient) beside the program on Windows and macOS only;
    # on Linux the program's rpath is $ORIGIN, so it needs them beside it too.
    foreach(_lib rex::runtime rexruntime rex::TracyClient TracyClient)
        if(TARGET ${_lib})
            add_custom_command(TARGET wwof POST_BUILD
                COMMAND ${CMAKE_COMMAND} -E copy_if_different $<TARGET_FILE:${_lib}> $<TARGET_FILE_DIR:wwof>
                VERBATIM)
        endif()
    endforeach()
endif()
file(WRITE ${CMAKE_BINARY_DIR}/copy_if_exists.cmake
    "if(EXISTS \"\${SRC}\")\n  file(COPY \"\${SRC}\" DESTINATION \"\${DST}\")\nendif()\n")
# A target of its own that runs on every build: a POST_BUILD step only runs when wwof.exe is relinked, so a rebuilt
# plugin alone (tools\build_native.bat) would otherwise never reach the build folder.
add_custom_target(wwof_native_plugin ALL
    COMMAND ${CMAKE_COMMAND}
        "-DSRC=${WWOF_NATIVE_PLUGIN}"
        "-DDST=$<TARGET_FILE_DIR:wwof>"
        -P ${CMAKE_BINARY_DIR}/copy_if_exists.cmake
    VERBATIM)
add_dependencies(wwof_native_plugin wwof)

# PlayStation button pictures (prompts/playstation.txt and its PNGs, read by the native renderer from prompts\ beside
# the working folder; src/pad_prompts.cpp), and the keyboard keys (keyboard_layout.txt and kb/, which
# src/keyboard_prompts.cpp turns into keyboard.txt at startup). Copied on every build, like the plugin.
add_custom_target(wwof_prompts ALL
    COMMAND ${CMAKE_COMMAND} -E copy_directory ${CMAKE_SOURCE_DIR}/prompts $<TARGET_FILE_DIR:wwof>/prompts
    VERBATIM)
add_dependencies(wwof_prompts wwof)
