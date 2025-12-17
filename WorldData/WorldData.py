import struct
import json
import os
import sys
from typing import Dict, Any, List

def read_u32(b: bytes, o: int) -> int:
    return struct.unpack_from("<I", b, o)[0]


def read_u16(b: bytes, o: int) -> int:
    return struct.unpack_from("<H", b, o)[0]


def read_i32(b: bytes, o: int) -> int:
    return struct.unpack_from("<i", b, o)[0]


def read_f32(b: bytes, o: int) -> float:
    return struct.unpack_from("<f", b, o)[0]


def read_u32_list(b: bytes, o: int, count: int) -> List[int]:
    return list(struct.unpack_from("<" + "I" * count, b, o))

def parse_world_header(path: str) -> Dict[str, Any]:
    data = open(path, "rb").read()
    if len(data) < 16:
        raise ValueError("File too small for WorldDataHeader")

    worldDataOffset = read_u32(data, 0)
    areaListOffset = read_u32(data, 4)
    zoneListOffset = read_u32(data, 8)
    endOffset = read_u32(data, 12)

    out: Dict[str, Any] = {
        "worldDataOffset": worldDataOffset,
        "areaListOffset": areaListOffset,
        "zoneListOffset": zoneListOffset,
        "endOffset": endOffset,
    }

    if worldDataOffset and worldDataOffset + 12 <= len(data):
        off = worldDataOffset
        out["WorldInfo"] = {
            "m_Width": read_u16(data, off + 0),
            "m_Height": read_u16(data, off + 2),
            "m_BlockSize": read_u32(data, off + 4),
            "m_TerrainMode": data[off + 8],
            "m_BlockControl": data[off + 9],
        }
    else:
        out["WorldInfo"] = None

    areas = []
    if areaListOffset < zoneListOffset <= endOffset:
        count = (zoneListOffset - areaListOffset) // 4
        for i in range(count):
            off = areaListOffset + i * 4
            areas.append({
                "index": i,
                "m_AreaID": read_u16(data, off + 0),
                "m_AreaMemType": read_u16(data, off + 2),
            })
    out["areas"] = areas

    zones = []
    if zoneListOffset < endOffset <= len(data):
        count = (endOffset - zoneListOffset) // 4
        for i in range(count):
            off = zoneListOffset + i * 4
            zones.append({
                "index": i,
                "m_ZoneID": read_u16(data, off + 0),
                "m_AreaID": read_u16(data, off + 2),
            })
    out["zones"] = zones

    return out


def pack_world_header(root: Dict[str, Any]) -> bytes:
    header = bytearray(16)

    world_block = bytearray()
    if root.get("WorldInfo"):
        wi = root["WorldInfo"]
        world_block += struct.pack(
            "<HHIbb2x",
            int(wi["m_Width"]),
            int(wi["m_Height"]),
            int(wi["m_BlockSize"]),
            int(wi["m_TerrainMode"]),
            int(wi["m_BlockControl"]),
        )

    area_block = bytearray()
    for a in root.get("areas", []):
        area_block += struct.pack("<HH", int(a["m_AreaID"]), int(a["m_AreaMemType"]))

    zone_block = bytearray()
    for z in root.get("zones", []):
        zone_block += struct.pack("<HH", int(z["m_ZoneID"]), int(z["m_AreaID"]))

    worldDataOffset = 16 if world_block else 0
    areaListOffset = 16 + len(world_block) if area_block else 0
    zoneListOffset = areaListOffset + len(area_block) if zone_block else 0
    endOffset = zoneListOffset + len(zone_block)

    struct.pack_into("<IIII", header, 0, worldDataOffset, areaListOffset, zoneListOffset, endOffset)

    return bytes(header) + bytes(world_block) + bytes(area_block) + bytes(zone_block)

def parse_zone_area(path: str) -> Dict[str, Any]:
    data = open(path, "rb").read()
    if len(data) < 16:
        raise ValueError("File too small for ZoneAreaHeader")

    zoneNum = read_u32(data, 0)
    vertexNum = read_u32(data, 4)
    vertexArrayOffset = read_u32(data, 8)
    fileEndOffset = read_u32(data, 12)

    offsets_start = 16
    offsets_bytes = zoneNum * 4
    if offsets_start + offsets_bytes > len(data):
        raise ValueError("Invalid zoneIndexArrayOffset table")

    zone_offsets = read_u32_list(data, offsets_start, zoneNum)

    vertices = []
    max_vertices = min(vertexNum, max(0, (len(data) - vertexArrayOffset) // 12))
    for i in range(max_vertices):
        off = vertexArrayOffset + i * 12
        vertices.append([
            read_f32(data, off + 0),
            read_f32(data, off + 4),
            read_f32(data, off + 8),
        ])

    zones = []
    for i in range(zoneNum):
        start = zone_offsets[i]
        end = zone_offsets[i + 1] if i + 1 < zoneNum else fileEndOffset
        if start > end or end > len(data):
            zones.append({"index": i, "indices_raw": []})
            continue
        count = (end - start) // 4
        indices = read_u32_list(data, start, count) if count else []
        zones.append({
            "index": i,
            "indices_raw": indices,
            "triangles": [indices[j:j + 3] for j in range(0, len(indices), 3)],
        })

    return {
        "zoneNum": zoneNum,
        "vertexNum": vertexNum,
        "vertexArrayOffset": vertexArrayOffset,
        "fileEndOffset": fileEndOffset,
        "zoneIndexArrayOffset": zone_offsets,
        "vertices": vertices,
        "zones": zones,
    }


def pack_zone_area(root: Dict[str, Any]) -> bytes:
    zoneNum = int(root["zoneNum"])
    vertices = root.get("vertices", [])

    vertex_block = bytearray()
    for v in vertices:
        vertex_block += struct.pack("<fff", float(v[0]), float(v[1]), float(v[2]))

    zone_blocks = []
    for z in root.get("zones", []):
        idxs = z.get("indices_raw", [])
        zone_blocks.append(struct.pack("<" + "I" * len(idxs), *idxs) if idxs else b"")

    header_size = 16
    offsets_table_size = zoneNum * 4
    vertexArrayOffset = header_size + offsets_table_size

    zone_offsets = []
    current = vertexArrayOffset + len(vertex_block)
    for zb in zone_blocks:
        zone_offsets.append(current)
        current += len(zb)

    fileEndOffset = current

    out = bytearray()
    out += struct.pack("<IIII", zoneNum, len(vertices), vertexArrayOffset, fileEndOffset)
    for off in zone_offsets:
        out += struct.pack("<I", off)
    out += vertex_block
    for zb in zone_blocks:
        out += zb

    return bytes(out)

def bin_to_json_auto(path: str) -> str:
    base, _ = os.path.splitext(path)
    name = os.path.basename(base)

    if name.endswith("0"):
        parsed = parse_world_header(path)
    elif name.endswith("1"):
        parsed = parse_zone_area(path)
    else:
        raise ValueError("Filename must end with 0 or 1")

    out = base + ".json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(parsed, f, indent=2)
    return out


def json_to_bin_auto(path: str) -> str:
    base, _ = os.path.splitext(path)
    name = os.path.basename(base)
    root = json.load(open(path, "r", encoding="utf-8"))

    if name.endswith("0"):
        data = pack_world_header(root)
    elif name.endswith("1"):
        data = pack_zone_area(root)
    else:
        raise ValueError("Filename must end with 0 or 1")

    out = base + ".bin"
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
            out = bin_to_json_auto(path)
            print(f"Wrote JSON -> {out}")
        elif path.endswith(".json"):
            out = json_to_bin_auto(path)
            print(f"Wrote BIN -> {out}")
        else:
            raise ValueError("Unknown file type")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()