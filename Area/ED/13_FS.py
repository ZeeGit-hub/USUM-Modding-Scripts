import struct
import json
import os
import sys
from typing import Dict, Any, List


POKEFINDER_FMT = (
    "<"
    "I"      # type
    "3f"     # position
    "4f"     # quaternion
    "I"      # flagwork
    "I"      # flagwork_num
    "I"      # spotID
    "i"      # subjectID (s32)
    "I"      # base_score
    "H"      # place_type
    "H"      # start_focus
    "3f"     # cam_pos
    "4f"     # cam_qua
    "f"      # cam_lim_x_min
    "f"      # cam_lim_x_max
    "f"      # cam_lim_y_min
    "f"      # cam_lim_y_max
    "I"      # collisionOffset
    "I"      # moveAOffset
    "I"      # moveBOffset
    "I"      # waitOffset
    "I"      # onewayOffset
)

POKEFINDER_SIZE = struct.calcsize(POKEFINDER_FMT)

def read_u32(f):
    return struct.unpack("<I", f.read(4))[0]

def parse_pokefinder_table(f) -> Dict[str, Any]:
    num = read_u32(f)
    entries = []

    for _ in range(num):
        values = struct.unpack(POKEFINDER_FMT, f.read(POKEFINDER_SIZE))
        entries.append({
            "type": values[0],
            "position": list(values[1:4]),
            "quaternion": list(values[4:8]),
            "flagwork": values[8],
            "flagwork_num": values[9],
            "spotID": values[10],
            "subjectID": values[11],
            "base_score": values[12],
            "place_type": values[13],
            "start_focus": values[14],
            "cam_pos": list(values[15:18]),
            "cam_qua": list(values[18:22]),
            "cam_lim_x_min": values[22],
            "cam_lim_x_max": values[23],
            "cam_lim_y_min": values[24],
            "cam_lim_y_max": values[25],
            "collisionOffset": values[26],
            "moveAOffset": values[27],
            "moveBOffset": values[28],
            "waitOffset": values[29],
            "onewayOffset": values[30],
        })

    return {
        "num": num,
        "entries": entries,
    }

def pack_pokefinder_table(root: Dict[str, Any]) -> bytes:
    entries = root.get("entries", [])
    out = struct.pack("<I", len(entries))

    for e in entries:
        out += struct.pack(
            POKEFINDER_FMT,
            int(e.get("type", 0)),
            *map(float, e.get("position", [0, 0, 0])),
            *map(float, e.get("quaternion", [0, 0, 0, 1])),
            int(e.get("flagwork", 0)),
            int(e.get("flagwork_num", 0)),
            int(e.get("spotID", 0)),
            int(e.get("subjectID", 0)),
            int(e.get("base_score", 0)),
            int(e.get("place_type", 0)),
            int(e.get("start_focus", 0)),
            *map(float, e.get("cam_pos", [0, 0, 0])),
            *map(float, e.get("cam_qua", [0, 0, 0, 1])),
            float(e.get("cam_lim_x_min", 0.0)),
            float(e.get("cam_lim_x_max", 0.0)),
            float(e.get("cam_lim_y_min", 0.0)),
            float(e.get("cam_lim_y_max", 0.0)),
            int(e.get("collisionOffset", 0)),
            int(e.get("moveAOffset", 0)),
            int(e.get("moveBOffset", 0)),
            int(e.get("waitOffset", 0)),
            int(e.get("onewayOffset", 0)),
        )

    return out

def bin_to_json(path: str) -> str:
    with open(path, "rb") as f:
        parsed = parse_pokefinder_table(f)

    out = os.path.splitext(path)[0] + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2)

    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    data = pack_pokefinder_table(root)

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
