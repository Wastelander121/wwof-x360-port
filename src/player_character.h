// wwof - play as an unused character (src/player_character.cpp).
#pragma once

#include <cstdint>

namespace wwof::player_character {

// From the luaU_undump hook (skip_intro.cpp), after it returns: main_proto = the loaded script's main function.
void PatchLoaded(uint32_t main_proto);

// Sets the SDK read filter when the choice borrows player_spider's unit (Arana, Cathy). From WwofApp::OnPostSetup.
void Install();

}  // namespace wwof::player_character
