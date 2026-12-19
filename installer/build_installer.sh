#!/usr/bin/env bash
# Builds the Linux launcher + installer (one program, dist/WantedWeaponsOfFate) from wwof_launcher.py and the project
# files: the Linux counterpart of build_installer.bat (from the 007: Quantum of Solace port's, 5 Dec 2026). The GitHub workflow (.github/workflows/linux.yml) runs it.
#
#   installer/build_installer.sh [SDK folder]
#
# The SDK folder is a ReXGlue SDK install made by ../tools/build_sdk.sh (our SDK patches and Skullburglar's native
# Vulkan renderer with this project's patches). It's packed into the program as a .tar.gz (a zip would lose the
# programs' execute bits), so the installer needs no SDK download. Default: ~/rexglue-src-wwof/rexglue-sdk/out/install/
# linux-amd64. Needs Python 3 with tkinter (python3-tk) and pip.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"

SDK_FOLDER="${1:-$HOME/rexglue-src-wwof/rexglue-sdk/out/install/linux-amd64}"
# Name of the bundled SDK: as SDK_BUNDLE in build_installer.bat (bump both when the SDK or the native renderer's
# patches change), so existing installs replace their SDK on the next install.
SDK_BUNDLE="rexglue-sdk-0.10.1-wwof12-linux-amd64.tar.gz"
PYTHON="${PYTHON:-python3}"

if ! ls "$SDK_FOLDER"/lib/librexgpu-native*.so >/dev/null 2>&1; then
  echo "Note: no librexgpu-native .so in $SDK_FOLDER/lib. Wanted: Weapons of Fate needs the native renderer:"
  echo "build the SDK with ../tools/build_sdk.sh first."
fi
[ -d "$SDK_FOLDER/lib/cmake/rexglue" ] || { echo "$SDK_FOLDER doesn't look like a ReXGlue SDK install." >&2; exit 1; }

echo "Collecting project files into payload/project ..."
rm -rf payload
mkdir -p payload/project/src payload/project/generated
for f in wwof_manifest.toml default_functions.toml default_functions_scan.toml CMakeLists.txt CMakePresets.json; do
  cp "../$f" payload/project/
done
cp ../src/* payload/project/src/
cp ../generated/rexglue.cmake payload/project/generated/
# The supported discs and their languages (installer/editions.py), and the PlayStation button pictures
# (prompts/playstation.txt; CMake copies them beside the game).
for d in editions prompts; do
  cp -r "../$d" "payload/project/$d"
done
mkdir -p payload/licenses
cp ../licenses/*.txt payload/licenses/

echo "Packing the SDK from $SDK_FOLDER ..."
mkdir -p payload/sdk
# Without share/vulkan (the Vulkan registry: reference data nothing reads at build or run time).
tar -czf "payload/sdk/$SDK_BUNDLE" --exclude=./share/vulkan -C "$SDK_FOLDER" .

echo "Installing PyInstaller (first time only) ..."
"$PYTHON" -m pip install --upgrade pyinstaller

echo "Building the installer ..."
"$PYTHON" -m PyInstaller --noconfirm --onefile --windowed --name WantedWeaponsOfFate \
  --add-data "payload:payload" --add-data "icon.png:." --add-data "icon.ico:." --add-data "art:art" wwof_launcher.py

echo
echo "Done: $(pwd)/dist/WantedWeaponsOfFate"
