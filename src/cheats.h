// wwof - Gameplay Enhancements as launcher switches (src/cheats.cpp).
#pragma once

#include <cstdint>

namespace wwof::cheats {

// From the luaU_undump hook (skip_intro.cpp), after it returns: main_proto = the loaded script's main function.
void PatchLoaded(uint32_t main_proto);

}  // namespace wwof::cheats
