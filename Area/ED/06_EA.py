import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
ENTRY_SIZE = 28

UNPACK_FORMAT = (
    "<"
    "I"     # type
    "I"     # dataID
    "4I"    # targetAttrBits (128-bit)
    "I"     # collisionOffset
)

PACK_FORMAT = UNPACK_FORMAT


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    return {
        "type": next(it),
        "dataID": next(it),
        "targetAttrBits": [next(it) for _ in range(4)],
        "collisionOffset": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    bits = entry.get("targetAttrBits", [0, 0, 0, 0])

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("type", 0)),
        int(entry.get("dataID", 0)),
        int(bits[0]) & 0xFFFFFFFF,
        int(bits[1]) & 0xFFFFFFFF,
        int(bits[2]) & 0xFFFFFFFF,
        int(bits[3]) & 0xFFFFFFFF,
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
