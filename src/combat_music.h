// wwof - combat music off (src/combat_music.cpp).
#pragma once

#include <cstdint>

#include <rex/ppc/context.h>

namespace wwof::combat_music {

// From the luaU_undump hook (skip_intro.cpp), after it returns: main_proto = the loaded script's main function, L the
// lua_State it was loaded into; ctx / base to call the game's luaS_newlstr.
void PatchLoaded(uint32_t main_proto, uint32_t L, PPCContext& ctx, uint8_t* base);

}  // namespace wwof::combat_music
