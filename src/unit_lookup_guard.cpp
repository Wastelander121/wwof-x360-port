// wwof - a unit method called with a name the unit doesn't have no longer crashes (18 Dec, Play as Spider (boss
// model): player_arana crashed loading a level).
//
// Crash: read of guest 0x128 in sub_824B8200 (lbz 296(r3) after the lookup sub_824B7BB8 returned null), called by
// sub_824B9730 (self r3, &name id r4: looks the name up in the table at [self+1300]+44), called by the Lua binding
// sub_824C9D90 (arg 1 the unit-side object, arg 2 a name string turned into an id, then a member call). The game's
// own units always have the names their scripts ask for; an unused player unit (beings_player_arana, the boss model)
// lacks one. Now: the binding remembers its name argument, and sub_824B9730 runs the lookup first; when it finds
// nothing, the call is skipped (logged once per name) instead of crashing.

#include "generated/default/wwof_pch.h"

#include <cstdint>
#include <set>
#include <string>

#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc/context.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

REX_EXTERN(__imp__sub_824B7BB8);
REX_EXTERN(__imp__sub_824C9D90);
REX_EXTERN(__imp__sub_824B9730);

namespace {

rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }
// Any mapped guest address: the unit tables live in the physical heaps too (0xA0000000 and up; 18 Dec 18:00, the
// first version only took 0x40000000-0xBFFFFFFF and skipped every lookup, so levels lost their props and crashed).
bool Plausible(uint32_t a) { return a >= 0x00010000u && a < 0xFFFF0000u && (a & 3) == 0; }
uint32_t Load32(uint32_t a) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(a)); }

thread_local std::string g_last_name;

// Lua 5.1 argument n of a C function: lua_State base @12, TValue 8 bytes (value, tt 4 = string), TString characters
// @16, length @12.
std::string LuaStringArg(uint32_t L, int n) {
  if (!Plausible(L)) return {};
  const uint32_t base = Load32(L + 12), top = Load32(L + 8);
  const uint32_t tv = base + 8 * uint32_t(n - 1);
  if (!Plausible(base) || tv + 8 > top || Load32(tv + 4) != 4) return {};
  const uint32_t ts = Load32(tv);
  if (!Plausible(ts)) return {};
  const uint32_t len = Load32(ts + 12);
  if (len > 128) return {};
  return std::string(Mem()->TranslateVirtual<const char*>(ts + 16), len);
}

}  // namespace

REX_HOOK_RAW(sub_824C9D90) {
  g_last_name = LuaStringArg(ctx.r3.u32, 2);
  __imp__sub_824C9D90(ctx, base);
}

REX_HOOK_RAW(sub_824B9730) {
  const uint32_t self = ctx.r3.u32, id = ctx.r4.u32;
  const uint32_t holder = Plausible(self) ? Load32(self + 1300) : 0;
  uint32_t found = 0;
  if (Plausible(holder) && Plausible(id)) {
    PPCContext saved = ctx;
    ctx.r3.u64 = Load32(holder + 44);
    ctx.r4.u64 = id;
    __imp__sub_824B7BB8(ctx, base);
    found = ctx.r3.u32;
    ctx = saved;
  }
  if (!found && Plausible(holder) && Plausible(id)) {
    static std::set<std::string> told;
    if (told.insert(g_last_name).second)
      REXLOG_WARN("unit lookup: '{}' isn't on this unit (id {:08X}); call skipped instead of crashing", g_last_name,
                  Plausible(id) ? Load32(id) : 0);
    return;
  }
  __imp__sub_824B9730(ctx, base);
}
