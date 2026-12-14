#!/usr/bin/env bash
# Build the ReXGlue SDK v0.10.1 from source on Linux, with Skullburglar's performance patches, our own fixes in
# tools/sdk-patches and (by default) Skullburglar's native Vulkan renderer as a GPU plugin (native-plugin/).
# The Linux counterpart of tools/build_sdk.bat + tools/build_native.bat; the GitHub workflow
# (.github/workflows/linux.yml) runs it, and so can a developer.
#
#   tools/build_sdk.sh [work folder]        (default ~/rexglue-src-wwof)
#
# Environment:
#   TBC_NATIVE=0      build without the native renderer (the default is with it: the port uses it)
#   CC / CXX          compilers (default clang-20 / clang++-20 when present, else clang / clang++)
#   JOBS              parallel build jobs (default: all processors)
#   SDK_CONFIGS       configurations to build and install (default "RelWithDebInfo": the game builds only that)
#   CMAKE_EXTRA       more arguments for the SDK's configure step (the workflow adds its compiler cache here)
#
# Needs git, cmake >= 3.25, ninja, clang >= 18 with libstdc++ >= 13, pkg-config and the SDK's Linux libraries
# (see docs/linux.md or the workflow's apt-get line). From the 007: Quantum of Solace port's (5 Dec 2026). Afterwards, point this project at the new SDK:
#   cmake --preset linux-amd64-relwithdebinfo -DCMAKE_PREFIX_PATH=<work folder>/rexglue-sdk/out/install/linux-amd64
set -euo pipefail

SDK_TAG="v0.10.1"
# Skullburglar commit the patch list below was checked against (as build_sdk.bat).
SKULL_COMMIT="67aacb28670077e839f84931dee9b162526bbdb2"
PATCHES="0002 0003 0004 0006 0008 0009 0024 0026 0027 0029 0030 0031"  # as build_sdk.bat
# Keep in step with build_sdk.bat's OWN_PATCHES: an existing checkout is patched again when it changes.
OWN_PATCHES="wf45"
NATIVE="${TBC_NATIVE:-1}"
PATCH_SET="$PATCHES $OWN_PATCHES native=$NATIVE"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
WORK="${1:-$HOME/rexglue-src-wwof}"
SDK="$WORK/rexglue-sdk"
SKULL="$WORK/skullburglar"
PRESET="linux-amd64"
CONFIGS="${SDK_CONFIGS:-RelWithDebInfo}"
JOBS="${JOBS:-$(nproc)}"

pick() { for c in "$@"; do command -v "$c" >/dev/null 2>&1 && { echo "$c"; return; }; done; }
CC="${CC:-$(pick clang-20 clang)}"
CXX="${CXX:-$(pick clang++-20 clang++)}"
for tool in git cmake ninja pkg-config; do
  command -v "$tool" >/dev/null 2>&1 || { echo "$tool not found." >&2; exit 1; }
done
[ -n "$CC" ] && [ -n "$CXX" ] || { echo "clang not found (set CC and CXX)." >&2; exit 1; }
echo "Using $CC / $CXX, $JOBS jobs, work folder $WORK"
mkdir -p "$WORK"

# Reset a checkout to its commit, dropping an earlier patch set (its changes and the files it added; the build
# output in out/ stays).
clean_checkout() {
  git -C "$1" reset --hard --quiet
  git -C "$1" clean -fdq -- include src cmake
}

echo "=== 1/4 Getting the SDK source ($SDK_TAG)"
if [ ! -d "$SDK/.git" ]; then
  git clone --recursive --branch "$SDK_TAG" https://github.com/rexglue/rexglue-sdk "$SDK"
else
  echo "Already there: $SDK"
fi
MARKER="$SDK/.tbc_patches"
NEED_PATCH=1
if [ -f "$MARKER" ] && [ "$(cat "$MARKER")" = "$PATCH_SET" ]; then NEED_PATCH=0; fi
[ "$NEED_PATCH" = 1 ] && clean_checkout "$SDK"

echo "=== 2/4 Getting Skullburglar's patches"
if [ ! -d "$SKULL/.git" ]; then
  git clone --filter=blob:none https://github.com/nlwstein/skullburglar "$SKULL"
fi
git -C "$SKULL" -c advice.detachedHead=false checkout --quiet "$SKULL_COMMIT"
clean_checkout "$SKULL"
if [ "$NATIVE" = 1 ]; then
  # The native renderer's sources get our changes (native-plugin/patches), in order.
  for f in "$REPO"/native-plugin/patches/*.patch; do
    git -C "$SKULL" apply "$f" || { echo "Patch $(basename "$f") failed to apply" >&2; exit 1; }
    echo "$(basename "$f") applied to the native renderer"
  done
fi

echo "=== 3/4 Applying patches"
if [ "$NEED_PATCH" = 0 ]; then
  echo "Already applied: $PATCH_SET"
else
  for p in $PATCHES; do
    file=$(ls "$SKULL"/patches/rexglue-sdk/"$p"-*.patch 2>/dev/null | head -n1 || true)
    [ -n "$file" ] || { echo "Patch $p not found" >&2; exit 1; }
    git -C "$SDK" apply "$file" || { echo "Patch $p failed to apply" >&2; exit 1; }
    echo "$p applied"
  done
  for f in "$HERE"/sdk-patches/*.patch; do
    git -C "$SDK" apply "$f" || { echo "Patch $(basename "$f") failed to apply" >&2; exit 1; }
    echo "$(basename "$f") applied"
  done
  echo "$PATCH_SET" > "$MARKER"
fi

echo "=== 4/4 Building and installing ($CONFIGS)"
# Both plugin settings are always passed: CMake keeps cached values, so a build without TBC_NATIVE turns the
# native plugin (and Vulkan) off again. FidelityFX (FSR / CAS output filters) is off on Linux: its shaders are built
# with FidelityFX_SC.exe, a Windows-only tool (the first workflow run stopped there, "Permission denied"), as in
# Bourne's Linux build. FIDELITYFX=ON tries it anyway.
if [ "$NATIVE" = 1 ]; then
  # The game only uses the native renderer, so the SDK's Xenos plugin is left out (tools/sdk-patches/0035).
  EXTRA=(-DREXGLUE_USE_VULKAN=ON -DREXGLUE_BUILD_XENOS=OFF "-DREXGLUE_EXTRA_GPU_PLUGINS=$REPO/native-plugin"
         "-DTBC_SKULL_DIR=$SKULL")
else
  EXTRA=(-DREXGLUE_BUILD_XENOS=ON -DREXGLUE_EXTRA_GPU_PLUGINS=)
fi
cd "$SDK"
# shellcheck disable=SC2086
cmake --preset "$PRESET" -DCMAKE_C_COMPILER="$CC" -DCMAKE_CXX_COMPILER="$CXX" "-DREXGLUE_ENABLE_FIDELITYFX=${FIDELITYFX:-OFF}" \
  "${EXTRA[@]}" ${CMAKE_EXTRA:-}
# A fresh install folder: files from earlier builds (Release copies, the Xenos plugin) would otherwise stay in it and
# be packed into the installer's SDK bundle.
rm -rf "out/install/$PRESET"
for config in $CONFIGS; do
  cmake --build "out/build/$PRESET" --config "$config" --target install --parallel "$JOBS"
done

echo
echo "Done. SDK installed to:"
echo "  $SDK/out/install/$PRESET"
echo "Configure this project against it, from the project folder:"
echo "  cmake --preset linux-amd64-relwithdebinfo -DCMAKE_PREFIX_PATH=$SDK/out/install/$PRESET"
echo "  cmake --build out/build/linux-amd64-relwithdebinfo"
