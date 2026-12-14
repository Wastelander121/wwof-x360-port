// wwof - "QUIT GAME (HOLD) (B)" under "SELECT (A)" on the title menu: holding B for a second closes the game
// (--menu_quit, on by default). Held, like the 007 port's title-screen quit, so a stray press doesn't quit.
//
// The Xbox 360 game has no way out: the PC build's quit item is still in the menu data (data\menu\menues.xmb, item
// mnm_exit_demo "QUIT$NL;GAME" with platform="WIN32") and so is its code (MainMenuManager:quit_game shows the
// "warning_quit" popup, "Are you sure you want to quit the game?", whose Yes calls Application:quit), but the item is
// filtered out on X360 and the engine's Application:quit is an empty function there.
//
// What this does:
//   - The title menu's prompt panel (db\gui\m\main_menu_node_front.xml) already has a back button under the select
//     button, hidden on the title menu (back is not allowed there). Its script is plain Lua inside the gui file; when
//     the Lua parser (luaY_parser, sub_826B3FD0) is handed that script we append a few lines to it, which:
//       * show the back button on the title menu with the text of
//         mnm_exit_demo on one line plus "(HOLD)" ("QUIT GAME (HOLD)", HOLD untranslated) and the B glyph from the
//         back button's own text;
//       * wrap MainMenuManager:update: on the title menu (no popup, no transition) B ("cancel", get_input_bool) held
//         for a second calls Application:quit; the prompt turns orange while it's held. Only a press made on the
//         title menu counts (B still held from backing out of a submenu doesn't). B pressed there still does
//         nothing else (back isn't allowed), and B works as before everywhere else.
//   - Application:quit (sub_82285700, a bare blr on X360) closes the window like the close button.
// The title menu is the active MenuNode that doesn't allow back and isn't "death_menu" (only first_start_menu,
// start_menu and death_menu don't, in menues.xmb; the title node's _name isn't a string, so the name can't be used),
// or, before any node is active, the node the panel was configured for without back. The gui script's environment
// lacks pcall and Idstring (log 6 Dec 09:00), so an error in the appended Lua would crash the game: it is written not
// to raise any. Diagnostics: Lua print lines starting "wwof:" are logged (hook on the game's print, sub_82425A28),
// and every Lua error's message (hook on luaD_throw, sub_8269D6D0, first 40).
// Found 6 Dec 2026 (menues.xmb parsed, MainMenuManager.luc disassembled: back is main/114, quit_game main/50, the
// platform filter main/33; f_parser sub_826B40B8 picks luaU_undump sub_826AC888 or luaY_parser sub_826B3FD0).

#include "generated/default/wwof_pch.h"

#include "script_dump.h"

#include <cstdint>
#include <algorithm>
#include <cstring>
#include <mutex>
#include <string>

#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/runtime.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>
#include <rex/ui/window.h>
#include <rex/ui/windowed_app_context.h>

REXCVAR_DEFINE_BOOL(menu_quit, true, "UI",
                    "QUIT GAME (HOLD) under SELECT on the title menu: holding B for a second closes the game");

REX_EXTERN(__imp__sub_826B3FD0);
REX_EXTERN(__imp__sub_82425A28);
REX_EXTERN(__imp__sub_8269D6D0);

namespace {

rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }

uint32_t Load32(uint32_t guest) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(guest)); }
void Store32(uint32_t guest, uint32_t v) { *Mem()->TranslateVirtual<uint32_t*>(guest) = __builtin_bswap32(v); }

// Appended to the title menu prompt panel's script (runs in that script's environment, after its own functions).
constexpr const char kScriptTail[] = R"LUA(

-- wwof (src/menu_quit.cpp): QUIT GAME (HOLD) under SELECT on the title menu; holding B for a second quits.
-- print("wwof: ...") lines go to the game's log (the C++ side hooks Lua's print).
local wwof_back_text = nil
local wwof_said = {}
local function wwof_say(key, ...)
	if wwof_said[key] then return end
	wwof_said[key] = true
	print("wwof: menu_quit " .. key, ...)
end
wwof_say("script loaded", MainMenuManager and "MainMenuManager found" or "no MainMenuManager")
-- The gui script's environment (6 Dec log) has rawget, string, math, tostring, Color, Localizer and _G but not pcall
-- or Idstring (nor does its _G): pcall falls back to an unprotected call, so the code below must not raise errors.
local wwof_G = _G
local pcall = pcall or (wwof_G and wwof_G.pcall)
local Idstring = Idstring or (wwof_G and wwof_G.Idstring)
local wwof_has_pcall = pcall ~= nil
pcall = pcall or function(f, ...) return true, f(...) end
local rawget = rawget or function(t, k) return t[k] end
local tostring = tostring or function(v) return v == nil and "nil" or "?" end
-- type isn't in the list above either: tell tables, functions and strings apart by tostring (no __tostring on the
-- menu node names: they log as "table: ...").
local type = type or (wwof_G and wwof_G.type) or function(v)
	if v == nil then return "nil" end
	local s = tostring(v)
	if v == s then return "string" end
	if string and string.sub(s, 1, 6) == "table:" then return "table" end
	if string and (string.sub(s, 1, 9) == "function:" or string.sub(s, 1, 8) == "builtin:") then return "function" end
	return "other"
end
local table = table or (wwof_G and wwof_G.table) or { concat = function(t, sep)
	local s = ""
	for i = 1, #t do s = s .. (i > 1 and sep or "") .. t[i] end
	return s
end }
local wwof_string = string
local wwof_quit_shown = false

local wwof_configured_title = false
-- A node's _name is an Idstring (a table in this build), not a Lua string.
local wwof_title_ids = nil
local function wwof_is_title_name(n)
	if n == "start_menu" or n == "first_start_menu" then return true end
	if Idstring then
		if not wwof_title_ids then
			local ok, a, b = pcall(function() return Idstring("start_menu"), Idstring("first_start_menu") end)
			wwof_title_ids = ok and {a, b} or {}
		end
		if (wwof_title_ids[1] and n == wwof_title_ids[1]) or (wwof_title_ids[2] and n == wwof_title_ids[2]) then
			return true
		end
	end
	if not wwof_has_pcall then return false end  -- n:s() may not exist: only try it where an error is caught
	local ok, s = pcall(function() return n:s() end)
	if ok then return s == "start_menu" or s == "first_start_menu" end
	return false
end
-- The node's name as text, if it has one: a string, or an object with an s method (Diesel's Idstring). nil
-- otherwise. Looked up before calling: pcall here may be the fallback that doesn't catch errors (12 Dec 14:31: "attempt
-- to call method 's' (a nil value)" closed the game).
local function wwof_name_text(n)
	if not type then return nil end
	if type(n) == "string" then return n end
	if type(n) ~= "table" then return nil end
	local s = n.s
	if type(s) ~= "function" then return nil end
	local text = s(n)
	if type(text) == "string" then return text end
	return nil
end

-- Diagnostic (12 Dec: QUIT GAME (HOLD) showed on the death menu, so its name isn't the string "death_menu" either):
-- what each new menu node's name holds, the first 8 nodes.
local wwof_named = {}
local wwof_named_count = 0
local function wwof_log_name(u, n)
	if wwof_named_count >= 8 or wwof_named[u] then return end
	wwof_named[u] = true
	wwof_named_count = wwof_named_count + 1
	local parts = {}
	local each = pairs or (wwof_G and wwof_G.pairs)
	if each and type and type(n) == "table" then
		local count = 0
		for k, v in each(n) do
			count = count + 1
			if count > 8 then break end
			parts[#parts + 1] = tostring(k) .. "=" .. tostring(v)
		end
	end
	local profile = (type and type(n) == "table") and rawget(n, "profile_info") or nil
	wwof_say("menu node name " .. tostring(n) .. " text " .. tostring(wwof_name_text(n)) .. " profile_info [" ..
		tostring(profile) .. "] fields " ..
		(#parts > 0 and table.concat(parts, " ") or "-"))
end

local function wwof_on_title()
	local m = managers and managers.menu
	local u = m and rawget(m, "_active_unit")
	local n = u and rawget(u, "_name")
	if n == nil then return wwof_configured_title end
	if u then wwof_log_name(u, n) end
	local text = wwof_name_text(n)
	if text then return text == "start_menu" or text == "first_start_menu" end
	-- The "name" is the node's parameter table (log 12 Dec 14:36: type, open_callback, main_string_rotation ...). In
	-- data\menu\menues.xmb the two title nodes (first_start_menu, start_menu) have profile_info="true" and the death
	-- menu (also back_allowed="false") hasn't: QUIT showed on the death menu and holding B closed the game there.
	-- 13 Dec: that lost the title's QUIT too (the parameter table hasn't profile_info: the menu takes it out). Of the
	-- three nodes without back, only death_menu sets main_string_rotation (50 in the 14:36 log); every node's table
	-- has the key, empty on the title (log 13 Dec 16:34: "main_string_rotation="), so only a value counts.
	-- profile_info still counts as the title if it's ever there.
	if type and type(n) == "table" then
		local profile = rawget(n, "profile_info")
		if profile == true or profile == "true" then return true end
		local rotation = rawget(n, "main_string_rotation")
		if rotation ~= nil and rotation ~= "" and rotation ~= false and rotation ~= 0 then return false end
	end
	-- The title menu's _name isn't a plain string (log 6 Dec 09:02: "table: ...", while Options' is "options"), so
	-- it's told by its back rule instead: in data\menu\menues.xmb only first_start_menu, start_menu and death_menu
	-- don't allow back, and death_menu (in a level) has a string name.
	local title = wwof_is_title_name(n)
	if not title and n ~= "death_menu" then
		local b = rawget(u, "_back_allowed")
		local allowed = (b ~= false and b ~= "false")
		if u.is_back_allowed then allowed = u:is_back_allowed() and true or false end
		if not allowed then title = true end
	end
	return title
end

local function wwof_quit_text()
	local quit = Localizer:lookup("mnm_exit_demo") or "QUIT GAME"
	if not wwof_string then return "QUIT GAME (HOLD)" end
	quit = wwof_string.gsub(quit, "%$NL;", " ")
	quit = wwof_string.gsub(quit, "%s*\n%s*", " ")
	-- The back text is "BACK <icon>" in the game's language; the icon is a font character that doesn't log or match
	-- %S (6 Dec: "BACK " came out), so keep everything after the first word as it is.
	local back = wwof_back_text or ""
	local space = wwof_string.find(back, " ", 1, true)
	local button = space and wwof_string.sub(back, space) or ""
	return quit .. " (HOLD)" .. button
end

local wwof_set_back_visible = set_back_button_visible
local function wwof_back_visible(value)
	-- On the title menu B never goes back, whatever the game asks for: QUIT there.
	local quit = wwof_on_title() and true or false
	if quit and not wwof_quit_shown then
		wwof_back_text = back_label:text()
		local text = wwof_quit_text()
		set_back_button_text(nil, nil, text)
		wwof_quit_shown = true
	elseif (not quit) and wwof_quit_shown then
		wwof_quit_shown = false
		set_back_button_text(nil, nil, wwof_back_text)
	end
	return quit
end
function set_back_button_visible(o, value)
	local ok, quit = pcall(wwof_back_visible, value)
	if not ok then
		wwof_say("error in set_back_button_visible: " .. tostring(quit))
		quit = false
	end
	return wwof_set_back_visible(o, value or quit)
end

-- configure runs when the panel is made, for the first node (the title menu): show QUIT there at once.
local wwof_configure = configure
local function wwof_after_configure(t)
	local m = managers and managers.menu
	local u = m and rawget(m, "_active_unit")
	wwof_configured_title = t and not t.back_allowed and true or false
	if wwof_configured_title then set_back_button_visible(nil, false) end
end
function configure(t)
	wwof_configure(t)
	-- Our part never stops the menu: an error is reported and skipped.
	local ok, err = pcall(wwof_after_configure, t)
	if not ok then wwof_say("error in configure: " .. tostring(err)) end
end

-- Called every frame while the title menu is up: the title menu is the first node, opened before this panel exists,
-- so set_back_button_visible isn't called for it then and configure hides the back button.
function wwof_sync(o)
	if not wwof_quit_shown or not back_label:visible() then set_back_button_visible(nil, false) end
end

-- Holding progress, 0..1: the prompt goes from white to the game's orange.
function wwof_quit_progress(o, f)
	if not wwof_quit_shown then return end
	local c = Color(1, 1, 1 - 0.45 * f, 1 - 0.8 * f)
	back_label:set_color(c)
end

if MainMenuManager and not rawget(MainMenuManager, "_wwof_update") then
	local update = MainMenuManager.update
	MainMenuManager._wwof_update = update
	local armed, held_for, shown = false, 0, 0
	local function wwof_hold(self, t, dt)
		local held = false
		local title = self._active and self._active_unit and wwof_on_title() and not self:is_showing_popup()
				and not transition_in_progress and not self._fade_to_black
		if title and self._front_panel then self._front_panel:script():wwof_sync() end
		if title and self._controller then
			held = self._controller:get_input_bool("cancel") and true or false
			-- Only a press made on the title menu counts (not B still held from backing out of a submenu).
			if not held then armed = true end
		else
			armed = false
		end
		if held and armed then
			held_for = held_for + (dt or 0)  -- seconds (the game's own update counts 0.2 of them the same way)
			local f = held_for >= 1 and 1 or held_for
			if self._front_panel then self._front_panel:script():wwof_quit_progress(f) end
			shown = f
			if f >= 1 then
				armed = false
				Application:quit()
			end
		else
			held_for = 0
			if shown > 0 and self._front_panel then self._front_panel:script():wwof_quit_progress(0) end
			shown = 0
		end
	end
	MainMenuManager.update = function(self, t, dt, ...)
		local r = update(self, t, dt, ...)
		local ok, err = pcall(wwof_hold, self, t, dt)
		if not ok then wwof_say("error " .. tostring(err)) end
		return r
	end
end
)LUA";

// The prompt panel script: these two only appear together there.
constexpr const char kMarkA[] = "function set_back_button_visible(";
constexpr const char kMarkB[] = "update_profile_panel(";

struct Patched {
  uint32_t original_size = 0;
  uint64_t original_hash = 0;
  uint32_t address = 0, size = 0;
};
std::mutex g_lock;
Patched g_patched;

uint64_t Hash(const char* p, uint32_t n) {
  uint64_t h = 1469598103934665603ull;
  for (uint32_t i = 0; i < n; ++i) h = (h ^ uint8_t(p[i])) * 1099511628211ull;
  return h;
}

bool Contains(const char* p, uint32_t n, const char* mark) {
  const size_t m = std::strlen(mark);
  if (n < m) return false;
  for (uint32_t i = 0; i + m <= n; ++i) {
    if (p[i] == mark[0] && std::memcmp(p + i, mark, m) == 0) return true;
  }
  return false;
}

// ZIO (Lua 5.1, 32-bit guest): size_t n @0, const char* p @4. At luaY_parser's entry luaZ_lookahead has filled it:
// for a script loaded from memory (luaL_loadbuffer's getS) p..p+n is the whole text and the reader has nothing more.
void PatchScript(uint32_t zio) {
  const uint32_t n = Load32(zio), p = Load32(zio + 4);
  if (!n || !p || n > 1u << 20) return;
  const char* text = Mem()->TranslateVirtual<const char*>(p);
  if (!Contains(text, n, kMarkA) || !Contains(text, n, kMarkB)) return;
  const uint64_t hash = Hash(text, n);
  std::lock_guard<std::mutex> guard(g_lock);
  if (!g_patched.address || g_patched.original_size != n || g_patched.original_hash != hash) {
    if (g_patched.address) Mem()->SystemHeapFree(g_patched.address);
    const uint32_t size = n + uint32_t(sizeof(kScriptTail) - 1);
    const uint32_t address = Mem()->SystemHeapAlloc(size);
    if (!address) {
      REXLOG_WARN("menu_quit: no guest memory for the title menu script ({} bytes)", size);
      g_patched = {};
      return;
    }
    char* out = Mem()->TranslateVirtual<char*>(address);
    std::memcpy(out, text, n);
    std::memcpy(out + n, kScriptTail, sizeof(kScriptTail) - 1);
    g_patched = {n, hash, address, size};
    REXLOG_INFO("menu_quit: title menu prompt script ({} bytes) gets QUIT GAME under SELECT", n);
  }
  Store32(zio, g_patched.size);
  Store32(zio + 4, g_patched.address);
}

void RequestQuit() {
  REXLOG_INFO("menu_quit: Application:quit, closing the game");
  auto* runtime = rex::Runtime::instance();
  if (!runtime) return;
  auto* window = runtime->display_window();
  auto* app = runtime->app_context();
  if (window && app) app->CallInUIThread([window] { window->RequestClose(); });
}

}  // namespace

// luaY_parser(lua_State* r3, ZIO* r4, Mbuffer* r5, const char* name r6): compiles a text chunk.
REX_HOOK_RAW(sub_826B3FD0) {
  wwof::script_dump::Dump(ctx.r4.u32, ctx.r6.u32, false);
  if (REXCVAR_GET(menu_quit)) PatchScript(ctx.r4.u32);
  __imp__sub_826B3FD0(ctx, base);
}

// The game's global print (sub_82425A28, set over Lua's own at 0x822A1C4C; it calls tostring on each argument and
// prints nothing on X360): lines starting "wwof:" go to our log, so the Lua above can report what it sees.
// lua_State: top @8, base @12; TValue 8 bytes (value, tt), strings tt 4: TString*, length @12, characters @16.
REX_HOOK_RAW(sub_82425A28) {
  const uint32_t L = ctx.r3.u32;
  const uint32_t top = Load32(L + 8), bottom = Load32(L + 12);
  if (top > bottom && top - bottom <= 16 * 8) {
    std::string line;
    for (uint32_t v = bottom; v < top; v += 8) {
      const uint32_t tt = Load32(v + 4);
      if (!line.empty()) line += ' ';
      if (tt == 4) {
        const uint32_t ts = Load32(v), len = Load32(ts + 12);
        line.append(Mem()->TranslateVirtual<const char*>(ts + 16), std::min<uint32_t>(len, 512));
      } else if (tt == 3) {
        const uint32_t bits = Load32(v);
        float f;
        std::memcpy(&f, &bits, 4);
        line += fmt::format("{}", f);
      } else if (tt == 1) {
        line += Load32(v) ? "true" : "false";
      } else if (tt == 0) {
        line += "nil";
      } else {
        line += fmt::format("<type {}>", tt);
      }
    }
    if (line.rfind("wwof:", 0) == 0) REXLOG_INFO("lua {}", line);
  }
  __imp__sub_82425A28(ctx, base);
}

// luaD_throw(lua_State* r3, int errcode r4): every Lua error passes here with its message on top of the stack (the
// game turns uncaught ones into a C++ exception and crashes). The first 40 are logged, so a crash names its cause.
REX_HOOK_RAW(sub_8269D6D0) {
  static int logged = 0;
  if (logged < 40) {
    const uint32_t L = ctx.r3.u32, top = Load32(L + 8);
    std::string msg = "(no message)";
    if (top >= 8 && Load32(top - 8 + 4) == 4) {
      const uint32_t ts = Load32(top - 8), len = Load32(ts + 12);
      msg.assign(Mem()->TranslateVirtual<const char*>(ts + 16), std::min<uint32_t>(len, 600));
    }
    ++logged;
    REXLOG_WARN("lua error {}: {}", int32_t(ctx.r4.u32), msg);
  }
  __imp__sub_8269D6D0(ctx, base);
}

// Application:quit (bound in the Application class's Lua table, sub_822A7xxx); on X360 it is an empty function.
REX_HOOK_RAW(sub_82285700) {
  if (REXCVAR_GET(menu_quit)) RequestQuit();
}
