// wwof - combat music off (user request, 18 Dec: "an annoying combat track that plays during every combat encounter
// ... you can't disable it without muting music entirely"): --combat_music (default on).
//
// Each level plays one song (ScriptElements' ScriptPlayMusic: managers.music2:play_nice(song)) with three modes the
// music system cross-fades between: "navigation_calm", "navigation" and "battle". The player's PlayerMusic:update
// (compiled\x360\data\lib\units\beings\player\PlayerMusic.luc, main/16) picks the mode once a second:
//     mode = "navigation_calm"; if enemies in combat > 0 then mode = "battle"
//     elseif enemies near and distracted > 0 then mode = "navigation" end
//     if mode ~= current then managers.music2:set_mode(mode) end
// With --combat_music=false its LOADKs of "battle" and "navigation" both load "navigation_calm", so the level's calm
// exploration music plays on. (Until 20 Dec only battle -> navigation: but some songs play the combat section for
// navigation too, e.g. level 1's 01_cross_apartment_cross_apartment / _apartment_man_ha000 (navigation and battle
// both music_track24 from 37.5 s; 9 of 45 songs have navigation == battle), so level 1's early fights kept it.
// Player report 20 Dec; user chose calm music only over rewriting those songs, which load compressed from the
// level's LinearFile.) Changed in the loaded function (after luaU_undump, skip_intro's
// hook; src/lua_proto.h), found by its constants ('battle', 'navigation', 'set_mode') in a script named PlayerMusic.
// PlayerMusic's older change_state / _combat_music ("action") path isn't called by anything (14 Dec scripts).

// 20 Dec (player: "action music still played during the slow motion sequence"): mode changes also come from
// elsewhere (CoreActionManager's music actions: music:player():set_mode(self.music_mode, ...), data-driven). So the
// music system's own MusicPlayer:set_mode (core\lib\core\managers\music\CoreMusicPlayer.lua main/10, every mode
// change goes through it) maps them too: its first instructions (a _log call and the new_mode_name type assert, 0-14)
// become
//     0 EQ 0 r1 K"battle"; 1 JMP +1; 2 LOADK r1 K"navigation_calm"
//     3 EQ 0 r1 K"navigation"; 4 JMP +1; 5 LOADK r1 K"navigation_calm"; 6 JMP -> 15
// with the constants of the removed code (_log, set_mode, the assert's message) repointed at those three strings.
// Lua compares strings by identity, so they're made with the game's luaS_newlstr (0x8269B588: L, chars, length;
// interns, returning the existing string), chars in a SystemHeapAlloc buffer. Lua 5.1 EQ: jump by the next JMP's sBx
// when (equal == A), then skip that JMP.

#include "generated/default/wwof_pch.h"

#include "combat_music.h"
#include "lua_proto.h"

#include <cstdint>
#include <cstring>
#include <string>

#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc/context.h>

REXCVAR_DEFINE_BOOL(combat_music, true, "Audio",
                    "The level's combat music during fights (false: the level's exploration music keeps playing)");

REX_EXTERN(__imp__sub_8269B588);  // luaS_newlstr(lua_State*, const char*, size_t) -> TString*

namespace wwof::combat_music {

namespace {

constexpr uint32_t kLOADK = 1;

// The index of string constant `text` in p, or -1.
int ConstantIndex(const wwof::lua::Proto& p, const char* text) {
  for (uint32_t i = 0; i < p.sizek(); ++i)
    if (p.constant(i) == text) return int(i);
  return -1;
}

constexpr uint32_t kMOVE = 0, kJMP = 22, kEQ = 23;
constexpr uint32_t kJmpBias = 131071;  // MAXARG_sBx

uint32_t Jmp(int sbx) { return kJMP | (uint32_t(sbx + int(kJmpBias)) << 14); }
uint32_t EqNot(uint32_t reg, uint32_t k) { return kEQ | (0u << 6) | ((0x100u | k) << 14) | (reg << 23); }
uint32_t Loadk(uint32_t reg, uint32_t k) { return kLOADK | (reg << 6) | (k << 14); }

// The game's interned string for `text` (luaS_newlstr in the guest), or 0.
uint32_t Intern(uint32_t L, const char* text, PPCContext& ctx, uint8_t* base) {
  static uint32_t buffer = 0;
  if (!buffer) buffer = wwof::lua::Mem()->SystemHeapAlloc(64);
  const size_t len = std::strlen(text);
  if (!buffer || len >= 64 || !wwof::lua::Plausible(L)) return 0;
  std::memcpy(wwof::lua::Mem()->TranslateVirtual<char*>(buffer), text, len + 1);
  PPCContext saved = ctx;
  ctx.r3.u64 = L;
  ctx.r4.u64 = buffer;
  ctx.r5.u64 = len;
  __imp__sub_8269B588(ctx, base);
  const uint32_t ts = ctx.r3.u32;
  ctx = saved;
  return ts;
}

// MusicPlayer:set_mode (see the top): battle and navigation become navigation_calm. True when changed.
bool PatchSetMode(const wwof::lua::Proto& p, uint32_t L, PPCContext& ctx, uint8_t* base) {
  const int slot_log = ConstantIndex(p, "_log"), slot_name = ConstantIndex(p, "set_mode");
  const int slot_msg = ConstantIndex(p, "Parameter new_mode_name must be of type string");
  if (slot_log < 0 || slot_name < 0 || slot_msg < 0 || slot_log > 255 || slot_name > 255 || p.sizecode() < 16)
    return false;
  // The code being replaced, as the game has it: SELF, LOADK, MOVE, MOVE, CALL (the _log call), then the assert.
  static const uint32_t kOps[] = {11, 1, 0, 0, 28, 5, 5, 0, 28, 23, 22, 2, 2, 1, 28};
  for (uint32_t i = 0; i < 15; ++i)
    if (wwof::lua::Op(p.instruction(i)) != kOps[i]) return false;
  const uint32_t battle = Intern(L, "battle", ctx, base), near = Intern(L, "navigation", ctx, base),
                 calm = Intern(L, "navigation_calm", ctx, base);
  if (!battle || !near || !calm) return false;
  wwof::lua::Store32(p.k() + 8 * uint32_t(slot_log), battle);  // the TValues stay strings (tt 4)
  wwof::lua::Store32(p.k() + 8 * uint32_t(slot_name), near);
  wwof::lua::Store32(p.k() + 8 * uint32_t(slot_msg), calm);
  const uint32_t code[] = {EqNot(1, slot_log), Jmp(1), Loadk(1, slot_msg),
                           EqNot(1, slot_name), Jmp(1), Loadk(1, slot_msg), Jmp(15 - 7)};
  for (uint32_t i = 0; i < 7; ++i) p.set_instruction(i, code[i]);
  return true;
}

}  // namespace

void PatchLoaded(uint32_t main_proto, uint32_t L, PPCContext& ctx, uint8_t* base) {
  if (REXCVAR_GET(combat_music)) return;
  const wwof::lua::Proto main{main_proto};
  if (!main.valid()) return;
  if (main.source().ends_with("\\CoreMusicPlayer.lua")) {
    bool done = false;
    wwof::lua::ForEach(main_proto, [&](const wwof::lua::Proto& p) {
      if (!done && ConstantIndex(p, "_request_mode_change") >= 0 && ConstantIndex(p, "_mode_change_queue") >= 0)
        done = PatchSetMode(p, L, ctx, base);
    });
    if (done)
      REXLOG_INFO("combat_music: off in MusicPlayer:set_mode (battle and navigation play navigation_calm)");
    else
      REXLOG_WARN("combat_music: MusicPlayer:set_mode isn't as expected; scripted combat music stays");
    return;
  }
  if (main.source().find("PlayerMusic") == std::string::npos) return;
  int changed = 0;
  wwof::lua::ForEach(main_proto, [&](const wwof::lua::Proto& p) {
    const int battle = ConstantIndex(p, "battle"), near = ConstantIndex(p, "navigation"),
              calm = ConstantIndex(p, "navigation_calm");
    if (battle < 0 || near < 0 || calm < 0 || ConstantIndex(p, "set_mode") < 0) return;
    for (uint32_t i = 0; i < p.sizecode(); ++i) {
      const uint32_t ins = p.instruction(i);
      if ((ins & 0x3f) != kLOADK) continue;
      const uint32_t k = wwof::lua::Bx(ins);
      if (k != uint32_t(battle) && k != uint32_t(near)) continue;
      p.set_instruction(i, (ins & 0x3fff) | (uint32_t(calm) << 14));
      ++changed;
    }
  });
  if (changed)
    REXLOG_INFO("combat_music: off (the level's calm exploration music plays through fights; {} mode(s) changed)",
                changed);
  else
    REXLOG_WARN("combat_music: PlayerMusic's \"battle\" mode wasn't found; the combat music stays");
}

}  // namespace wwof::combat_music
