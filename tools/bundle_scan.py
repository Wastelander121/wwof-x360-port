"""List what's inside the game's bundles (quick.bundle, stream.bundle) without unpacking them.

Writes, next to this script's working folder:
  bundle_scan_<bundle>.txt   the first 512 bytes in hex, then every path-like name with its offset
  bundle_scan_hits.txt       4 KB around each mention of a character skin name (Sloan, Khaty, Spider...)

Usage (from the repo folder):  py tools\\bundle_scan.py wwof-game\\bundles
Research tool for the unused character skins (18 Dec); reads only, changes nothing.
"""
import os
import re
import sys

CHUNK = 64 << 20
OVERLAP = 4096
NAME = re.compile(rb"[A-Za-z0-9_\-\\/\.]{6,200}")
PATHY = re.compile(rb"[\\/]|\.(unit|xml|diesel|dds|blb|luc|xmb|object|model|material_config|bnk|seq)$", re.I)
SKINS = re.compile(rb"khaty|sloan|spider|player_[a-z]|caroline|janice|beings_", re.I)


def scan(path, out_dir, hits):
    base = os.path.splitext(os.path.basename(path))[0]
    size = os.path.getsize(path)
    seen_hits = set()
    with open(path, "rb") as f, open(os.path.join(out_dir, f"bundle_scan_{base}.txt"), "w", encoding="ascii",
                                     errors="replace") as out:
        head = f.read(512)
        out.write(f"# {path} {size} bytes\n")
        for i in range(0, len(head), 32):
            out.write(f"{i:08x} {head[i:i + 32].hex(' ')}\n")
        pos = 0
        while pos < size:
            f.seek(pos)
            data = f.read(CHUNK + OVERLAP)
            if not data:
                break
            for m in NAME.finditer(data):
                if m.start() >= CHUNK and pos + CHUNK < size:
                    break  # the overlap is scanned again with the next chunk
                s = m.group()
                if PATHY.search(s) or SKINS.search(s):
                    out.write(f"{pos + m.start():010x} {s.decode('ascii')}\n")
                if SKINS.search(s):
                    at = pos + m.start()
                    key = (at // 2048)
                    if key not in seen_hits and len(seen_hits) < 3000:
                        seen_hits.add(key)
                        lo = max(0, m.start() - 1024)
                        ctx = data[lo:m.start() + 3072]
                        text = re.sub(rb"[^\x20-\x7e\n\t]", b".", ctx).decode("ascii")
                        hits.write(f"\n===== {base} @ {at:010x}: {s.decode('ascii')}\n{text}\n")
            pos += CHUNK
            print(f"{base}: {min(pos, size) * 100 // size}%", end="\r", flush=True)
        print()


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join("wwof-game", "bundles")
    bundles = [os.path.join(folder, n) for n in sorted(os.listdir(folder)) if n.endswith(".bundle")]
    if not bundles:
        sys.exit(f"No .bundle files in {folder}")
    out_dir = os.getcwd()
    with open(os.path.join(out_dir, "bundle_scan_hits.txt"), "w", encoding="ascii", errors="replace") as hits:
        for b in bundles:
            scan(b, out_dir, hits)
    print("Wrote bundle_scan_*.txt in", out_dir)


if __name__ == "__main__":
    main()
