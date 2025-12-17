import struct
import json
import sys
import os
from typing import Dict, Any, List

ENTRY_SIZE = 84
ZONE_ENTRY_SIZE = 2

UNPACK_FORMAT = (
    "<"
    "I"   # bgm_id_day
    "I"   # bgm_id_night
    "H"   # event_data_id
    "H"   # zone_group
    "H"   # msg_id
    "H"   # gimmick_id
    "i"   # sx
    "i"   # sy
    "i"   # sz
    "H"   # placename_id
    "B"   # placename_type
    "B"   # maprsc_id
    "B"   # padding0
    "B"   # zone_scenery
    "B"   # weather_env_index
    "B"   # map_change_type
    "5I"  # weather
    "I"   # bitfield
    "B"   # environment_index
    "B"   # camera_default_index
    "B"   # camera_support_default_index
    "B"   # island_index
    "H"   # attr_bg_near_pattern
    "H"   # battle_bg_far_type
    "i"   # subscreen_basis_pos_x
    "i"   # subscreen_basis_pos_z
    "H"   # townmap_basis_pos_zone
    "B"   # subscreen_map_type
    "B"   # rottom_effect_type
    "4s"  # reserve2
)

PACK_FORMAT = UNPACK_FORMAT

BITFIELD_NAMES = [
    "pokeride_run_flag",
    "pokeride_fly_flag",
    "pokeride_dowsing_flag",
    "bgm_change_flag",
    "escape_flag",
    "skybox_flag",
    "dash_flag",
    "flash_flag",
    "reverb_flag",
    "breath_flag",
    "communication_flag",
    "bloom_flag",
    "stereo_draw_flag",
    "escape_save_flag",
    "subscreen_map_mode_flag",
    "subscreen_sleep",
    "townmap_mode",
    "movemodel_draw_num_control",
    "disp_low_priority_for_traffic",
    "chr_goggles_on",
]


def parse_entry(blob: bytes) -> Dict[str, Any]:
    values = struct.unpack(UNPACK_FORMAT, blob)
    it = iter(values)

    out: Dict[str, Any] = {}

    out["bgm_id_day"] = next(it)
    out["bgm_id_night"] = next(it)
    out["event_data_id"] = next(it)
    out["zone_group"] = next(it)
    out["msg_id"] = next(it)
    out["gimmick_id"] = next(it)
    out["sx"] = next(it)
    out["sy"] = next(it)
    out["sz"] = next(it)
    out["placename_id"] = next(it)
    out["placename_type"] = next(it)
    out["maprsc_id"] = next(it)
    out["padding0"] = next(it)
    out["zone_scenery"] = next(it)
    out["weather_env_index"] = next(it)
    out["map_change_type"] = next(it)

    out["weather"] = [next(it) for _ in range(5)]

    raw = next(it)
    for i, name in enumerate(BITFIELD_NAMES):
        out[name] = bool((raw >> i) & 1)
    out["padding1"] = (raw >> 20) & 0xFFF

    out["environment_index"] = next(it)
    out["camera_default_index"] = next(it)
    out["camera_support_default_index"] = next(it)
    out["island_index"] = next(it)
    out["attr_bg_near_pattern"] = next(it)
    out["battle_bg_far_type"] = next(it)
    out["subscreen_basis_pos_x"] = next(it)
    out["subscreen_basis_pos_z"] = next(it)
    out["townmap_basis_pos_zone"] = next(it)
    out["subscreen_map_type"] = next(it)
    out["rottom_effect_type"] = next(it)
    out["reserve2"] = next(it).hex()

    return out


def compose_bitfield(entry: Dict[str, Any]) -> int:
    val = 0
    for i, name in enumerate(BITFIELD_NAMES):
        if entry.get(name):
            val |= (1 << i)
    val |= (int(entry.get("padding1", 0)) & 0xFFF) << 20
    return val


def pack_entry(entry: Dict[str, Any]) -> bytes:
    weather = entry.get("weather", [0] * 5)
    reserve = bytes.fromhex(entry.get("reserve2", "00000000"))[:4]

    return struct.pack(
        PACK_FORMAT,
        int(entry.get("bgm_id_day", 0)),
        int(entry.get("bgm_id_night", 0)),
        int(entry.get("event_data_id", 0)),
        int(entry.get("zone_group", 0)),
        int(entry.get("msg_id", 0)),
        int(entry.get("gimmick_id", 0)),
        int(entry.get("sx", 0)),
        int(entry.get("sy", 0)),
        int(entry.get("sz", 0)),
        int(entry.get("placename_id", 0)),
        int(entry.get("placename_type", 0)),
        int(entry.get("maprsc_id", 0)),
        int(entry.get("padding0", 0)),
        int(entry.get("zone_scenery", 0)),
        int(entry.get("weather_env_index", 0)),
        int(entry.get("map_change_type", 0)),
        *[int(x) for x in weather],
        compose_bitfield(entry),
        int(entry.get("environment_index", 0)),
        int(entry.get("camera_default_index", 0)),
        int(entry.get("camera_support_default_index", 0)),
        int(entry.get("island_index", 0)),
        int(entry.get("attr_bg_near_pattern", 0)),
        int(entry.get("battle_bg_far_type", 0)),
        int(entry.get("subscreen_basis_pos_x", 0)),
        int(entry.get("subscreen_basis_pos_z", 0)),
        int(entry.get("townmap_basis_pos_zone", 0)),
        int(entry.get("subscreen_map_type", 0)),
        int(entry.get("rottom_effect_type", 0)),
        reserve,
    )


def parse_zone_entry(blob: bytes) -> int:
    return struct.unpack("<H", blob)[0]


def bin_to_json(path: str) -> str:
    data = open(path, "rb").read()
    base, _ = os.path.splitext(path)

    if path.endswith("0.bin"):
        count = len(data) // ENTRY_SIZE
        entries = [parse_entry(data[i * ENTRY_SIZE:(i + 1) * ENTRY_SIZE]) for i in range(count)]
        out = base + ".json"
        json.dump(entries, open(out, "w", encoding="utf-8"), indent=2)
        return out

    if path.endswith("1.bin"):
        entries = [parse_zone_entry(data[i:i + 2]) for i in range(0, len(data), 2)]
        out = base + ".json"
        json.dump(entries, open(out, "w", encoding="utf-8"), indent=2)
        return out

    raise ValueError("Unknown ZoneData bin")


def json_to_bin(path: str) -> str:
    data = json.load(open(path, "r", encoding="utf-8"))
    base, _ = os.path.splitext(path)

    if path.endswith("0.json"):
        blobs = b"".join(pack_entry(e) for e in data)
        out = base + ".bin"
        open(out, "wb").write(blobs)
        return out

    if path.endswith("1.json"):
        blobs = b"".join(struct.pack("<H", int(x)) for x in data)
        out = base + ".bin"
        open(out, "wb").write(blobs)
        return out

    raise ValueError("Unknown ZoneData json")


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