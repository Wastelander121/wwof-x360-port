// wwof - play as an unused character (player request via the user, 18 Dec: the "cancelled DLC" skins Sloan, Cathy and
// Spider, as new entries rather than replacing other skins as a 2013 PC mod did): --player_character.
//
// quick.bundle (tools/bundle_scan.py, 18 Dec) holds complete player units nothing picks: player_sloan (object
// beings_player_sloan) and player_arana (Arana, the Spider boss; beings_player_arana), set up exactly like the shipped
// skins (player_machine, PlayerData / PlayerDamage / PlayerSuit..., Wesley's sounds and weapon bones). player_spider is
// shipped (cheat16, the Select Character menu's 9th entry). There's no player unit for Cathy ("khaty", an NPC in
// 01_APT_C only).
//
// The level's player spawner picks the unit in ScriptElements' get_character_unit_name (main/1): the active character
// cheat's unit (play_with_wesley -> wesleyKillerBody, ... play_with_spider -> player_spider ...), else the level's suit,
// else "player"; its result goes to World:preload_unit and World:spawn_unit. With --player_character set, that
// function's first two instructions become LOADK r2, <unit>; RETURN r2 1, so every level spawns the chosen unit. The
// unit name is a constant of that function: the slot of 'player_swatleaderFEAR' (only read by the code skipped now) is
// pointed at a string made here in guest memory (Lua 5.1 TString: next, tt 4, marked FIXEDBIT, hash, length,
// characters). It isn't in Lua's string table, which only matters to Lua comparing it with another string: the engine
// reads its characters.

#include "generated/default/wwof_pch.h"

#include "player_character.h"
#include "lua_proto.h"

#include <cstdint>
#include <cstring>
#include <map>
#include <string>

#include <rex/cvar.h>
#include <rex/logging.h>

REXCVAR_DEFINE_STRING(player_character, "game", "Gameplay",
                      "Play as: game (the game's choice, its character cheats included), sloan, arana or spider");

namespace wwof::player_character {

namespace {

constexpr uint32_t kLOADK = 1, kRETURN = 30;

const std::map<std::string, std::string> kUnits = {
    {"sloan", "player_sloan"}, {"arana", "player_arana"}, {"spider", "player_spider"}};

int ConstantIndex(const wwof::lua::Proto& p, const char* text) {
  for (uint32_t i = 0; i < p.sizek(); ++i)
    if (p.constant(i) == text) return int(i);
  return -1;
}

// A Lua 5.1 string in guest memory that the collector never frees (FIXEDBIT; and it isn't on any of its lists).
uint32_t MakeString(const std::string& s) {
  static std::map<std::string, uint32_t> made;
  if (auto it = made.find(s); it != made.end()) return it->second;
  const uint32_t len = uint32_t(s.size());
  const uint32_t ts = wwof::lua::Mem()->SystemHeapAlloc(16 + len + 1);
  if (!ts) return 0;
  uint32_t h = len;  // lstring.c luaS_newlstr
  const uint32_t step = (len >> 5) + 1;
  for (uint32_t l1 = len; l1 >= step; l1 -= step) h ^= (h << 5) + (h >> 2) + uint8_t(s[l1 - 1]);
  uint8_t* p = wwof::lua::Mem()->TranslateVirtual<uint8_t*>(ts);
  std::memset(p, 0, 16 + len + 1);
  p[4] = 4;     // tt: string
  p[5] = 0x20;  // marked: FIXEDBIT
  wwof::lua::Store32(ts + 8, h);
  wwof::lua::Store32(ts + 12, len);
  std::memcpy(p + 16, s.data(), len);
  made[s] = ts;
  return ts;
}

}  // namespace

void PatchLoaded(uint32_t main_proto) {
  const std::string choice = REXCVAR_GET(player_character);
  static bool told = false;
  if (!told) {
    told = true;
    REXLOG_INFO("player_character: '{}'", choice);
  }
  const auto unit = kUnits.find(choice);
  if (unit == kUnits.end()) return;
  // Found by its constants in any script (18 Dec: matching managers\ScriptElements.lua by name found nothing in a
  // test, so the name isn't relied on).
  const wwof::lua::Proto main{main_proto};
  if (!main.valid()) return;
  int done = 0;
  wwof::lua::ForEach(main_proto, [&](const wwof::lua::Proto& p) {
    if (ConstantIndex(p, "wesleyKillerBody") < 0 || ConstantIndex(p, "play_with_wesley") < 0) return;
    const int slot = ConstantIndex(p, "player_swatleaderFEAR");
    if (slot < 0 || p.sizecode() < 2) {
      REXLOG_WARN("player_character: a character chooser in {} without its usual constants; left as it is",
                  main.source());
      return;
    }
    const uint32_t ts = MakeString(unit->second);
    if (!ts) return;
    wwof::lua::Store32(p.k() + 8 * uint32_t(slot), ts);  // the TValue's type stays 4 (string)
    p.set_instruction(0, kLOADK | (2u << 6) | (uint32_t(slot) << 14));
    p.set_instruction(1, kRETURN | (2u << 6) | (2u << 23));
    ++done;
  });
  if (done) REXLOG_INFO("player_character: {} spawns {} ({} function(s))", main.source(), unit->second, done);
}

}  // namespace wwof::player_character
