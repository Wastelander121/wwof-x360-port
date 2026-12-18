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

// Arana / Cathy (18 Dec 18:10): player_arana isn't in the unit database (compiled\x360\index.bdb has no player_arana
// or beings_player_arana: World's unit lookup found nothing and the spawn crashed), and Cathy has no player unit. Both
// spawn player_spider (in the database; the henchman skin) with its model swapped while the game reads its unit file
// from quick.bundle: sub_829D83C8 (file object r3 (handle @40), buffer r4, size r5, offset r6) is the game's one
// NtReadFile caller for its data; after a read from quick.bundle, `<model file="beings_player_spider"/>` in the
// player_spider unit becomes `<model file="beings_spiderGirl"/>` (the boss's object, spider02_* textures) or
// `<model file="beings_khaty"/>`, padded with spaces to the same length. Both objects are in the database.

#include "generated/default/wwof_pch.h"

#include "player_character.h"
#include "lua_proto.h"

#include <cstdint>
#include <cstring>
#include <map>
#include <string>
#include <string_view>

#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc/context.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xfile.h>

REXCVAR_DEFINE_STRING(player_character, "game", "Gameplay",
                      "Play as: game (the game's choice, its character cheats included), sloan, arana, cathy or "
                      "spider (Spider's henchman)");

REX_EXTERN(__imp__sub_829D83C8);

namespace wwof::player_character {

namespace {

constexpr uint32_t kLOADK = 1, kRETURN = 30;

const std::map<std::string, std::string> kUnits = {
    {"sloan", "player_sloan"}, {"arana", "player_spider"}, {"cathy", "player_spider"}, {"spider", "player_spider"}};
// The object player_spider's unit file loads instead of its own, for the choices that borrow it.
const std::map<std::string, std::string> kModels = {{"arana", "beings_spiderGirl"}, {"cathy", "beings_khaty"}};

// player_spider's unit file as read from quick.bundle: its model swapped for `object` (same length, spaces after).
void SwapModel(uint8_t* data, uint32_t size, const std::string& object) {
  static const std::string unit = "name=\"player_spider\"";
  static const std::string model = "<model file=\"beings_player_spider\"/>";
  const std::string with = "<model file=\"" + object + "\"/>";
  if (with.size() > model.size()) return;
  const std::string_view text(reinterpret_cast<const char*>(data), size);
  for (size_t at = text.find(unit); at != std::string_view::npos; at = text.find(unit, at + 1)) {
    const size_t m = text.find(model, at);
    if (m == std::string_view::npos || m - at > 400) continue;
    std::memcpy(data + m, with.data(), with.size());
    std::memset(data + m + with.size(), ' ', model.size() - with.size());
    static bool told = false;
    if (!told) {
      told = true;
      REXLOG_INFO("player_character: player_spider's unit loads {}", object);
    }
  }
}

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

// The game's file reads (see the top): player_spider's model swapped when a choice borrows that unit.
REX_HOOK_RAW(sub_829D83C8) {
  const uint32_t file = ctx.r3.u32, buffer = ctx.r4.u32, size = ctx.r5.u32;
  __imp__sub_829D83C8(ctx, base);
  if (ctx.r3.u32 != 0 || size < 64) return;  // NTSTATUS: 0 = read
  static const std::string choice = REXCVAR_GET(player_character);
  const auto model = wwof::player_character::kModels.find(choice);
  if (model == wwof::player_character::kModels.end()) return;
  const uint32_t handle = *wwof::lua::Mem()->TranslateVirtual<const uint32_t*>(file + 40);
  auto object = REX_KERNEL_OBJECTS()->LookupObject<rex::system::XFile>(__builtin_bswap32(handle));
  if (!object || !object->path().ends_with("quick.bundle")) return;
  wwof::player_character::SwapModel(wwof::lua::Mem()->TranslateVirtual<uint8_t*>(buffer), size, model->second);
}
