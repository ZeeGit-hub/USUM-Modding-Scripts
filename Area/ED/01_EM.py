import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
DEFAULT_WAIT_ANIME_IF_NUM = 3

UNPACK_FORMAT = (
    "<"
    "I"      # type
    "3f"     # position
    "4f"     # quaternion
    "I"      # romVersion
    "I"      # flagwork
    "I"      # flagwork_num
    "I"      # eventID
    "I"      # moveCode
    "I"      # characterId
    "I"      # scriptID
    "I"      # defaultMotionID
    "I"      # defaultMotionIDNum
    + ("III" * DEFAULT_WAIT_ANIME_IF_NUM) +  # anime_if
    "I"      # alias
    "I"      # reversetime_type
    "I"      # talkCollisionOffset
    "I"      # collisionOffset
)

ENTRY_SIZE = struct.calcsize(UNPACK_FORMAT)
PACK_FORMAT = UNPACK_FORMAT


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    type_ = next(it)
    position = [next(it), next(it), next(it)]
    quaternion = [next(it), next(it), next(it), next(it)]
    romVersion = next(it)
    flagwork = next(it)
    flagwork_num = next(it)
    eventID = next(it)
    moveCode = next(it)
    characterId = next(it)
    scriptID = next(it)

    defaultMotionID = next(it)
    defaultMotionIDNum = next(it)

    anime_if = []
    for _ in range(DEFAULT_WAIT_ANIME_IF_NUM):
        anime_if.append({
            "motionId": next(it),
            "flagwork": next(it),
            "flagwork_num": next(it),
        })

    return {
        "type": type_,
        "position": position,
        "quaternion": quaternion,
        "romVersion": romVersion,
        "flagwork": flagwork,
        "flagwork_num": flagwork_num,
        "eventID": eventID,
        "moveCode": moveCode,
        "characterId": characterId,
        "scriptID": scriptID,
        "defaultAnimeData": {
            "defaultMotionID": defaultMotionID,
            "defaultMotionIDNum": defaultMotionIDNum,
            "anime_if": anime_if,
        },
        "alias": next(it),
        "reversetime_type": next(it),
        "talkCollisionOffset": next(it),
        "collisionOffset": next(it),
    }


def pack_entry(entry: Dict[str, Any]) -> bytes:
    pos = entry.get("position", [0.0, 0.0, 0.0])
    quat = entry.get("quaternion", [0.0, 0.0, 0.0, 1.0])
    anime = entry.get("defaultAnimeData", {})
    anime_if = anime.get("anime_if", [])

    flat_if = []
    for i in range(DEFAULT_WAIT_ANIME_IF_NUM):
        a = anime_if[i] if i < len(anime_if) else {}
        flat_if += [
            int(a.get("motionId", 0)),
            int(a.get("flagwork", 0)),
            int(a.get("flagwork_num", 0)),
        ]

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("type", 0)),
        float(pos[0]), float(pos[1]), float(pos[2]),
        float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]),
        int(entry.get("romVersion", 0)),
        int(entry.get("flagwork", 0)),
        int(entry.get("flagwork_num", 0)),
        int(entry.get("eventID", 0)),
        int(entry.get("moveCode", 0)),
        int(entry.get("characterId", 0)),
        int(entry.get("scriptID", 0)),
        int(anime.get("defaultMotionID", 0)),
        int(anime.get("defaultMotionIDNum", 0)),
        *flat_if,
        int(entry.get("alias", 0)),
        int(entry.get("reversetime_type", 0)),
        int(entry.get("talkCollisionOffset", 0)),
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
