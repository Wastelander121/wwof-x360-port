"""List and extract files from the game's bundles (quick.bundle, stream.bundle).

Format (worked out 18 Dec from quick.bundle's first bytes): "BNDL", u32 version (2), u32 size of this header and the file table, u32 0,
then the table as a tree of entries, little-endian:
  0x01 0x01 <name>\\0   a folder; its entries follow, up to 0x03
  0x02 <u64 offset> <u32 size> 0x01 <name>\\0   a file: its bytes at offset in the bundle
  0x03                  end of the current folder

Usage (from the repo folder):
  py tools\\bundle_extract.py wwof-game\\bundles\\quick.bundle                  writes bundle_index_quick.txt
  py tools\\bundle_extract.py wwof-game\\bundles\\quick.bundle Name1 Name2 ...  also extracts every file whose path
                                                                            contains one of the names (any case)
Extracted files go to bundle_out\\<path in the bundle>. Reads only; the bundle isn't changed.
"""
import os
import struct
import sys


def read_table(f):
    magic, version, table_size, _ = struct.unpack("<4sIII", f.read(16))
    if magic != b"BNDL":
        sys.exit("Not a bundle (no BNDL header)")
    data = f.read(table_size - 16)  # the size counts these 16 bytes; offsets are from the start of the file
    files, stack, i = [], [], 0

    def name_at(j):
        end = data.index(b"\0", j)
        return data[j:end].decode("latin-1"), end + 1

    while i < len(data):
        tag = data[i]
        if tag == 1:
            if data[i + 1] != 1:
                raise ValueError(f"unexpected folder entry at table byte {i:#x}")
            name, i = name_at(i + 2)
            stack.append(name)
        elif tag == 2:
            offset, size = struct.unpack_from("<QI", data, i + 1)
            if data[i + 13] != 1:
                raise ValueError(f"unexpected file entry at table byte {i:#x}")
            name, i = name_at(i + 14)
            files.append(("\\".join(stack + [name]), offset, size))
        elif tag == 3:
            if stack:
                stack.pop()
            i += 1
        elif tag == 0:
            i += 1
        else:
            raise ValueError(f"unknown entry {tag:#x} at table byte {i:#x}")
    return version, files


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path, wanted = sys.argv[1], [w.lower() for w in sys.argv[2:]]
    base = os.path.splitext(os.path.basename(path))[0]
    with open(path, "rb") as f:
        version, files = read_table(f)
        with open(f"bundle_index_{base}.txt", "w", encoding="utf-8") as out:
            out.write(f"# {path}: version {version}, {len(files)} files (offset, size, path)\n")
            for name, offset, size in files:
                out.write(f"{offset:010x} {size:9d} {name}\n")
        print(f"{len(files)} files listed in bundle_index_{base}.txt")
        count = 0
        for name, offset, size in files:
            if wanted and any(w in name.lower() for w in wanted):
                dest = os.path.join("bundle_out", *name.split("\\"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                f.seek(offset)
                with open(dest, "wb") as o:
                    o.write(f.read(size))
                count += 1
        if wanted:
            print(f"{count} files extracted to bundle_out")


if __name__ == "__main__":
    main()
