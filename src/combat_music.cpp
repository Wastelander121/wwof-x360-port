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
