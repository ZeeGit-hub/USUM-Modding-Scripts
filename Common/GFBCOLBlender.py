bl_info = {
    "name": "GFBCOL Import/Export",
    "author": "Zee",
    "version": (1, 1, 1),
    "blender": (4, 0, 0),
    "location": "File > Import/Export",
    "description": "Import/export GFBCOL",
    "category": "Import-Export",
}

import bpy
import json
import os

from bpy_extras.io_utils import ImportHelper, ExportHelper
from bpy.props import StringProperty, CollectionProperty
from bpy.types import Operator, OperatorFileListElement


class IMPORT_OT_gfbcol_geometry(Operator, ImportHelper):
    bl_idname = "import_scene.gfbcol_geometry"
    bl_label = "Import GFBCOL (.json)"

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    files: CollectionProperty(type=OperatorFileListElement)
    directory: StringProperty(subtype='DIR_PATH')

    def execute(self, context):

        for file in self.files:
            filepath = os.path.join(self.directory, file.name)

            with open(filepath, "r", encoding="utf-8") as f:
                root = json.load(f)

            data = root.get("data")
            if not data:
                self.report({'WARNING'}, f"Invalid GFBCOL json: {file.name}")
                continue

            verts = []
            faces = []
            face_mats = []
            face_extra = []

            for tri in data:
                base = len(verts)
                for v in tri["positions"]:
                    verts.append((v[0], v[1], v[2]))
                faces.append((base, base + 1, base + 2))
                face_mats.append(str(tri.get("groundAttribute", 0)))
                face_extra.append(tri.get("extra", 0.0))

            name = os.path.splitext(file.name)[0]

            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(verts, [], faces)
            mesh.update()

            mat_map = {}
            for mat_name in set(face_mats):
                if mat_name not in bpy.data.materials:
                    bpy.data.materials.new(mat_name)
                mat = bpy.data.materials[mat_name]
                mat_map[mat_name] = len(mesh.materials)
                mesh.materials.append(mat)

            for i, mat_name in enumerate(face_mats):
                mesh.polygons[i].material_index = mat_map[mat_name]

            mesh.attributes.new("extra", 'FLOAT', 'FACE')
            extra_attr = mesh.attributes["extra"].data
            for i, v in enumerate(face_extra):
                extra_attr[i].value = v

            obj = bpy.data.objects.new(name, mesh)
            context.scene.collection.objects.link(obj)
            context.view_layer.objects.active = obj
            obj.select_set(True)

            obj.rotation_euler[0] = 1.57079632679

            bpy.ops.object.mode_set(mode='EDIT')
            bpy.ops.mesh.select_all(action='SELECT')
            bpy.ops.mesh.remove_doubles(threshold=0.1)
            bpy.ops.object.mode_set(mode='OBJECT')

        return {'FINISHED'}

class EXPORT_OT_gfbcol_geometry(Operator, ExportHelper):
    bl_idname = "export_scene.gfbcol_geometry"
    bl_label = "Export GFBCOL (.json)"

    filename_ext = ".json"
    filter_glob: StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        objs = [o for o in context.selected_objects if o.type == 'MESH']
        if not objs:
            self.report({'ERROR'}, "Select at least one mesh object")
            return {'CANCELLED'}

        out_tris = []

        for obj in objs:
            mesh = obj.data
            mesh.calc_loop_triangles()

            extra_attr = mesh.attributes.get("extra")

            for i, tri in enumerate(mesh.loop_triangles):
                verts = []
                for vid in tri.vertices:
                    v = mesh.vertices[vid].co
                    verts.append([v.x, v.y, v.z])

                mat = mesh.materials[tri.material_index]
                ground_attr = int(mat.name)

                extra = extra_attr.data[i].value if extra_attr else 0.0

                out_tris.append({
                    "positions": verts,
                    "normal": [tri.normal.x, tri.normal.y, tri.normal.z],
                    "groundAttribute": ground_attr,
                    "extra": extra,
                })

        out = {
            "num": len(out_tris),
            "data": out_tris,
        }

        with open(self.filepath, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=2)

        return {'FINISHED'}

def menu_import(self, context):
    self.layout.operator(
        IMPORT_OT_gfbcol_geometry.bl_idname,
        text="GFBCOL (.json)"
    )


def menu_export(self, context):
    self.layout.operator(
        EXPORT_OT_gfbcol_geometry.bl_idname,
        text="GFBCOL (.json)"
    )

def register():
    bpy.utils.register_class(IMPORT_OT_gfbcol_geometry)
    bpy.utils.register_class(EXPORT_OT_gfbcol_geometry)
    bpy.types.TOPBAR_MT_file_import.append(menu_import)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_import.remove(menu_import)
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.utils.unregister_class(EXPORT_OT_gfbcol_geometry)
    bpy.utils.unregister_class(IMPORT_OT_gfbcol_geometry)


if __name__ == "__main__":
    register()
