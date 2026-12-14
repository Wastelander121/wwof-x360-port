// wwof - Gameplay Enhancements as launcher switches (user, 14 Dec): --cheat_health_improvement, --cheat_super_weapons,
// --cheat_unlimited_ammo, --cheat_unlimited_adrenaline, --cheat_one_shot_one_kill (all off by default).
//
// The game's "Gameplay Enhancements" (cheats, entered as 8-digit binary codes on the Secret Codes screen) are kept by
// the Lua class CheatsManager (compiled\x360\data\lib\managers\CheatsManager.luc; it's in quick.bundle and every
// level's LinearFile, tools/unpack_linearfile.py; the list in data\settings\cheats.xmb). The rest of the game asks it
// through one method per enhancement, each `return self:get_cheat("cheatNN"):is_active()`:
//   life_x3 (cheat02, Health Improvement: PlayerDamage), super_weapons (cheat03: ScriptElements, the level's start
//   weapons), unlimited_ammo (cheat04: PlayerWeapon, PlayerInQM), unlimited_adrenaline (cheat05: PlayerAdrenaline),
//   one_shot_one_kill (cheat08: BaseBulletWeapon).
// With a switch on, that method's first two instructions become `return true` once the script is loaded (after
// luaU_undump, skip_intro.cpp's hook; in the loaded function tree, src/lua_proto.h: the script arrives in 8 KB blocks), so the enhancement is on in every level whether or not its code was entered or it's on in
// the pause menu. These five are the ones the game says disable achievements (block_achievements="true"), so with
// any of them forced on, any_blocker (achievements held back) and has_cheated (the HUD's mark) return true too, as the
// game's own activation would do.
// The five methods share the same code (their constants differ, not their instructions), so each is told apart by
// the "cheatNN" string in the constants just after its code. Matched with the constant indices masked out (first
// build, 14 Dec 20:57: the copy the game loads isn't the levels' LinearFile copy word for word: "0 forced on"). Lua 5.1 big-endian; instructions aren't 4-byte aligned
// in the file, so it's scanned byte by byte. Super Weapons takes effect at a level's start (its start weapons).

#include "generated/default/wwof_pch.h"

#include "cheats.h"
#include "lua_proto.h"

#include <cstdint>
#include <string>

#include <rex/cvar.h>
#include <rex/logging.h>

REXCVAR_DEFINE_BOOL(cheat_health_improvement, false, "Cheats",
                    "Gameplay Enhancement Health Improvement always on (achievements are disabled while on)");
REXCVAR_DEFINE_BOOL(cheat_super_weapons, false, "Cheats",
                    "Gameplay Enhancement Super Weapons always on, from a level's start (achievements disabled)");
REXCVAR_DEFINE_BOOL(cheat_unlimited_ammo, false, "Cheats",
                    "Gameplay Enhancement Unlimited Ammo always on (achievements are disabled while on)");
REXCVAR_DEFINE_BOOL(cheat_unlimited_adrenaline, false, "Cheats",
                    "Gameplay Enhancement Unlimited Adrenaline always on (achievements are disabled while on)");
REXCVAR_DEFINE_BOOL(cheat_one_shot_one_kill, false, "Cheats",
                    "Gameplay Enhancement One Shot One Kill always on (achievements are disabled while on)");

namespace wwof::cheats {

namespace {

using wwof::lua::Proto;

constexpr uint32_t kLoadTrue = 0x00800042;   // LOADBOOL 1 1 0
constexpr uint32_t kReturnOne = 0x0100005e;  // RETURN 1 2 0
// Opcodes (Lua 5.1).
constexpr uint32_t kGETTABLE = 6, kSELF = 11, kLOADK = 1, kCALL = 28, kTAILCALL = 29, kRETURN = 30, kLT = 24;

struct Switch {
  const char* id;    // the string the method's LOADK loads
  const char* name;  // for the log
  bool (*on)();
};
const Switch kSwitches[] = {
    {"cheat02", "Health Improvement", [] { return REXCVAR_GET(cheat_health_improvement); }},
    {"cheat03", "Super Weapons", [] { return REXCVAR_GET(cheat_super_weapons); }},
    {"cheat04", "Unlimited Ammo", [] { return REXCVAR_GET(cheat_unlimited_ammo); }},
    {"cheat05", "Unlimited Adrenaline", [] { return REXCVAR_GET(cheat_unlimited_adrenaline); }},
    {"cheat08", "One Shot One Kill", [] { return REXCVAR_GET(cheat_one_shot_one_kill); }},
};

// `return self:get_cheat("cheatNN"):is_active()`: the string, or "" if p isn't such a method.
std::string QueryId(const Proto& p) {
  if (p.sizecode() < 5) return {};
  const uint32_t i0 = p.instruction(0), i1 = p.instruction(1), i2 = p.instruction(2), i3 = p.instruction(3),
                 i4 = p.instruction(4);
  if (lua::Op(i0) != kSELF || lua::Op(i1) != kLOADK || lua::Op(i2) != kCALL || lua::Op(i3) != kSELF ||
      lua::Op(i4) != kTAILCALL)
    return {};
  if (p.constant(lua::C(i0) & 0xff) != "get_cheat" || p.constant(lua::C(i3) & 0xff) != "is_active") return {};
  return p.constant(lua::Bx(i1));
}

// any_blocker: `return self._blockers > 0` (GETTABLE '_blockers'; LT; JMP; LOADBOOL; LOADBOOL; RETURN).
bool IsAnyBlocker(const Proto& p) {
  return p.sizecode() >= 6 && lua::Op(p.instruction(0)) == kGETTABLE && lua::Op(p.instruction(1)) == kLT &&
         p.constant(lua::C(p.instruction(0)) & 0xff) == "_blockers";
}

// has_cheated: `return self._cheated` (GETTABLE '_cheated'; RETURN).
bool IsHasCheated(const Proto& p) {
  return p.sizecode() >= 2 && lua::Op(p.instruction(0)) == kGETTABLE && lua::Op(p.instruction(1)) == kRETURN &&
         p.constant(lua::C(p.instruction(0)) & 0xff) == "_cheated";
}

}  // namespace

void PatchLoaded(uint32_t main_proto) {
  bool any = false;
  for (const Switch& s : kSwitches) any |= s.on();
  if (!any || !Proto{main_proto}.valid()) return;
  if (Proto{main_proto}.source().find("CheatsManager") == std::string::npos) return;
  int forced = 0, blockers = 0, queries = 0;
  lua::ForEach(main_proto, [&](const Proto& p) {
    if (const std::string id = QueryId(p); !id.empty()) {
      ++queries;
      for (const Switch& s : kSwitches) {
        if (!s.on() || id != s.id) continue;
        p.set_instruction(0, kLoadTrue);
        p.set_instruction(1, kReturnOne);
        REXLOG_INFO("cheats: {} on ({})", s.name, s.id);
        ++forced;
      }
    } else if (IsAnyBlocker(p)) {
      p.set_instruction(0, kLoadTrue);
      p.set_instruction(1, kReturnOne);
      ++blockers;
    } else if (IsHasCheated(p)) {
      p.set_instruction(0, kLoadTrue);
      ++blockers;
    }
  });
  REXLOG_INFO("cheats: {} enhancement(s) forced on ({} cheat queries found); achievements {}", forced, queries,
              blockers >= 2 ? "disabled while they are" : "check not found (still enabled)");
}

}  // namespace wwof::cheats
