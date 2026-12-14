// wwof - script dump (diagnostic, 14 Dec): --dump_scripts=<text> saves every Lua chunk the game loads that has <text>
// in it (case-insensitive; compiled .luc through luaU_undump, text through luaY_parser) to script_dump\ beside
// wwof.exe, once each. Most of the game's scripts are in bundles\quick.bundle, which isn't unpacked; this gets the
// ones a feature needs while the game runs (first: the cheat codes' manager, "cheat"). Empty (default): off.
#include "generated/default/wwof_pch.h"

#include "script_dump.h"

#include <algorithm>
#include <cctype>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <mutex>
#include <set>
#include <string>

#include <rex/cvar.h>
#include <rex/logging.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

REXCVAR_DEFINE_STRING(dump_scripts, "", "Debug",
                      "Save each Lua script the game loads that contains this text (any case) to script_dump\\ beside "
                      "wwof.exe; empty: off");

namespace wwof::script_dump {

namespace {

std::mutex g_mutex;
std::set<std::string> g_saved;
int g_count = 0;

rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }
uint32_t Load32(uint32_t guest) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(guest)); }

std::string Lower(std::string s) {
  std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return char(std::tolower(c)); });
  return s;
}

// The chunk's name (r6, a C string such as "@data/lib/managers/CheatManager.lua"), made safe for a file name.
std::string NameOf(uint32_t name_ptr, int index) {
  std::string name;
  if (name_ptr >= 0x40000000u && name_ptr < 0xA0000000u) {
    const char* s = Mem()->TranslateVirtual<const char*>(name_ptr);
    for (int i = 0; i < 200 && s[i]; ++i) name += s[i];
  }
  std::string safe;
  for (char c : name) safe += (std::isalnum(static_cast<unsigned char>(c)) || c == '.' || c == '_' || c == '-') ? c : '_';
  while (!safe.empty() && safe.front() == '_') safe.erase(safe.begin());
  return safe.empty() ? "chunk_" + std::to_string(index) : safe;
}

}  // namespace

void Dump(uint32_t zio, uint32_t name_ptr, bool binary) {
  const std::string wanted = REXCVAR_GET(dump_scripts);
  if (wanted.empty()) return;
  const uint32_t n = Load32(zio), p = Load32(zio + 4);
  if (!n || !p || n > 8u << 20) return;
  const auto* data = Mem()->TranslateVirtual<const char*>(p);
  const std::string bytes(data, n);
  if (Lower(bytes).find(Lower(wanted)) == std::string::npos) return;
  std::lock_guard lock(g_mutex);
  std::string name = NameOf(name_ptr, g_count);
  if (name.size() < 4 || (name.substr(name.size() - 4) != ".lua" && name.substr(name.size() - 4) != ".luc"))
    name += binary ? ".luc" : ".lua";
  const std::string key = name + "#" + std::to_string(n);
  if (!g_saved.insert(key).second) return;
  ++g_count;
  std::error_code ec;
  std::filesystem::create_directories("script_dump", ec);
  const auto path = std::filesystem::path("script_dump") / name;
  std::ofstream out(path, std::ios::binary);
  out.write(bytes.data(), std::streamsize(bytes.size()));
  REXLOG_INFO("script dump: {} ({} bytes, {}) has \"{}\": saved to {}", name, n, binary ? "compiled" : "text", wanted,
              std::filesystem::absolute(path).string());
}

}  // namespace wwof::script_dump
