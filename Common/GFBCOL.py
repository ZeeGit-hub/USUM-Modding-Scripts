import struct
import json
import sys
import os
from typing import Dict, Any, List

MAGIC = 0x14120500
HEADER_SIZE = 8
TRIANGLE_SIZE = 72

UNPACK_TRI = "<12f3f f I f"
PACK_TRI = UNPACK_TRI


def parse_triangle(blob: bytes) -> Dict[str, Any]:
    vals = struct.unpack(UNPACK_TRI, blob)

    return {
        "positions": [
            [vals[0], vals[1], vals[2]],
            [vals[4], vals[5], vals[6]],
            [vals[8], vals[9], vals[10]],
        ],
        "normal": [vals[12], vals[13], vals[14]],
        "groundAttribute": vals[16],
        "extra": vals[17],
    }


def pack_triangle(tri: Dict[str, Any]) -> bytes:
    pos = tri.get("positions", [[0, 0, 0]] * 3)
    nrm = tri.get("normal", [0, 1, 0])
    ground = tri.get("groundAttribute", 0)
    extra = tri.get("extra", 0.0)

    return struct.pack(
        PACK_TRI,
        pos[0][0], pos[0][1], pos[0][2], 0.0,
        pos[1][0], pos[1][1], pos[1][2], 0.0,
        pos[2][0], pos[2][1], pos[2][2], 0.0,
        nrm[0], nrm[1], nrm[2],
        0.0,
        int(ground),
        float(extra),
    )


def bin_to_json(path: str) -> str:
    data = open(path, "rb").read()

    magic, count = struct.unpack_from("<II", data, 0)
    if magic != MAGIC:
        raise ValueError("Not GFBCOL")

    offset = HEADER_SIZE
    tris: List[Dict[str, Any]] = []

    for _ in range(count):
        blob = data[offset:offset + TRIANGLE_SIZE]
        if len(blob) < TRIANGLE_SIZE:
            raise ValueError("Unexpected EOF")
        tris.append(parse_triangle(blob))
        offset += TRIANGLE_SIZE

    out = os.path.splitext(path)[0] + ".json"
    json.dump(
        {"num": count, "data": tris},
        open(out, "w", encoding="utf-8"),
        indent=2
    )
    return out


def json_to_bin(path: str) -> str:
    root = json.load(open(path, "r", encoding="utf-8"))
    tris = root.get("data", [])

    blobs = b"".join(pack_triangle(t) for t in tris)
    data = struct.pack("<II", MAGIC, len(tris)) + blobs

    out = os.path.splitext(path)[0] + ".bin"
    open(out, "wb").write(data)
    return out


def main():
    if len(sys.argv) < 2:
        print("Usage: drag .bin or .json onto this script")
        return

    path = sys.argv[1]
    if not os.path.exists(path):
        print("File not found")
        return

    try:
        if path.endswith(".bin"):
            print("Wrote JSON ->", bin_to_json(path))
        elif path.endswith(".json"):
            print("Wrote BIN ->", json_to_bin(path))
        else:
            raise ValueError("Unknown file type")
    except Exception as e:
        print("Error:", e)


if __name__ == "__main__":
    main()
