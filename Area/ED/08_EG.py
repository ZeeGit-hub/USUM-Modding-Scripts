import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
ENTRY_SIZE = 76

UNPACK_FORMAT = (
    "<"
    "I"    # type
    "3f"   # position
    "4f"   # quaternion
    "I"    # flagwork
    "I"    # flagwork_num
    "I"    # eventID
    "I"    # presetID
    "I"    # modelID
    "I"    # encountDataID
    "I"    # encountCollisionOffset
    "I"    # actionCollisionOffset
    "I"    # pathCoreOffset
    "I"    # actionCollisionOffset2
    "I"    # pathCoreOffset2
)

PACK_FORMAT = UNPACK_FORMAT


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    return {
        "type": next(it),
        "position": [next(it), next(it), next(it)],
        "quaternion": [next(it), next(it), next(it), next(it)],
        "flagwork": next(it),
        "flagwork_num": next(it),
        "eventID": next(it),
        "presetID": next(it),
        "modelID": next(it),
        "encountDataID": next(it),
        "encountCollisionOffset": next(it),
        "actionCollisionOffset": next(it),
        "pathCoreOffset": next(it),
        "actionCollisionOffset2": next(it),
        "pathCoreOffset2": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    pos = entry.get("position", [0.0, 0.0, 0.0])
    quat = entry.get("quaternion", [0.0, 0.0, 0.0, 1.0])

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("type", 0)),
        float(pos[0]), float(pos[1]), float(pos[2]),
        float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]),
        int(entry.get("flagwork", 0)),
        int(entry.get("flagwork_num", 0)),
        int(entry.get("eventID", 0)),
        int(entry.get("presetID", 0)),
        int(entry.get("modelID", 0)),
        int(entry.get("encountDataID", 0)),
        int(entry.get("encountCollisionOffset", 0)),
        int(entry.get("actionCollisionOffset", 0)),
        int(entry.get("pathCoreOffset", 0)),
        int(entry.get("actionCollisionOffset2", 0)),
        int(entry.get("pathCoreOffset2", 0)),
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
    json.dump(
        {"num": num, "data": entries},
        open(out, "w", encoding="utf-8"),
        indent=2
    )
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
