// wwof - combat music off (src/combat_music.cpp).
#pragma once

#include <cstdint>

namespace wwof::combat_music {

// From the luaU_undump hook (skip_intro.cpp), after it returns: main_proto = the loaded script's main function.
void PatchLoaded(uint32_t main_proto);

}  // namespace wwof::combat_music
