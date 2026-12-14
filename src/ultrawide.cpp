// wwof - ultrawide (--aspect_ratio, 0 = the original 16:9). Experimental.
//
// The game's picture size is fixed in the code, not taken from the console's video mode (tested 11 Dec: a
// 1680x720 video mode only stretched the 1280x720 picture). Application's start-up (the function around
// 0x822A8E08) makes a 32-byte render settings object (vtable 0x82021D00, kept at Application+724), sets its refresh
// rate (+12 = 60) and its resolution (+24 / +28 = 1280.0f, 720.0f, constants at 0x820294A0 / 0x8202949C, stored at
// 0x822A8E80), then hands it to the device (Diesel's device creation sub_82730BF0 takes the back buffer size from it,
// vtable[0] sub_822AFA50) and copies it to Application+52 / +56 (Application:screen_resolution, which the scripts and
// the render setup, the lighting resolution among them, use).
//
// Between the two the game constructs its viewport object: sub_822A20A0 at 0x822A8EA8 (it starts with the base
// constructor sub_82295AD8) or sub_82295AD8 itself at 0x822A8ECC. Hooked: while Application's start-up runs, r28 is
// Application, so the settings object is at [r28 + 724]; if it is that object with 1280 x 720, its width becomes
// 720 x --aspect_ratio, rounded to 8 pixels (1680 for 21:9, 1720 for 3440x1440, 1728 for 3840x1600), before the
// device is made. Anywhere else the check fails and nothing is changed.
//
// 16:10 (14 Dec, from the Bourne port; experimental): the same switch narrower than 16:9 (1.6: a 1152 x 720 picture);
// fov.cpp narrows the cameras' view by the same rule (their height stays), frame_rate.cpp the lighting width (1040).

#include "generated/default/wwof_pch.h"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

REXCVAR_DEFINE_DOUBLE(aspect_ratio, 0.0, "Video",
                      "Picture aspect ratio: 0 keeps the original 16:9; 2.3333 is 21:9 (experimental)");

REX_EXTERN(__imp__sub_82295AD8);

namespace {

uint32_t g_width = 0;  // the widened picture's width, once set

constexpr uint32_t kSettingsVtable = 0x82021D00;
constexpr uint32_t kSettingsOffset = 724;  // Application+724

rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }

uint32_t Load32(uint32_t guest) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(guest)); }
void Store32(uint32_t guest, uint32_t v) { *Mem()->TranslateVirtual<uint32_t*>(guest) = __builtin_bswap32(v); }

float LoadFloat(uint32_t guest) {
  const uint32_t bits = Load32(guest);
  float f;
  std::memcpy(&f, &bits, 4);
  return f;
}

void StoreFloat(uint32_t guest, float f) {
  uint32_t bits;
  std::memcpy(&bits, &f, 4);
  Store32(guest, bits);
}

// A guest address the game's heaps could hold (not null, not the image, not past the physical views).
bool Plausible(uint32_t a) { return a >= 0x40000000u && a < 0xC0000000u && !(a >= 0x82000000u && a < 0x83000000u); }

void WidenPicture(uint32_t application) {
  const double aspect = REXCVAR_GET(aspect_ratio);
  if (aspect <= 0.0 || !Plausible(application)) return;
  const uint32_t settings = Load32(application + kSettingsOffset);
  if (!Plausible(settings) || Load32(settings) != kSettingsVtable) return;
  if (LoadFloat(settings + 24) != 1280.0f || LoadFloat(settings + 28) != 720.0f) return;
  const double eighths = std::round(720.0 * aspect / 8.0);
  const uint32_t width = uint32_t(std::clamp(eighths, 120.0, 400.0)) * 8;  // 960..3200
  StoreFloat(settings + 24, float(width));
  g_width = width;
  REXLOG_INFO("ultrawide: picture {} x 720 (aspect {:.4f}; the game's 1280 x 720)", width, aspect);
}

}  // namespace

// The picture's width when ultrawide is on (0 otherwise): fov.cpp matches the cameras' shape to it, frame_rate.cpp
// the lighting resolution.
uint32_t WwofPictureWidth() { return g_width; }

// The viewport object's base constructor; r28 is still Application's when the start-up calls it (directly, or
// through sub_822A20A0, which only saves r28-r31 first).
// Only the first few calls are looked at (the start-up's comes first): r28 means nothing in later ones, and
// reading through it could touch unmapped memory.
REX_HOOK_RAW(sub_82295AD8) {
  static int calls = 0;
  if (calls < 2) {
    ++calls;
    WidenPicture(ctx.r28.u32);
  }
  __imp__sub_82295AD8(ctx, base);
}
