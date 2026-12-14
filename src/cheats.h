// wwof - Gameplay Enhancements as launcher switches (src/cheats.cpp).
#pragma once

#include <cstdint>

namespace wwof::cheats {

// From the luaU_undump hook (skip_intro.cpp): zio = the ZIO (n @0, p @4) of the chunk being loaded.
void Patch(uint32_t zio);

}  // namespace wwof::cheats
