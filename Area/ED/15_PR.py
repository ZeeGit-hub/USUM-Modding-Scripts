import struct
import json
import os
import sys
from typing import Dict, Any


PUSHROCK_FMT = (
    "<"
    "I"      # charaID
    "3f"     # position
    "f"      # rot_y
    "I"      # xnum
    "I"      # znum
    "I"      # width
    "I"      # rock_num
    "I"      # hole_num
    "I"      # rock_data_offset
    "I"      # hole_data_offset
    "I"      # point_data_offset
)

PUSHROCK_SIZE = struct.calcsize(PUSHROCK_FMT)


def read_u32(f):
    return struct.unpack("<I", f.read(4))[0]


def parse_pushrock_table(f) -> Dict[str, Any]:
    num = read_u32(f)
    entries = []

    for _ in range(num):
        values = struct.unpack(PUSHROCK_FMT, f.read(PUSHROCK_SIZE))
        entries.append({
            "charaID": values[0],
            "position": list(values[1:4]),
            "rot_y": values[4],
            "xnum": values[5],
            "znum": values[6],
            "width": values[7],
            "rock_num": values[8],
            "hole_num": values[9],
            "rock_data_offset": values[10],
            "hole_data_offset": values[11],
            "point_data_offset": values[12],
        })

    return {
        "num": num,
        "entries": entries,
    }


def pack_pushrock_table(root: Dict[str, Any]) -> bytes:
    entries = root.get("entries", [])
    out = struct.pack("<I", len(entries))

    for e in entries:
        out += struct.pack(
            PUSHROCK_FMT,
            int(e.get("charaID", 0)),
            *map(float, e.get("position", [0, 0, 0])),
            float(e.get("rot_y", 0.0)),
            int(e.get("xnum", 0)),
            int(e.get("znum", 0)),
            int(e.get("width", 0)),
            int(e.get("rock_num", 0)),
            int(e.get("hole_num", 0)),
            int(e.get("rock_data_offset", 0)),
            int(e.get("hole_data_offset", 0)),
            int(e.get("point_data_offset", 0)),
        )

    return out


def bin_to_json(path: str) -> str:
    with open(path, "rb") as f:
        parsed = parse_pushrock_table(f)

    out = os.path.splitext(path)[0] + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2)

    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    data = pack_pushrock_table(root)

    out = os.path.splitext(path)[0] + ".bin"
    open(out, "wb").write(data)
    return out


def main():
    if len(sys.argv) < 2:
        print("Usage: drag .bin or .json onto this script")
        return

    path = sys.argv[1]
    if not os.path.exists(path):
        print(f"File not found: {path}")
        return

    try:
        if path.endswith(".bin"):
            out = bin_to_json(path)
            print(f"Wrote JSON -> {out}")
        elif path.endswith(".json"):
            out = json_to_bin(path)
            print(f"Wrote BIN -> {out}")
        else:
            raise ValueError("Unknown file type")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
