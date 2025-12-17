import struct
import json
import os
import sys
from typing import Dict, Any, List

HEADER_SIZE = 4

UNPACK_FORMAT = "<8I"
ENTRY_SIZE = struct.calcsize(UNPACK_FORMAT)

PACK_FORMAT = UNPACK_FORMAT


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    return {
        "model_id": next(it),
        "appearance": next(it),
        "walk_id": next(it),
        "emote_id": next(it),
        "script_id": next(it),
        "romVersion": next(it),
        "weatherBit": next(it),
        "timezoneBit": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    return struct.pack(
        PACK_FORMAT,
        int(entry.get("model_id", 0)),
        int(entry.get("appearance", 0)),
        int(entry.get("walk_id", 0)),
        int(entry.get("emote_id", 0)),
        int(entry.get("script_id", 0)),
        int(entry.get("romVersion", 0)),
        int(entry.get("weatherBit", 0)),
        int(entry.get("timezoneBit", 0)),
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
