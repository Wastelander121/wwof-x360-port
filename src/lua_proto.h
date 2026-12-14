// wwof - reading and changing a loaded Lua 5.1 function (Proto) in guest memory (14 Dec).
//
// The game reads a compiled script through a ZIO in blocks of about 8 KB (cheats test 14 Dec 21:01: CheatsManager.luc
// is 40 KB, the hook saw 8012 bytes), so a script's bytes can't all be changed in the buffer before luaU_undump runs:
// only the first block is there. After luaU_undump returns (r3: the main Proto), the whole function tree is in memory
// and is changed there instead. Lua 5.1 Proto, 32-bit big-endian: k (TValue*) @8, code @12, p (Proto**) @16, source
// (TString*) @32, sizek @40, sizecode @44, sizep @52. TValue 8 bytes (value, tt; tt 4 = string). TString: length @12,
// characters @16.
#pragma once

#include <cstdint>
#include <cstring>
#include <string>

#include <rex/system/kernel_state.h>
#include <rex/system/xmemory.h>

namespace wwof::lua {

inline rex::memory::Memory* Mem() { return rex::system::kernel_state()->memory(); }
inline bool Plausible(uint32_t a) { return a >= 0x40000000u && a < 0xC0000000u && (a & 3) == 0; }
inline uint32_t Load32(uint32_t a) { return __builtin_bswap32(*Mem()->TranslateVirtual<const uint32_t*>(a)); }
inline void Store32(uint32_t a, uint32_t v) { *Mem()->TranslateVirtual<uint32_t*>(a) = __builtin_bswap32(v); }

struct Proto {
  uint32_t addr = 0;
  uint32_t code() const { return Load32(addr + 12); }
  uint32_t sizecode() const { return Load32(addr + 44); }
  uint32_t k() const { return Load32(addr + 8); }
  uint32_t sizek() const { return Load32(addr + 40); }
  uint32_t instruction(uint32_t i) const { return Load32(code() + 4 * i); }
  void set_instruction(uint32_t i, uint32_t v) const { Store32(code() + 4 * i, v); }
  // Constant i if it's a string, else "".
  std::string constant(uint32_t i) const {
    if (i >= sizek() || !Plausible(k())) return {};
    const uint32_t tv = k() + 8 * i;
    if (Load32(tv + 4) != 4) return {};
    const uint32_t ts = Load32(tv);
    if (!Plausible(ts)) return {};
    const uint32_t len = Load32(ts + 12);
    if (len > 256) return {};
    return std::string(Mem()->TranslateVirtual<const char*>(ts + 16), len);
  }
  std::string source() const {
    const uint32_t ts = Load32(addr + 32);
    if (!Plausible(ts)) return {};
    const uint32_t len = Load32(ts + 12);
    if (len > 512) return {};
    return std::string(Mem()->TranslateVirtual<const char*>(ts + 16), len);
  }
  bool valid() const {
    return Plausible(addr) && Plausible(code()) && sizecode() > 0 && sizecode() < 200000 && sizek() < 100000;
  }
};

// f(proto) for the function and every function inside it.
template <typename F>
void ForEach(uint32_t addr, F&& f, int depth = 0) {
  Proto p{addr};
  if (depth > 32 || !p.valid()) return;
  f(p);
  const uint32_t ps = Load32(addr + 16), n = Load32(addr + 52);
  if (!Plausible(ps) || n > 10000) return;
  for (uint32_t i = 0; i < n; ++i) ForEach(Load32(ps + 4 * i), f, depth + 1);
}

// Lua 5.1 instruction fields.
inline uint32_t Op(uint32_t i) { return i & 0x3f; }
inline uint32_t Bx(uint32_t i) { return i >> 14; }
inline uint32_t C(uint32_t i) { return (i >> 14) & 0x1ff; }
inline uint32_t B(uint32_t i) { return i >> 23; }

}  // namespace wwof::lua
