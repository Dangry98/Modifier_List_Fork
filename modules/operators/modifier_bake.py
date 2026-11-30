import bpy
from bpy.types import Operator
from ..utils import get_ml_active_object
from bpy.props import *


class OBJECT_OT_ml_modifier_bake(Operator):
    bl_idname = "object.ml_modifier_bake"
    bl_label = "Bake"
    bl_description = ("bake modifiers")

    bl_options = {'REGISTER', 'UNDO'}

    bake_id: IntProperty(name="Bake_ID", default=0)#type: ignore

    def draw(self, context):
        layout = self.layout
        row = layout.row(align = True)
        row.prop(self,"bake_id")

    def execute(self, context):
        ob = get_ml_active_object()

        if not ob:
            return {'CANCELLED'}

        md = ob.modifiers[ob.ml_modifier_active_index]
        bake = md.bakes[self.bake_id]

        if _bake_needs_saved_file(md, bake) and not bpy.data.is_saved:
            self.report({'ERROR'}, "Save the file first to bake to disk with a relative path, "
                                   "or set Bake Target to Packed")
            return {'CANCELLED'}

        result = bpy.ops.object.geometry_node_bake_single(
            session_uid=int(md.id_data.session_uid),
            modifier_name=str(md.name),
            bake_id=int(bake.bake_id))

        if 'FINISHED' not in result:
            return {'CANCELLED'}

        # The modifiers before the baked one don't affect the result
        # anymore, so hide them in the viewport to save time.
        for mod in ob.modifiers:
            if mod.name == md.name:
                break
            mod.show_viewport = False

        md.show_viewport = True
        return {'FINISHED'}


def _bake_needs_saved_file(modifier, bake):
    """Baking to disk with a relative (or empty) bake directory needs a
    saved file. Packed bakes don't."""
    target = getattr(bake, "bake_target", 'DISK')
    if target == 'INHERIT':
        target = getattr(modifier, "bake_target", 'DISK')

    if target != 'DISK':
        return False

    directory = bake.directory if bake.use_custom_path else modifier.bake_directory
    # Path templates like {blend_dir} (Blender 5.3+) need a saved file too.
    return not directory or directory.startswith("//") or "{blend" in directory
