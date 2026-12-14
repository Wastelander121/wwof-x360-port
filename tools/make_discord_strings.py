"""Writes src/discord_strings.h: Wanted's rich presence texts in each language, for Discord (src/discord_presence.cpp).

    python tools/make_discord_strings.py DEFAULT_IMG OUT.h

DEFAULT_IMG is the decrypted default.xex image (the international disc's holds all five languages). The presence
modes and context values come from the title's XLAST (inside the XDBF's XSRC block, gzip'd UTF-16 XML); their strings
from the XDBF string tables (one per language). From the 007 port's tool (13 Dec).

Wanted's XLAST (read 14 Dec): presence modes (X_CONTEXT_PRESENCE) 0 Idle, 1 Main menu, 2 Paused game, 3 Single player,
4 Single player act ("{c2} {c1}"); context 1 CURRENT_ACT (0-8 Acts 1-9, 9-11 Tutorials A-C), context 2 CURRENT_MODE
(0 Normal mode, 1 Tutorial, 2 Time Attack, 3 Close Combat, 4 Headshot)."""
import re
import struct
import sys
import zlib

LANGS = [(1, "English"), (3, "German"), (4, "French"), (5, "Spanish"), (6, "Italian")]


def xdbf(img):
    x = img[img.find(b"XDBF"):]
    count, used, free = struct.unpack(">III", x[8:20])
    entries, off = {}, 24
    for _ in range(used):
        sec, eid, o, size = struct.unpack(">HQII", x[off:off + 18])
        off += 18
        entries[(sec, eid)] = (o, size)
    base = 24 + count * 18 + free * 8

    def block(sec, eid):
        if isinstance(eid, bytes):
            eid = int.from_bytes(eid.rjust(8, b"\0"), "big")
        o, size = entries[(sec, eid)]
        return x[base + o:base + o + size]
    return block


def strings(table):
    n = struct.unpack(">H", table[12:14])[0]
    out, p = {}, 14
    for _ in range(n):
        sid, length = struct.unpack(">HH", table[p:p + 4])
        out[sid] = table[p + 4:p + 4 + length].decode("utf-8")
        p += 4 + length
    return out


def main(img_path, out_path):
    block = xdbf(open(img_path, "rb").read())
    src = block(1, b"XSRC")
    xml = zlib.decompressobj(31).decompress(src[src.find(b"\x1f\x8b"):]).decode("utf-16")
    modes = {int(v): int(s) for s, v in re.findall(r'<PresenceMode[^>]*stringId="(\d+)" contextValue="(\d+)"', xml)}
    contexts = {}
    for cid, body in re.findall(r'<Context [^>]*id="0x([0-9A-Fa-f]+)"[^>]*>(.*?)</Context>', xml, re.S):
        contexts[int(cid, 16)] = {int(v): int(s) for v, s in re.findall(r'value="(\d+)" stringId="(\d+)"', body)}
    tables = {lang: strings(block(3, lang)) for lang, _ in LANGS}

    def c_str(text):
        text = " ".join(text.split())  # one line (the act names end in a line break)
        return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'

    def array(name, ids):
        lines = [f"// {name}: by value; each entry the text in English, German, French, Spanish, Italian."]
        lines.append(f"inline constexpr Text {name}[] = {{")
        for value in range(max(ids) + 1):
            sid = ids.get(value)
            texts = [tables[lang].get(sid, tables[1].get(sid, "")) if sid is not None else "" for lang, _ in LANGS]
            lines.append("    {" + ", ".join(c_str(t) for t in texts) + "},")
        lines.append("};")
        return "\n".join(lines)

    out = ["// Made by tools/make_discord_strings.py from the game's XLAST and string tables: don't edit by hand.",
           "#pragma once", "", "namespace wwof::discord {", "",
           "using Text = const char* const[5];  // English, German, French, Spanish, Italian", "",
           array("kPresenceModes", modes), "",
           array("kActs", contexts[0x1]), "",  # context 1: the act (or tutorial)
           array("kModes", contexts[0x2]), "",  # context 2: the game mode
           "}  // namespace wwof::discord", ""]
    open(out_path, "w", encoding="utf-8", newline="\n").write("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
