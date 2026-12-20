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
#include "anim_retarget.h"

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
                      "Play as: game (the game's choice, its character cheats included), sloan, arana, cathy, "
                      "pekwarski, caroline, immortal, immortalscarred, spider, ... (installer/wwof_launcher.py)");

namespace wwof::player_character {

namespace {

constexpr uint32_t kLOADK = 1, kRETURN = 30;

const std::map<std::string, std::string> kUnits = {
    {"sloan", "player_sloan"}, { "janice", "player_janice" }, {"airplanebodyguard", "player_bodyguard"}, {"brummel", "player_brummel"}, { "immortalbandaged", "player_immortal" }, {"cross", "cross"}, {"crossKillerSuit", "crossKillerSuit"}, {"wesley", "player"}, {"wesleyKillerBody", "wesleyKillerBody"}, {"wesleyKillerSuit", "wesleyKillerSuit"}, {"russian", "player_russian"}, {"swatleader", "player_swatleader"}, {"swatleaderalt", "player_swatleaderFEAR"}, {"henchman1", "player_fastkiller"}, {"arana", "player_spider"}, {"cathy", "player_spider"}, {"spider", "player_spider"}, {"pekwarski", "player_bodyguard"}, {"caroline", "player_bodyguard"}, {"immortal", "player_immortal"}, {"immortalscarred", "player_immortal"} };
// Characters with no player unit of their own borrow a shipped player unit, whose object (beings_player_*.xml) is
// rewritten as it's read: the model and material names, the borrowed model's part names, and the visible meshes.
// Everything that makes it a player (animation set "wesley", group "player", Wesley's attachment points, bodies)
// stays: the NPC objects have their own animation set and group "enemy", and spawning player_spider with one of them
// crashed (18 Dec 18:27). The models' collision parts (*_Head_col, *_Spine1_col...) all have the same names.
//   Arana / Cathy (18 Dec): player_spider's object, for the spiderGirl / khaty models.
//   Pekwarski / Caroline (20 Dec): player_bodyguard's object (bodyguard model, bodyGuard02 materials), for the
//     pekwarski / caroline models. The grey enemy bodyguards (beings_bodyguard_grey, beings_cs_bodyguard_grey) have
//     the same <diesel> line, so only an object with animation set "wesley" (the player's) is rewritten.
//   The Immortal unmasked / scarred (20 Dec): player_immortal's object (the french_leader model, bandaged head
//     head2_mesh) with head1 (beings_french_leader) or head3 (beings_french_leader_deformed, right eye hidden)
//     shown instead. Same model, so no names change.
struct Model {
  const char* host_diesel;   // the borrowed object's <diesel ...> start, as in the file
  const char* new_diesel;    // what it becomes, or nullptr to keep it
  const char* parts_from;    // text replaced in the rest of the object (part names), or nullptr
  const char* parts_to;
  const char* mesh_prefix;   // visible meshes: <mesh_prefix>_<mesh>_mesh
  std::vector<const char*> meshes;
  // Meshes of the model listed hidden: a mesh the graphic group doesn't name is drawn (20 Dec: the Immortal's
  // unmasked head showed with the bandaged head2 and the NPC body_mesh, flickering, when only the shown ones were
  // listed). Arana / Cathy / Pekwarski / Caroline list all their model's meshes (as the NPC objects, none hidden).
  std::vector<const char*> hidden = {};
};
const char* const kSpider = "<diesel file=\"spider\" materials=\"spider\"";
const char* const kBodyguard = "<diesel file=\"bodyguard\" materials=\"bodyGuard02\"";
const char* const kImmortal = "<diesel file=\"french_leader\" materials=\"frenchLeaderBandage\"";
const std::map<std::string, Model> kModels = {
    // as the game's own unused beings_player_arana
    {"arana", {kSpider, "<diesel file=\"spiderGirl\" materials=\"spiderGirl\"", "spider", "spiderGirl", "spiderGirl",
               {"head", "hands", "body", "eyes"}}},
    {"cathy", {kSpider, "<diesel file=\"khaty\" materials=\"khaty\"", "spider", "khaty", "khaty",
               {"arms", "body", "eyes", "hair"}}},
    // as beings_pekwarski / beings_caroline (the NPCs)
    {"pekwarski", {kBodyguard, "<diesel file=\"pekwarski\" materials=\"pekwarski\"", "bodyguard_", "pekwarski_",
                   "pekwarski", {"head", "eyes", "hands", "body"}}},
    {"caroline", {kBodyguard, "<diesel file=\"caroline\" materials=\"caroline\"", "bodyguard_", "caroline_",
                  "caroline", {"head", "teeth", "hair", "body", "hands", "eyes"}}},
    // player_immortal's own meshes (bodyplay: the player's body) with another head
    {"immortal", {kImmortal, nullptr, nullptr, nullptr, "frenchLeader",
                  {"hands", "eyeRight", "eyeLeft", "teethUp", "teethDown", "legs", "head1", "bodyplay"},
                  {"body", "head2", "head3"}}},
    {"immortalscarred", {kImmortal, nullptr, nullptr, nullptr, "frenchLeader",
                         {"hands", "eyeLeft", "teethUp", "teethDown", "legs", "head3", "bodyplay"},
                         {"eyeRight", "body", "head1", "head2"}}}};

std::string ReplaceAll(std::string s, std::string_view from, std::string_view to) {
  for (size_t at = s.find(from); at != std::string::npos; at = s.find(from, at + to.size()))
    s.replace(at, from.size(), to);
  return s;
}

// The borrowed player object's text, if it's in this read whole, rewritten for `model` in the same number of bytes.
void RewriteObject(uint8_t* data, uint32_t size, const Model& model) {
  static const std::string head = "<dynamic_object>";
  static const std::string tail = "</dynamic_object>";
  static const std::string player_anims = "<animation_set name=\"wesley\"/>";
  const std::string diesel = model.host_diesel;
  const std::string_view text(reinterpret_cast<const char*>(data), size);
  for (size_t at = text.find(diesel); at != std::string_view::npos; at = text.find(diesel, at + 1)) {
    const size_t start = text.rfind(head, at);
    const size_t end = text.find(tail, at);
    if (start == std::string_view::npos || at - start > 64 || end == std::string_view::npos) continue;
    const size_t length = end + tail.size() - start;
    // Only the player's object: an NPC object with the same model line has its own animation set.
    const size_t anims = text.find("<animation_set", at);
    if (anims == std::string_view::npos || anims > end || text.compare(anims, player_anims.size(), player_anims) != 0)
      continue;
    const std::string header(text.substr(start, at - start));
    std::string rest(text.substr(at + diesel.size(), length - (at - start) - diesel.size()));
    if (model.parts_from) rest = ReplaceAll(std::move(rest), model.parts_from, model.parts_to);
    // The visible meshes: the target model's own.
    const size_t group = rest.find("<graphic_group name=\"body\"");
    const size_t group_end = group == std::string::npos ? group : rest.find("</graphic_group>", group);
    const size_t inner = group == std::string::npos ? group : rest.find('>', group);
    if (group_end == std::string::npos || inner == std::string::npos || inner > group_end) continue;
    std::string meshes = "\n";
    for (const char* m : model.meshes)
      meshes += std::string("<object name=\"") + model.mesh_prefix + "_" + m + "_mesh\" shadow_caster=\"true\"/>\n";
    for (const char* m : model.hidden)
      meshes += std::string("<object name=\"") + model.mesh_prefix + "_" + m +
                "_mesh\" shadow_caster=\"true\" hidden=\"true\"/>\n";
    rest.replace(inner + 1, group_end - inner - 1, meshes);
    std::string out = header + (model.new_diesel ? model.new_diesel : diesel) + rest;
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
      REXLOG_INFO("player_character: the borrowed player object now shows {} ({} meshes)", model.mesh_prefix,
                  model.meshes.size());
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

// Every file read (SDK patch 0045, NtReadFile): the borrowed player object rewritten when a choice needs it. (The
// guest read wrapper sub_829D83C8 doesn't see every read: the bundle is also read through a stored pointer to the
// NtReadFile thunk, 0x82D63DC8; 18 Dec 18:13 the swap never ran from there.)
namespace {
// Cathy's model (db\model\k\khaty.diesel) has a material with no name in the body mesh's material group (head,
// "", body, legs); no material config has it, so that part (her eyes and mouth) drew black outside her head (user
// screenshot, 20 Dec 13:06; with the animation fix on or off). Its id in the group becomes khaty_head_mat's, the
// material the eyes mesh uses too: the group's count and four ids, little-endian, the second id replaced.
constexpr uint32_t kKhatyGroup[5] = {4, 0x015A0AA4, 0x015A0B84, 0x015A0C64, 0x015A0D44};
constexpr uint32_t kKhatyHeadMat = 0x015A0AA4;

void FixKhatyMaterial(uint8_t* data, uint32_t length) {
  const std::string_view text(reinterpret_cast<const char*>(data), length);
  const std::string_view pattern(reinterpret_cast<const char*>(kKhatyGroup), sizeof(kKhatyGroup));
  const size_t at = text.find(pattern);
  if (at == std::string_view::npos) return;
  std::memcpy(data + at + 8, &kKhatyHeadMat, 4);
  static bool told = false;
  if (!told) {
    told = true;
    REXLOG_INFO("player_character: khaty.diesel's unnamed material now uses khaty_head_mat");
  }
}

void FilterRead(const std::string& path, uint64_t, uint8_t* data, uint32_t length) {
  static const std::string choice = REXCVAR_GET(player_character);
  const auto model = kModels.find(choice);
  if (model == kModels.end() || length < 64 || !path.ends_with("quick.bundle")) return;
  RewriteObject(data, length, model->second);
  if (choice == "cathy") FixKhatyMaterial(data, length);
}
}  // namespace

void Install() {
  if (kModels.count(REXCVAR_GET(player_character))) rex::kernel::xboxkrnl::SetReadFilter(&FilterRead);
  // Wesley's animations fitted to the female skeleton (Arana, Cathy, Caroline; src/anim_retarget.cpp).
  wwof::anim_retarget::Install(REXCVAR_GET(player_character));
}

}  // namespace wwof::player_character
