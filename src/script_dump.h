// wwof - script dump (src/script_dump.cpp).
#pragma once

#include <cstdint>

namespace wwof::script_dump {

// From the Lua loaders' hooks (skip_intro.cpp: luaU_undump, menu_quit.cpp: luaY_parser): zio = the ZIO (n @0, p @4),
// name_ptr = the chunk's name (r6).
void Dump(uint32_t zio, uint32_t name_ptr, bool binary);

}  // namespace wwof::script_dump
