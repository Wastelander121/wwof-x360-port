#pragma once

#include <cstdint>
#include <string>

namespace wwof::anim_retarget {

// Wesley's animations fitted to the female skeleton for --player_character arana / cathy / caroline (a hook on the
// game's zlib decompress; src/anim_retarget.cpp). Called once at start-up with the chosen character.
void Install(const std::string& choice);

// The in-place rewrite of one decompressed animation, for an off-line test; the number of bones changed.
uint32_t RetargetForTest(uint8_t* data, uint32_t size);

}  // namespace wwof::anim_retarget
