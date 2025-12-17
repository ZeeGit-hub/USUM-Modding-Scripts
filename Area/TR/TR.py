import struct
import json
import sys
import os
from typing import List, Dict, Any


HEADER_FMT = "<IIIII"               
BLOCK_DATA_FMT = "<HHHHi"           
BLOCK_DATA_SIZE = struct.calcsize(BLOCK_DATA_FMT)

REPLACE_DATA_FMT = "<HHHHHH"
REPLACE_DATA_SIZE = struct.calcsize(REPLACE_DATA_FMT)

FULL_HEADER_SIZE = struct.calcsize(HEADER_FMT) + BLOCK_DATA_SIZE


def parse_block_data(data: bytes, offset: int) -> Dict[str, Any]:
    hi, mid, lo, pad, replace = struct.unpack_from(BLOCK_DATA_FMT, data, offset)
    return {
        "highModelDataId": hi,
        "middleModelDataId": mid,
        "lowModelDataId": lo,
        "pad": pad,
        "replaceWork": replace
    }


def pack_block_data(d: Dict[str, Any]) -> bytes:
    return struct.pack(
        BLOCK_DATA_FMT,
        int(d.get("highModelDataId", 0)),
        int(d.get("middleModelDataId", 0)),
        int(d.get("lowModelDataId", 0)),
        int(d.get("pad", 0)),
        int(d.get("replaceWork", 0)),
    )


def parse_replace_data(data: bytes, offset: int) -> Dict[str, Any]:
    (x, z, repno,
     hi, mid, lo) = struct.unpack_from(REPLACE_DATA_FMT, data, offset)
    return {
        "x": x,
        "z": z,
        "replaceNo": repno,
        "highModelDataId": hi,
        "middleModelDataId": mid,
        "lowModelDataId": lo
    }


def pack_replace_data(d: Dict[str, Any]) -> bytes:
    return struct.pack(
        REPLACE_DATA_FMT,
        int(d.get("x", 0)),
        int(d.get("z", 0)),
        int(d.get("replaceNo", 0)),
        int(d.get("highModelDataId", 0)),
        int(d.get("middleModelDataId", 0)),
        int(d.get("lowModelDataId", 0)),
    )

def parse_terrain_file(path: str) -> Dict[str, Any]:
    data = open(path, "rb").read()

    if len(data) < FULL_HEADER_SIZE:
        raise ValueError("File too small to contain BIN_DATA_HEADER")

    (bx, bz, block_size, terrain_mode, replace_count) = struct.unpack_from(
        HEADER_FMT, data, 0
    )

    header_block = parse_block_data(data, struct.calcsize(HEADER_FMT))

    total_blocks = bx * bz
    blocks_offset = FULL_HEADER_SIZE

    blocks = []
    max_blocks_possible = (len(data) - blocks_offset) // BLOCK_DATA_SIZE
    blocks_to_read = min(total_blocks, max_blocks_possible)

    for i in range(blocks_to_read):
        off = blocks_offset + i * BLOCK_DATA_SIZE
        blocks.append(parse_block_data(data, off))

    replace = []
    replace_offset = blocks_offset + blocks_to_read * BLOCK_DATA_SIZE
    max_replace_possible = (len(data) - replace_offset) // REPLACE_DATA_SIZE
    replace_to_read = min(replace_count, max_replace_possible)

    for i in range(replace_to_read):
        off = replace_offset + i * REPLACE_DATA_SIZE
        replace.append(parse_replace_data(data, off))

    return {
        "blockNumOfXAxis": bx,
        "blockNumOfZAxis": bz,
        "blockSize": block_size,
        "terrainMode": terrain_mode,
        "replaceDataNum": replace_count,

        "defaultBlock": header_block,
        "blocks": blocks,
        "replaceData": replace
    }

def pack_terrain_file(parsed: Dict[str, Any]) -> bytes:
    bx = int(parsed["blockNumOfXAxis"])
    bz = int(parsed["blockNumOfZAxis"])
    block_size = int(parsed["blockSize"])
    terrain_mode = int(parsed["terrainMode"])
    replace_count = int(parsed["replaceDataNum"])

    default_block = pack_block_data(parsed["defaultBlock"])
    blocks = parsed.get("blocks", [])
    replace_list = parsed.get("replaceData", [])

    # build header
    header = struct.pack(
        HEADER_FMT,
        bx, bz, block_size, terrain_mode, replace_count
    ) + default_block

    block_bytes = b"".join(pack_block_data(b) for b in blocks)

    replace_bytes = b"".join(pack_replace_data(r) for r in replace_list)

    return header + block_bytes + replace_bytes

def write_json(obj: Dict[str, Any], out_path: str):
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


def bin_to_json_auto(path: str) -> str:
    base, ext = os.path.splitext(path)
    parsed = parse_terrain_file(path)
    out_path = base + ".json"
    write_json(parsed, out_path)
    return out_path


def json_to_bin_auto(path: str) -> str:
    base, ext = os.path.splitext(path)
    parsed = json.load(open(path, "r", encoding="utf-8"))
    out = pack_terrain_file(parsed)
    out_path = base + ".bin"
    open(out_path, "wb").write(out)
    return out_path


def usage():
    print("Usage:")
    print("  Drag a .bin onto this script -> produces .json")
    print("  Drag a .json onto this script -> produces .bin")
    print("  Or run: script.py input_file")


def main():
    if len(sys.argv) < 2:
        usage()
        return
    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return
    ext = os.path.splitext(path)[1].lower()
    try:
        if ext == ".bin":
            out = bin_to_json_auto(path)
            print(f"Wrote JSON -> {out}")
        elif ext == ".json":
            out = json_to_bin_auto(path)
            print(f"Wrote binary -> {out}")
        else:
            # try json first, else bin
            try:
                json.load(open(path, "r", encoding="utf-8"))
                out = json_to_bin_auto(path)
                print(f"Wrote binary -> {out}")
            except Exception:
                out = bin_to_json_auto(path)
                print(f"Wrote JSON -> {out}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
