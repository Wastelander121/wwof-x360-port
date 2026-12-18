// wwof - ReXGlue Recompiled Project
//
// Customize the app by overriding virtual hooks from rex::ReXApp. Based on the Blood Stone port's bloodstone_app.h (3 Dec 2026).

#pragma once

#include <cstdlib>
#include <memory>

#include <rex/rex_app.h>

#include <rex/cvar.h>
#include <rex/perf/counter.h>
#include <rex/system/gpu_plugin.h>
#include <rex/ui/overlay/achievement_notification.h>

#include "crash_win.h"
#include "audio_options.h"
#include "discord_presence.h"
#include "player_character.h"

REXCVAR_DEFINE_BOOL(achievement_popups, true, "UI", "Show the achievement unlocked popup");

// Read by the native renderer (native-plugin/patches/0006-fps-counter.patch), which draws the counter into the
// picture itself, so it shows in fullscreen.
REXCVAR_DEFINE_BOOL(show_fps, false, "UI", "Show a small frame rate counter in the corner (native renderer)");
REXCVAR_DEFINE_BOOL(show_fps_detail, false, "UI",
                    "With show_fps: also frame time, GPU, CPU and memory (native renderer)");
REXCVAR_DEFINE_DOUBLE(brightness, 1.0, "GPU", "Picture brightness, native renderer (1 = the game's)")
    .range(0.5, 2.0);

// The SDK builds Tracy in (on demand) for RelWithDebInfo but never starts it; --tracy starts it at setup.
REXCVAR_DEFINE_BOOL(tracy, false, "Debug", "Start the Tracy profiler so a Tracy 0.13.1 viewer can connect");

namespace wwof {
// The log's first lines: the release, the build time and the launch options (version_log.cpp).
void LogVersion();
}  // namespace wwof

namespace wwof::kbm_binds {
// Wanted's keyboard and mouse binds for the SDK's keyboard/mouse pad, where still at the SDK default (kbm_binds.cpp).
void SetDefaults();
}  // namespace wwof::kbm_binds

namespace wwof::keyboard_prompts {
// prompts/keyboard.txt from prompts/keyboard_layout.txt and the key binds (keyboard_prompts.cpp).
void Write();
}  // namespace wwof::keyboard_prompts

namespace wwof::achievements {
// <user data>/achievements/<title id>-list.json and the icons, for a launcher's Achievements tab
// (achievement_list.cpp).
void ExportList(rex::Runtime* runtime);
}  // namespace wwof::achievements

class WwofApp : public rex::ReXApp {
 public:
  using rex::ReXApp::ReXApp;

  static std::unique_ptr<rex::ui::WindowedApp> Create(
      rex::ui::WindowedAppContext& ctx) {
    return std::unique_ptr<WwofApp>(new WwofApp(ctx, "wwof",
        PPCImageConfig));
  }

  void OnPostInitLogging() override {
    wwof::crash::Install();
    wwof::LogVersion();
  }

  void OnPostSetup() override {
    wwof::achievements::ExportList(runtime());
    wwof::discord::Start();  // the act on the player's Discord profile (src/discord_presence.cpp)
    wwof::player_character::Install();  // Arana / Cathy's model in player_spider's unit (src/player_character.cpp)
  }

  std::unique_ptr<rex::ui::AchievementNotificationDialog> CreateAchievementNotificationDialog()
      override {
    // None with the native renderer: it draws the popup itself (native-plugin patches), so with the runtime's own
    // as well two would show (QoS, 21 Nov).
    if (!REXCVAR_GET(achievement_popups) || native_renderer_) {
      return nullptr;
    }
    return rex::ReXApp::CreateAchievementNotificationDialog();
  }

  // The SDK leaves --gpu_plugin empty, and with no GPU plugin the game runs with a black window. Default to the
  // native renderer: the SDK is built without its Xenos plugin (tools/sdk-patches/0035), so xenos / xenos-vulkan
  // work only with an SDK built with REXGLUE_BUILD_XENOS on.
  void OnPreSetup(rex::RuntimeConfig& config) override {
    wwof::kbm_binds::SetDefaults();  // keyboard/mouse binds (src/kbm_binds.cpp)
    wwof::keyboard_prompts::Write();  // keyboard prompts from those binds (src/keyboard_prompts.cpp)
    wwof::audio::Setup();  // speaker setup and dialogue boost, before the sound device opens (src/audio_options.cpp)
    if (REXCVAR_GET(tracy)) rex::perf::Profiler::Startup();
    if (config.gpu_plugin.empty()) {
      config.gpu_plugin = "native";
    }
    if (config.gpu_plugin == "xenos-vulkan") {
      config.graphics = rex::system::LoadGpuPlugin("xenos", "vulkan");
    }
    native_renderer_ = config.gpu_plugin == "native";
    // Nested draws (native patch 0001) were needed for QoS's menus and text. Left on for a first look; a value
    // already set in the environment is kept, so BOTS_GFX_NESTED_DRAWS=0 compares without it.
    if (native_renderer_ && !std::getenv("BOTS_GFX_NESTED_DRAWS")) {
#ifdef _WIN32
      _putenv_s("BOTS_GFX_NESTED_DRAWS", "1");
#else
      setenv("BOTS_GFX_NESTED_DRAWS", "1", 0);
#endif
    }
  }

  // Alt-tab mutes when --background_mute is on (src/audio_options.cpp).
  void OnWindowFocusChanged(bool focused) override { wwof::audio::FocusChanged(focused); }

 private:
  bool native_renderer_ = false;

 public:
  // Other hooks available:
  // void OnLoadXexImage(std::string& xex_image) override {}
  // void OnPostLoadXexImage() override {}
  // void OnCreateDialogs(rex::ui::ImGuiDrawer* drawer) override {}
  // void OnShutdown() override {}
  // void OnConfigurePaths(rex::PathConfig& paths) override {}
};
