bl_info = {
    "name": "WorldData Geometry Import/Export",
    "author": "Zee",
    "version": (1, 7, 4),
    "blender": (4, 0, 0),
    "location": "File > Import/Export",
    "description": "Import/export WorldData Geometry",
    "category": "Import-Export",
}

import bpy
import json
import os
from bpy_extras.io_utils import ImportHelper, ExportHelper
from bpy.props import StringProperty
from bpy.types import Operator


class IMPORT_OT_worlddata_geometry(Operator, ImportHelper):
    bl_idname = "import_scene.worlddata_geometry"
    bl_label = "Import WorldData Geometry (.json)"

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        with open(self.filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        vertices = data.get("vertices")
        zones = data.get("zones")

        if not vertices or not zones:
            self.report({'ERROR'}, "Invalid WorldData json")
            return {'CANCELLED'}

        folder_name = os.path.basename(os.path.dirname(self.filepath))

        all_faces = []
        zone_faces = {}

        for zone in zones:
            zone_index = str(zone["index"])
            indices = zone.get("indices_raw", [])
            if not indices:
                continue

            faces = []
            for i in range(0, len(indices), 3):
                faces.append(tuple(indices[i:i+3]))

            zone_faces[zone_index] = faces
            all_faces.extend(faces)

        mesh = bpy.data.meshes.new(folder_name)
        mesh.from_pydata(vertices, [], all_faces)
        mesh.update()

        obj = bpy.data.objects.new(folder_name, mesh)
        context.scene.collection.objects.link(obj)
        context.view_layer.objects.active = obj
        obj.select_set(True)

        obj.rotation_euler.x = 1.57079632679  

        for zone_index, faces in zone_faces.items():
            vg = obj.vertex_groups.new(name=zone_index)
            used_verts = {v for f in faces for v in f}
            vg.add(list(used_verts), 1.0, 'ADD')

        return {'FINISHED'}

class EXPORT_OT_worlddata_geometry(Operator, ExportHelper):
    bl_idname = "export_scene.worlddata_geometry"
    bl_label = "Export WorldData Geometry (.json)"

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        obj = context.active_object

        if not obj or obj.type != 'MESH':
            self.report({'ERROR'}, "Select the WorldData mesh")
            return {'CANCELLED'}

        mesh = obj.data
        mesh.calc_loop_triangles()

        vertices = [[v.co.x, v.co.y, v.co.z] for v in mesh.vertices]

        zones = []
        tri_map = {}

        for vg in obj.vertex_groups:
            try:
                zone_index = int(vg.name)
            except ValueError:
                continue
            tri_map[zone_index] = []

        for tri in mesh.loop_triangles:
            verts = tri.vertices
            groups = [set(g.group for g in mesh.vertices[v].groups) for v in verts]
            common = set.intersection(*groups) if groups else set()
            for zone_index in common:
                tri_map.setdefault(zone_index, []).extend(verts)

        for zone_index in sorted(tri_map.keys()):
            zones.append({
                "index": zone_index,
                "indices_raw": tri_map[zone_index]
            })

        zoneNum = len(zones)
        vertexNum = len(vertices)

        HEADER_SIZE = 16
        OFFSET_SIZE = 4
        VERTEX_SIZE = 12
        INDEX_SIZE = 4

        vertexArrayOffset = HEADER_SIZE + zoneNum * OFFSET_SIZE

        zoneIndexArrayOffset = []
        cursor = vertexArrayOffset + vertexNum * VERTEX_SIZE

        for zone in zones:
            zoneIndexArrayOffset.append(cursor)
            cursor += len(zone["indices_raw"]) * INDEX_SIZE

        fileEndOffset = cursor

        out = {
            "zoneNum": zoneNum,
            "vertexNum": vertexNum,
            "vertexArrayOffset": vertexArrayOffset,
            "fileEndOffset": fileEndOffset,
            "zoneIndexArrayOffset": zoneIndexArrayOffset,
            "vertices": vertices,
            "zones": zones,
        }

        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)

        return {'FINISHED'}

def menu_import(self, context):
    self.layout.operator(
        IMPORT_OT_worlddata_geometry.bl_idname,
        text="WorldData Geometry (.json)"
    )


def menu_export(self, context):
    self.layout.operator(
        EXPORT_OT_worlddata_geometry.bl_idname,
        text="WorldData Geometry (.json)"
    )


def register():
    bpy.utils.register_class(IMPORT_OT_worlddata_geometry)
    bpy.utils.register_class(EXPORT_OT_worlddata_geometry)
    bpy.types.TOPBAR_MT_file_import.append(menu_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_import)
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.utils.unregister_class(EXPORT_OT_worlddata_geometry)
    bpy.utils.unregister_class(IMPORT_OT_worlddata_geometry)


if __name__ == "__main__":
    register()
