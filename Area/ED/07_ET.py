import struct
import json
import os
import sys
from typing import Dict, Any, List

HEADER_SIZE = 4
TRAINER_STRUCT = "<I 3f 4f 13I"
ENTRY_SIZE = struct.calcsize(TRAINER_STRUCT)


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(TRAINER_STRUCT, blob)
    it = iter(values)

    return {
        "type": next(it),
        "position": [next(it), next(it), next(it)],
        "quaternion": [next(it), next(it), next(it), next(it)],
        "romVersion": next(it),
        "flagwork": next(it),
        "flagwork_num": next(it),
        "eventID": next(it),
        "characterId": next(it),
        "scriptID": next(it),
        "alias": next(it),
        "moveDataOffset": next(it),
        "talkCollisionOffset": next(it),
        "collisionOffset": next(it),
        "signalOffset": next(it),
        "pathCoreOffset": next(it),
        "pathPointOffset": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    return struct.pack(
        TRAINER_STRUCT,
        int(entry.get("type", 0)),

        float(entry.get("position", [0, 0, 0])[0]),
        float(entry.get("position", [0, 0, 0])[1]),
        float(entry.get("position", [0, 0, 0])[2]),

        float(entry.get("quaternion", [0, 0, 0, 1])[0]),
        float(entry.get("quaternion", [0, 0, 0, 1])[1]),
        float(entry.get("quaternion", [0, 0, 0, 1])[2]),
        float(entry.get("quaternion", [0, 0, 0, 1])[3]),

        int(entry.get("romVersion", 0)),
        int(entry.get("flagwork", 0)),
        int(entry.get("flagwork_num", 0)),
        int(entry.get("eventID", 0)),
        int(entry.get("characterId", 0)),
        int(entry.get("scriptID", 0)),
        int(entry.get("alias", 0)),
        int(entry.get("moveDataOffset", 0)),
        int(entry.get("talkCollisionOffset", 0)),
        int(entry.get("collisionOffset", 0)),
        int(entry.get("signalOffset", 0)),
        int(entry.get("pathCoreOffset", 0)),
        int(entry.get("pathPointOffset", 0)),
    )


def bin_to_json(path: str) -> str:
    with open(path, "rb") as f:
        data = f.read()

    num = struct.unpack_from("<I", data, 0)[0]
    offset = HEADER_SIZE

    entries: List[Dict[str, Any]] = []

    for _ in range(num):
        blob = data[offset:offset + ENTRY_SIZE]
        if len(blob) != ENTRY_SIZE:
            raise ValueError("Unexpected EOF while reading TrainerData")

        entries.append(parse_entry(blob))
        offset += ENTRY_SIZE

    out = os.path.splitext(path)[0] + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(
            {
                "num": num,
                "data": entries
            },
            f,
            indent=2
        )

    return out


def json_to_bin(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        root = json.load(f)

    entries = root.get("data", [])
    num = len(entries)

    blobs = b"".join(pack_entry(e) for e in entries)
    data = struct.pack("<I", num) + blobs

    out = os.path.splitext(path)[0] + ".bin"
    with open(out, "wb") as f:
        f.write(data)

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
