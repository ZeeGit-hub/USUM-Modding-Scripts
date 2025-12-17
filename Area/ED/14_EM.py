import struct
import json
import sys
import os
from typing import Dict, Any, List

HEADER_SIZE = 4
DEFAULT_WAIT_ANIME_IF_NUM = 3

MOVE_MODEL_FORMAT = (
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
    + ("III" * DEFAULT_WAIT_ANIME_IF_NUM) +
    "I"      # alias
    "I"      # reversetime_type
    "I"      # talkCollisionOffset
    "I"      # collisionOffset
)

MOVE_MODEL_SIZE = struct.calcsize(MOVE_MODEL_FORMAT)

CONTACT_FORMAT = "<8I"
CONTACT_SIZE = struct.calcsize(CONTACT_FORMAT)

ENTRY_SIZE = MOVE_MODEL_SIZE + CONTACT_SIZE


def parse_move_model(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(MOVE_MODEL_FORMAT, blob)
    it = iter(values)

    data = {
        "type": next(it),
        "position": [next(it), next(it), next(it)],
        "quaternion": [next(it), next(it), next(it), next(it)],
        "romVersion": next(it),
        "flagwork": next(it),
        "flagwork_num": next(it),
        "eventID": next(it),
        "moveCode": next(it),
        "characterId": next(it),
        "scriptID": next(it),
    }

    defaultMotionID = next(it)
    defaultMotionIDNum = next(it)

    anime_if = []
    for _ in range(DEFAULT_WAIT_ANIME_IF_NUM):
        anime_if.append({
            "motionId": next(it),
            "flagwork": next(it),
            "flagwork_num": next(it),
        })

    data["defaultAnimeData"] = {
        "defaultMotionID": defaultMotionID,
        "defaultMotionIDNum": defaultMotionIDNum,
        "anime_if": anime_if,
    }

    data["alias"] = next(it)
    data["reversetime_type"] = next(it)
    data["talkCollisionOffset"] = next(it)
    data["collisionOffset"] = next(it)

    return data


def pack_move_model(data: Dict[str, Any]) -> bytes:
    pos = data.get("position", [0.0, 0.0, 0.0])
    quat = data.get("quaternion", [0.0, 0.0, 0.0, 1.0])
    anime = data.get("defaultAnimeData", {})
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
        MOVE_MODEL_FORMAT,
        int(data.get("type", 0)),
        float(pos[0]), float(pos[1]), float(pos[2]),
        float(quat[0]), float(quat[1]), float(quat[2]), float(quat[3]),
        int(data.get("romVersion", 0)),
        int(data.get("flagwork", 0)),
        int(data.get("flagwork_num", 0)),
        int(data.get("eventID", 0)),
        int(data.get("moveCode", 0)),
        int(data.get("characterId", 0)),
        int(data.get("scriptID", 0)),
        int(anime.get("defaultMotionID", 0)),
        int(anime.get("defaultMotionIDNum", 0)),
        *flat_if,
        int(data.get("alias", 0)),
        int(data.get("reversetime_type", 0)),
        int(data.get("talkCollisionOffset", 0)),
        int(data.get("collisionOffset", 0)),
    )


def parse_contact(blob: bytes) -> Dict[str, Any]:
    vals = struct.unpack(CONTACT_FORMAT, blob)
    return {
        "npcEventID": vals[0],
        "fureaiNo": vals[1],
        "moveCode": vals[2],
        "moveCollisionOffset": vals[3],
        "reserve1": vals[4],
        "reserve2": vals[5],
        "is_forceLanding": vals[6],
        "reserveCollisionOffset": vals[7],
    }


def pack_contact(data: Dict[str, Any]) -> bytes:
    return struct.pack(
        CONTACT_FORMAT,
        int(data.get("npcEventID", 0)),
        int(data.get("fureaiNo", 0)),
        int(data.get("moveCode", 0)),
        int(data.get("moveCollisionOffset", 0)),
        int(data.get("reserve1", 0)),
        int(data.get("reserve2", 0)),
        int(data.get("is_forceLanding", 0)),
        int(data.get("reserveCollisionOffset", 0)),
    )


def bin_to_json(path: str) -> str:
    raw = open(path, "rb").read()
    num = struct.unpack_from("<I", raw, 0)[0]

    entries = []
    offset = HEADER_SIZE

    for _ in range(num):
        move_blob = raw[offset:offset + MOVE_MODEL_SIZE]
        offset += MOVE_MODEL_SIZE

        contact_blob = raw[offset:offset + CONTACT_SIZE]
        offset += CONTACT_SIZE

        entries.append({
            "moveModel": parse_move_model(move_blob),
            "contactPokemon": parse_contact(contact_blob),
        })

    out = os.path.splitext(path)[0] + ".json"
    json.dump({"num": num, "data": entries}, open(out, "w", encoding="utf-8"), indent=2)
    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    entries = root.get("data", [])

    blobs = b""
    for e in entries:
        blobs += pack_move_model(e.get("moveModel", {}))
        blobs += pack_contact(e.get("contactPokemon", {}))

    out_data = struct.pack("<I", len(entries)) + blobs
    out = os.path.splitext(path)[0] + ".bin"
    open(out, "wb").write(out_data)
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
