import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
ENTRY_SIZE = 88

UNPACK_FORMAT = (
    "<"
    "I"    # type
    "3f"   # position
    "4f"   # quaternion
    "I"    # romVersion
    "I"    # flagwork
    "I"    # flagwork_num
    "I"    # eventID
    "I"    # nextEventID
    "H"    # zoneID
    "H"    # nextZoneID
    "I"    # mapJumpType
    "3f"   # jumpPosition
    "I"    # inCamera
    "I"    # outCamera
    "I"    # focus
    "I"    # collisionOffset
)

PACK_FORMAT = UNPACK_FORMAT


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    return {
        "type": next(it),
        "position": [next(it), next(it), next(it)],
        "quaternion": [next(it), next(it), next(it), next(it)],
        "romVersion": next(it),
        "flagwork": next(it),
        "flagwork_num": next(it),
        "eventID": next(it),
        "nextEventID": next(it),
        "zoneID": next(it),
        "nextZoneID": next(it),
        "mapJumpType": next(it),
        "jumpPosition": [next(it), next(it), next(it)],
        "inCamera": next(it),
        "outCamera": next(it),
        "focus": next(it),
        "collisionOffset": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    pos = entry.get("position", [0.0, 0.0, 0.0])
    quat = entry.get("quaternion", [0.0, 0.0, 0.0, 1.0])
    jpos = entry.get("jumpPosition", [0.0, 0.0, 0.0])

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("type", 0)),
        float(pos[0]), float(pos[1]), float(pos[2]),
        float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]),
        int(entry.get("romVersion", 0)),
        int(entry.get("flagwork", 0)),
        int(entry.get("flagwork_num", 0)),
        int(entry.get("eventID", 0)),
        int(entry.get("nextEventID", 0)),
        int(entry.get("zoneID", 0)),
        int(entry.get("nextZoneID", 0)),
        int(entry.get("mapJumpType", 0)),
        float(jpos[0]), float(jpos[1]), float(jpos[2]),
        int(entry.get("inCamera", 0)),
        int(entry.get("outCamera", 0)),
        int(entry.get("focus", 0)),
        int(entry.get("collisionOffset", 0)),
    )


def bin_to_json(path: str) -> str:
    data = open(path, "rb").read()
    num = struct.unpack_from("<I", data, 0)[0]

    entries: List[Dict[str, Any]] = []
    offset = HEADER_SIZE

    for _ in range(num):
        blob = data[offset:offset + ENTRY_SIZE]
        entries.append(parse_entry(blob))
        offset += ENTRY_SIZE

    out = os.path.splitext(path)[0] + ".json"
    json.dump({"num": num, "data": entries}, open(out, "w", encoding="utf-8"), indent=2)
    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    entries = root.get("data", [])

    blobs = b"".join(pack_entry(e) for e in entries)
    data = struct.pack("<I", len(entries)) + blobs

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
