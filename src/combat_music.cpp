// wwof - combat music off (user request, 18 Dec: "an annoying combat track that plays during every combat encounter
// ... you can't disable it without muting music entirely"): --combat_music (default on).
//
// Each level plays one song (ScriptElements' ScriptPlayMusic: managers.music2:play_nice(song)) with three modes the
// music system cross-fades between: "navigation_calm", "navigation" and "battle". The player's PlayerMusic:update
// (compiled\x360\data\lib\units\beings\player\PlayerMusic.luc, main/16) picks the mode once a second:
//     mode = "navigation_calm"; if enemies in combat > 0 then mode = "battle"
//     elseif enemies near and distracted > 0 then mode = "navigation" end
//     if mode ~= current then managers.music2:set_mode(mode) end
// With --combat_music=false its LOADK of "battle" loads "navigation" instead, so a fight keeps the level's tense
// exploration music and the combat track never starts. Changed in the loaded function (after luaU_undump, skip_intro's
// hook; src/lua_proto.h), found by its constants ('battle', 'navigation', 'set_mode') in a script named PlayerMusic.
// PlayerMusic's older change_state / _combat_music ("action") path isn't called by anything (14 Dec scripts).

#include "generated/default/wwof_pch.h"

#include "combat_music.h"
#include "lua_proto.h"

#include <cstdint>
#include <string>

#include <rex/cvar.h>
#include <rex/logging.h>

REXCVAR_DEFINE_BOOL(combat_music, true, "Audio",
                    "The level's combat music during fights (false: the level's exploration music keeps playing)");

namespace wwof::combat_music {

namespace {

constexpr uint32_t kLOADK = 1;

// The index of string constant `text` in p, or -1.
int ConstantIndex(const wwof::lua::Proto& p, const char* text) {
  for (uint32_t i = 0; i < p.sizek(); ++i)
    if (p.constant(i) == text) return int(i);
  return -1;
}

}  // namespace

void PatchLoaded(uint32_t main_proto) {
  if (REXCVAR_GET(combat_music)) return;
  const wwof::lua::Proto main{main_proto};
  if (!main.valid() || main.source().find("PlayerMusic") == std::string::npos) return;
  int changed = 0;
  wwof::lua::ForEach(main_proto, [&](const wwof::lua::Proto& p) {
    const int battle = ConstantIndex(p, "battle"), calm = ConstantIndex(p, "navigation");
    if (battle < 0 || calm < 0 || ConstantIndex(p, "set_mode") < 0) return;
    for (uint32_t i = 0; i < p.sizecode(); ++i) {
      const uint32_t ins = p.instruction(i);
      if ((ins & 0x3f) != kLOADK || wwof::lua::Bx(ins) != uint32_t(battle)) continue;
      p.set_instruction(i, (ins & 0x3fff) | (uint32_t(calm) << 14));
      ++changed;
    }
  });
  if (changed)
    REXLOG_INFO("combat_music: off (fights keep the level's exploration music)");
  else
    REXLOG_WARN("combat_music: PlayerMusic's \"battle\" mode wasn't found; the combat music stays");
}

}  // namespace wwof::combat_music
