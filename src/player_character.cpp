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
// from quick.bundle: SDK patch 0045's read filter (Install, from WwofApp::OnPostSetup) sees every read; after a read
// from quick.bundle, `<model file="beings_player_spider"/>` in the
// player_spider's object becomes one for the spiderGirl (spider02_* textures) or khaty model (RewriteObject).

#include "generated/default/wwof_pch.h"

#include "player_character.h"
#include "lua_proto.h"

#include <cstdint>
#include <cstring>
#include <map>
#include <string>
#include <string_view>
#include <vector>

#include <rex/cvar.h>
#include <rex/kernel/xboxkrnl/read_filter.h>
#include <rex/logging.h>

REXCVAR_DEFINE_STRING(player_character, "game", "Gameplay",
                      "Play as: game (the game's choice, its character cheats included), sloan, arana, cathy or "
                      "Spider (Original)");

namespace wwof::player_character {

namespace {

constexpr uint32_t kLOADK = 1, kRETURN = 30;

const std::map<std::string, std::string> kUnits = {
    {"sloan", "player_sloan"}, { "janice", "player_janice" }, {"airplanebodyguard", "player_bodyguard"}, {"brummel", "player_brummel"}, { "immortalbandaged", "player_immortal" }, {"cross", "cross"}, {"crossKillerSuit", "crossKillerSuit"}, {"wesley", "player"}, {"wesleyKillerBody", "wesleyKillerBody"}, {"wesleyKillerSuit", "wesleyKillerSuit"}, {"russian", "player_russian"}, {"swatleader", "player_swatleader"}, {"swatleaderalt", "player_swatleaderFEAR"}, {"henchman1", "player_fastkiller"}, {"arana", "player_spider"}, {"cathy", "player_spider"}, {"spider", "player_spider"} };
// Arana / Cathy: player_spider's object (beings_player_spider.xml) rewritten as it's read, for another model: the
// model and material name, every spider_* part name, and the visible meshes. Everything that makes it a player
// (animation set "wesley", group "player", Wesley's attachment points, bodies) stays: the NPC objects
// (beings_spiderGirl, beings_khaty) have their own animation set and group "enemy", and spawning player_spider with
// one of them crashed (18 Dec 18:27). All three models have the same collision parts and wesley_*_xtr points.
struct Model {
  const char* name;
  std::vector<const char*> meshes;
};
const std::map<std::string, Model> kModels = {
    {"arana", {"spiderGirl", {"head", "hands", "body", "eyes"}}},  // as the game's own unused beings_player_arana
    {"cathy", {"khaty", {"arms", "body", "eyes", "hair"}}}};

std::string ReplaceAll(std::string s, std::string_view from, std::string_view to) {
  for (size_t at = s.find(from); at != std::string::npos; at = s.find(from, at + to.size()))
    s.replace(at, from.size(), to);
  return s;
}

// beings_player_spider's text, if it's in this read whole, rewritten for `model` in the same number of bytes.
void RewriteObject(uint8_t* data, uint32_t size, const Model& model) {
  static const std::string head = "<dynamic_object>";
  static const std::string diesel = "<diesel file=\"spider\" materials=\"spider\"";
  static const std::string tail = "</dynamic_object>";
  const std::string_view text(reinterpret_cast<const char*>(data), size);
  for (size_t at = text.find(diesel); at != std::string_view::npos; at = text.find(diesel, at + 1)) {
    const size_t start = text.rfind(head, at);
    const size_t end = text.find(tail, at);
    if (start == std::string_view::npos || at - start > 64 || end == std::string_view::npos) continue;
    const size_t length = end + tail.size() - start;
    std::string out(text.substr(start, length));
    // The visible meshes: the target model's own.
    const size_t group = out.find("<graphic_group name=\"body\"");
    const size_t group_end = group == std::string::npos ? group : out.find("</graphic_group>", group);
    const size_t inner = group == std::string::npos ? group : out.find('>', group);
    if (group_end == std::string::npos || inner == std::string::npos || inner > group_end) continue;
    std::string meshes = "\n";
    for (const char* m : model.meshes)
      meshes += std::string("<object name=\"spider_") + m + "_mesh\" shadow_caster=\"true\"/>\n";
    out.replace(inner + 1, group_end - inner - 1, meshes);
    out = ReplaceAll(std::move(out), "spider", model.name);
    // Room for longer names: indentation dropped.
    std::string packed;
    packed.reserve(out.size());
    bool line_start = false;
    for (char c : out) {
      if (line_start && (c == ' ' || c == '\t')) continue;
      line_start = c == '\n';
      packed += c;
    }
    if (packed.size() > length) continue;
    std::memcpy(data + start, packed.data(), packed.size());
    std::memset(data + start + packed.size(), ' ', length - packed.size());
    static bool told = false;
    if (!told) {
      told = true;
      REXLOG_INFO("player_character: player_spider's object now uses the {} model", model.name);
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

namespace wwof::player_character {

// Every file read (SDK patch 0045, NtReadFile): player_spider's model swapped when a choice borrows that unit. (The
// guest read wrapper sub_829D83C8 doesn't see every read: the bundle is also read through a stored pointer to the
// NtReadFile thunk, 0x82D63DC8; 18 Dec 18:13 the swap never ran from there.)
namespace {
void FilterRead(const std::string& path, uint64_t, uint8_t* data, uint32_t length) {
  static const std::string choice = REXCVAR_GET(player_character);
  const auto model = kModels.find(choice);
  if (model == kModels.end() || length < 64 || !path.ends_with("quick.bundle")) return;
  RewriteObject(data, length, model->second);
}
}  // namespace

void Install() {
  if (kModels.count(REXCVAR_GET(player_character))) rex::kernel::xboxkrnl::SetReadFilter(&FilterRead);
}

}  // namespace wwof::player_character
