import struct
import json
import os
import sys
from typing import List, Dict, Any

def read_u32(data, off): return struct.unpack_from("<I", data, off)[0]
def read_u16(data, off): return struct.unpack_from("<H", data, off)[0]
def read_s16(data, off): return struct.unpack_from("<h", data, off)[0]
def read_f32(data, off): return struct.unpack_from("<f", data, off)[0]

def parse_path_core(data: bytes, offset: int) -> Dict[str, Any]:
    num = read_u16(data, offset)
    curve   = read_s16(data, offset + 2)
    loop    = read_s16(data, offset + 4)
    landing = read_s16(data, offset + 6)

    pos_off = offset + 8
    positions = []
    for i in range(num):
        x = read_f32(data, pos_off + i * 12 + 0)
        y = read_f32(data, pos_off + i * 12 + 4)
        z = read_f32(data, pos_off + i * 12 + 8)
        positions.append([x, y, z])

    size = 8 + num * 12

    return {
        "num": num,
        "curve": bool(curve),
        "loop": bool(loop),
        "landing": bool(landing),
        "positions": positions,
        "_size": size, 
    }

def parse_npc_table(data: bytes, offset: int) -> Dict[str, Any]:
    num = read_u32(data, offset)
    entries = []
    base = offset + 4

    for i in range(num):
        off = base + i * 32
        entries.append({
            "model_id":    read_u32(data, off + 0),
            "appearance":  read_u32(data, off + 4),
            "walk_id":     read_u32(data, off + 8),
            "emote_id":    read_u32(data, off + 12),
            "script_id":   read_u32(data, off + 16),
            "romVersion":  read_u32(data, off + 20),
            "weatherBit":  read_u32(data, off + 24),
            "timezoneBit": read_u32(data, off + 28),
        })

    return {
        "num": num,
        "entries": entries,
        "_size": 4 + num * 32,
    }

def bin_to_json(path: str) -> str:
    data = open(path, "rb").read()
    num = read_u32(data, 0)

    entries = []
    base = 4

    for i in range(num):
        off = base + i * 24
        entry = {
            "types":         read_u32(data, off + 0),
            "coolTime":      read_f32(data, off + 8),
            "flagwork":      read_u32(data, off + 16),
            "flagwork_num":  read_u32(data, off + 20),
        }

        pathOffset = read_u32(data, off + 4)
        npcOffset  = read_u32(data, off + 12)

        entry["path"] = parse_path_core(data, pathOffset)
        entry["npcTable"] = parse_npc_table(data, npcOffset)

        # cleanup internals
        entry["path"].pop("_size")
        entry["npcTable"].pop("_size")

        entries.append(entry)

    out = os.path.splitext(path)[0] + ".json"
    json.dump(
        {"num": num, "entries": entries},
        open(out, "w", encoding="utf-8"),
        indent=2
    )
    return out

def build_path_core(path: Dict[str, Any]) -> bytes:
    num = len(path["positions"])
    blob = struct.pack(
        "<Hhhh",
        num,
        int(path["curve"]),
        int(path["loop"]),
        int(path["landing"]),
    )
    for x, y, z in path["positions"]:
        blob += struct.pack("<fff", x, y, z)
    return blob

def build_npc_table(table: Dict[str, Any]) -> bytes:
    blob = struct.pack("<I", len(table["entries"]))
    for e in table["entries"]:
        blob += struct.pack(
            "<IIIIIIII",
            e["model_id"],
            e["appearance"],
            e["walk_id"],
            e["emote_id"],
            e["script_id"],
            e["romVersion"],
            e["weatherBit"],
            e["timezoneBit"],
        )
    return blob

def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    entries = root["entries"]

    header = struct.pack("<I", len(entries))
    table = b""
    blobs = b""

    entry_size = 24
    data_offset = 4 + len(entries) * entry_size

    for e in entries:
        path_blob = build_path_core(e["path"])
        npc_blob  = build_npc_table(e["npcTable"])

        path_off = data_offset
        data_offset += len(path_blob)

        npc_off = data_offset
        data_offset += len(npc_blob)

        table += struct.pack(
            "<II f I I I",
            e["types"],
            path_off,
            float(e["coolTime"]),
            npc_off,
            e["flagwork"],
            e["flagwork_num"],
        )

        blobs += path_blob + npc_blob

    out = os.path.splitext(path)[0] + ".bin"
    open(out, "wb").write(header + table + blobs)
    return out

def main():
    if len(sys.argv) < 2:
        print("Usage: drag .bin or .json onto this script")
        return

    path = sys.argv[1]
    if path.endswith(".bin"):
        print("Wrote:", bin_to_json(path))
    elif path.endswith(".json"):
        print("Wrote:", json_to_bin(path))
    else:
        print("Unknown file type")

if __name__ == "__main__":
    main()
