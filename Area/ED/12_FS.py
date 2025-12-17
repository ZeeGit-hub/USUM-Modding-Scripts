import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
ENTRY_SIZE = 88

UNPACK_FORMAT = (
    "<"
    "I"     # type
    "3f"    # position
    "4f"    # quaternion
    "I"     # flagwork
    "I"     # flagWorkValue
    "I"     # eventID
    "I"     # focusID
    "H"     # staticModelID
    "H"     # rarePercentage
    "3I"    # normalTable (encountTableID, dropItemTableID, encountPercentage)
    "3I"    # rareTable (encountTableID, dropItemTableID, encountPercentage)
    "f"     # invalidAreaRadius
    "I"     # watchingAreaOffset
    "I"     # actionAreaOffset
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
        "flagWorkValue": next(it),
        "eventID": next(it),
        "focusID": next(it),
        "staticModelID": next(it),
        "rarePercentage": next(it),
        "normalTable": {
            "encountTableID": next(it),
            "dropItemTableID": next(it),
            "encountPercentage": next(it),
        },
        "rareTable": {
            "encountTableID": next(it),
            "dropItemTableID": next(it),
            "encountPercentage": next(it),
        },
        "invalidAreaRadius": next(it),
        "watchingAreaOffset": next(it),
        "actionAreaOffset": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    pos = entry.get("position", [0.0, 0.0, 0.0])
    quat = entry.get("quaternion", [0.0, 0.0, 0.0, 1.0])

    normal = entry.get("normalTable", {})
    rare = entry.get("rareTable", {})

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("type", 0)),
        float(pos[0]), float(pos[1]), float(pos[2]),
        float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]),
        int(entry.get("flagwork", 0)),
        int(entry.get("flagWorkValue", 0)),
        int(entry.get("eventID", 0)),
        int(entry.get("focusID", 0)),
        int(entry.get("staticModelID", 0)) & 0xFFFF,
        int(entry.get("rarePercentage", 0)) & 0xFFFF,
        int(normal.get("encountTableID", 0)),
        int(normal.get("dropItemTableID", 0)),
        int(normal.get("encountPercentage", 0)),
        int(rare.get("encountTableID", 0)),
        int(rare.get("dropItemTableID", 0)),
        int(rare.get("encountPercentage", 0)),
        float(entry.get("invalidAreaRadius", 0.0)),
        int(entry.get("watchingAreaOffset", 0)),
        int(entry.get("actionAreaOffset", 0)),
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
