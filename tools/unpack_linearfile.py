"""Unpack a Diesel LinearFile pair (wwof-game\\LinearFile\\*.des + *.fcl.segs; 14 Dec: each level's holds the scripts,
settings and strings that level loads, so most of what quick.bundle has is reachable here, CheatsManager.luc,
CoreDOFManager.luc and the HUD scripts among them) (NAME.des + NAME.fcl.segs) into a folder (little-endian). .des: file count, then
per file: name length, name, NUL, size, offset in the uncompressed stream. .segs: block count, block size
(0x10000), then (offset, size) per zlib block; the blocks inflate, in order, to the stream.
    python unlf.py NAME.des NAME.fcl.segs OUTDIR [substring]"""
import struct, sys, zlib, os
des, segs, out = sys.argv[1:4]
want = sys.argv[4].lower() if len(sys.argv) > 4 else None
d = open(des, "rb").read()
n = struct.unpack("<I", d[:4])[0]; p = 4; files = []
for _ in range(n):
    ln = struct.unpack("<I", d[p:p + 4])[0]; p += 4
    name = d[p:p + ln].decode("latin-1"); p += ln + 1  # the name, then its NUL
    size, off = struct.unpack("<II", d[p:p + 8]); p += 8
    files.append((name, size, off))
s = open(segs, "rb").read()
count, block = struct.unpack("<II", s[:8])
blocks = [struct.unpack("<II", s[8 + 8 * i:16 + 8 * i]) for i in range(count)]
cache = {}
def stream(a, b):
    out = bytearray()
    for i in range(a // block, (b - 1) // block + 1):
        if i not in cache:
            o, z = blocks[i]; raw = s[o:o + z]
            try: cache[i] = zlib.decompress(raw)
            except zlib.error: cache[i] = zlib.decompress(raw, -15)
        out += cache[i]
    start = a - (a // block) * block
    return bytes(out[start:start + (b - a)])
done = 0
for name, size, off in files:
    if want and want not in name.lower(): continue
    path = os.path.join(out, name.replace("\\", "/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(stream(off, off + size)); done += 1
print(f"{done} of {n} files")
