import struct
import json
import os
import sys
from typing import Dict, Any


PLACEMENT_FMT = "<II5B B H"
PLACEMENT_SIZE = struct.calcsize(PLACEMENT_FMT)

CURVE_TBL_NUM = 128
PARAM_FMT = "<II" + "I" * (CURVE_TBL_NUM * 4)
PARAM_SIZE = struct.calcsize(PARAM_FMT)


def read_u32(f):
    return struct.unpack("<I", f.read(4))[0]


def parse_envsound(f) -> Dict[str, Any]:
    placement_num = read_u32(f)
    placements = []

    for _ in range(placement_num):
        values = struct.unpack(PLACEMENT_FMT, f.read(PLACEMENT_SIZE))
        placements.append({
            "rom_version": values[0],
            "collisionOffset": values[1],
            "data_index": list(values[2:7]),
            "priority": values[7],
            "pan_type": values[8],
        })

    param_num = read_u32(f)
    params = []

    for _ in range(param_num):
        values = struct.unpack(PARAM_FMT, f.read(PARAM_SIZE))
        params.append({
            "SE": values[0],
            "player_from_type": values[1],
            "volume": list(values[2:130]),
            "pitch": list(values[130:258]),
            "lawpass": list(values[258:386]),
            "highpass": list(values[386:514]),
        })

    return {
        "placement_num": placement_num,
        "placements": placements,
        "param_num": param_num,
        "params": params,
    }


def pack_envsound(root: Dict[str, Any]) -> bytes:
    placements = root.get("placements", [])
    params = root.get("params", [])

    out = struct.pack("<I", len(placements))

    for p in placements:
        out += struct.pack(
            PLACEMENT_FMT,
            int(p.get("rom_version", 0)),
            int(p.get("collisionOffset", 0)),
            *[int(x) for x in p.get("data_index", [0] * 5)],
            int(p.get("priority", 0)),
            int(p.get("pan_type", 0)),
        )

    out += struct.pack("<I", len(params))

    for p in params:
        out += struct.pack(
            PARAM_FMT,
            int(p.get("SE", 0)),
            int(p.get("player_from_type", 0)),
            *[int(x) for x in p.get("volume", [0] * CURVE_TBL_NUM)],
            *[int(x) for x in p.get("pitch", [0] * CURVE_TBL_NUM)],
            *[int(x) for x in p.get("lawpass", [0] * CURVE_TBL_NUM)],
            *[int(x) for x in p.get("highpass", [0] * CURVE_TBL_NUM)],
        )

    return out


def bin_to_json(path: str) -> str:
    with open(path, "rb") as f:
        parsed = parse_envsound(f)

    out = os.path.splitext(path)[0] + ".json"
    json.dump(parsed, open(out, "w", encoding="utf-8"), indent=2)
    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    data = pack_envsound(root)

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
