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
// With a switch on, that method's first two instructions become `return true` when the script loads (luaU_undump,
// skip_intro.cpp's hook), so the enhancement is on in every level whether or not its code was entered or it's on in
// the pause menu. These five are the ones the game says disable achievements (block_achievements="true"), so with
// any of them forced on, any_blocker (achievements held back) and has_cheated (the HUD's mark) return true too, as the
// game's own activation would do.
// The five methods share the same code (their constants differ, not their instructions), so each is told apart by
// the "cheatNN" string in the constants just after its code. Matched with the constant indices masked out (first
// build, 14 Dec 20:57: the copy the game loads isn't the levels' LinearFile copy word for word: "0 forced on"). Lua 5.1 big-endian; instructions aren't 4-byte aligned
// in the file, so it's scanned byte by byte. Super Weapons takes effect at a level's start (its start weapons).

#include "generated/default/wwof_pch.h"

#include "cheats.h"

#include <cstdint>
#include <cstring>

#include <rex/cvar.h>
#include <rex/logging.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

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

rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }
uint32_t Load32(uint32_t guest) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(guest)); }

uint32_t ReadBE(const uint8_t* p) { return uint32_t(p[0]) << 24 | uint32_t(p[1]) << 16 | uint32_t(p[2]) << 8 | p[3]; }
void WriteBE(uint8_t* p, uint32_t v) {
  p[0] = uint8_t(v >> 24), p[1] = uint8_t(v >> 16), p[2] = uint8_t(v >> 8), p[3] = uint8_t(v);
}

constexpr uint32_t kLoadTrue = 0x00800042;   // LOADBOOL 1 1 0
constexpr uint32_t kReturnOne = 0x0100005e;  // RETURN 1 2 0

// `return self:get_cheat(K1):is_active()`: SELF 1 0 K0; LOADK 3 K1; CALL 1 3 2; SELF 1 1 K2; TAILCALL 1 2 0.
constexpr uint32_t kQuery[] = {0x0040004b, 0x000040c1, 0x0180805c, 0x00c0804b, 0x0100005d};
// has_cheated: GETTABLE 1 0 K0 ('_cheated'); RETURN 1 2 0.
constexpr uint32_t kHasCheated[] = {0x00400046, 0x0100005e};
// any_blocker: GETTABLE 1 0 K0 ('_blockers'); LT 1 K1 r1; JMP 1; LOADBOOL 1 0 1; LOADBOOL 1 1 0; RETURN 1 2 0.
constexpr uint32_t kAnyBlocker[] = {0x00400046, 0x80804058, 0x80000016, 0x00004042, 0x00800042, 0x0100005e};

struct Switch {
  const char* id;    // the constant after the method's code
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

// Lua 5.1 instruction fields: op bits 0-5, A 6-13, C 14-22, B 23-31 (Bx 14-31).
constexpr uint32_t kOpA = 0x00003fff;          // op and A
constexpr uint32_t kOpAB = kOpA | 0xff800000;  // op, A and B (C is the constant index)
constexpr uint32_t kOpAC = kOpA | 0x007fc000;  // op, A and C (B is the constant index)
constexpr uint32_t kAll = 0xffffffff;
constexpr uint32_t kQueryMask[] = {kOpAB, kOpA, kAll, kOpAB, kAll};
constexpr uint32_t kHasCheatedMask[] = {kOpAB, kAll};
constexpr uint32_t kAnyBlockerMask[] = {kOpAB, kOpAC, kAll, kAll, kAll, kAll};

template <size_t N>
bool Matches(const uint8_t* data, uint32_t n, uint32_t i, const uint32_t (&words)[N], const uint32_t (&masks)[N]) {
  if (i + N * 4 > n) return false;
  for (size_t w = 0; w < N; ++w)
    if ((ReadBE(data + i + w * 4) & masks[w]) != (words[w] & masks[w])) return false;
  return true;
}

// The string constant (with its NUL) within the bytes just after a method's code (its constants follow it).
bool Near(const uint8_t* data, uint32_t n, uint32_t from, const char* text) {
  const size_t len = std::strlen(text) + 1;
  for (uint32_t i = from; i + len <= n && i < from + 96; ++i)
    if (std::memcmp(data + i, text, len) == 0) return true;
  return false;
}

bool Contains(const uint8_t* data, uint32_t n, const char* text) {
  const size_t len = std::strlen(text);
  for (uint32_t i = 0; i + len <= n; ++i)
    if (std::memcmp(data + i, text, len) == 0) return true;
  return false;
}

}  // namespace

void Patch(uint32_t zio) {
  bool any = false;
  for (const Switch& s : kSwitches) any |= s.on();
  if (!any) return;
  const uint32_t n = Load32(zio), p = Load32(zio + 4);
  if (!n || !p || n > 1u << 20) return;
  uint8_t* data = Mem()->TranslateVirtual<uint8_t*>(p);
  if (!Contains(data, n, "unlimited_adrenaline") || !Contains(data, n, "any_blocker")) return;  // CheatsManager
  int forced = 0, blockers = 0, queries = 0;
  for (uint32_t i = 0; i + 8 <= n; ++i) {
    if (Matches(data, n, i, kQuery, kQueryMask)) {
      ++queries;
      for (const Switch& s : kSwitches) {
        if (!s.on() || !Near(data, n, i + sizeof(kQuery), s.id)) continue;
        WriteBE(data + i, kLoadTrue);
        WriteBE(data + i + 4, kReturnOne);
        REXLOG_INFO("cheats: {} on ({})", s.name, s.id);
        ++forced;
        break;
      }
    } else if (Matches(data, n, i, kAnyBlocker, kAnyBlockerMask)) {
      WriteBE(data + i, kLoadTrue);
      WriteBE(data + i + 4, kReturnOne);
      ++blockers;
    } else if (Matches(data, n, i, kHasCheated, kHasCheatedMask) &&
               Near(data, n, i + sizeof(kHasCheated), "_cheated")) {
      WriteBE(data + i, kLoadTrue);
      ++blockers;
    }
  }
  REXLOG_INFO("cheats: {} enhancement(s) forced on ({} cheat queries in the script, {} bytes); achievements {}", forced,
              queries, n, blockers == 2 ? "disabled while they are" : "check not found (still enabled)");
}

}  // namespace wwof::cheats
