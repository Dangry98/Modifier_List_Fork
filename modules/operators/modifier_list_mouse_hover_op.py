import bpy

from ... import __package__ as base_package

# this tries to re-create the default behavior applying/removing a modifier when hovering
# over it and pressing Ctrl A or Ctrl X, its hacky and not perfect

class MouseHoverOp(bpy.types.Operator):
    bl_idname = "object.ml_mouse_hover_op"
    bl_label = "Apply/Remove Modifier on Mouse Hover"
    bl_options = {'INTERNAL', 'UNDO'}

    type: bpy.props.StringProperty() #type: ignore

    def execute(self, context):
        prefs = bpy.context.preferences.addons[base_package].preferences
        if prefs.properties_editor_style == 'LIST':
            previous_clipboard = bpy.context.window_manager.clipboard
            try:
                bpy.ops.ui.copy_data_path_button('INVOKE_DEFAULT')
            except:
                bpy.context.window_manager.clipboard = previous_clipboard
                return {'CANCELLED'}
            
            copied_text = bpy.context.window_manager.clipboard
            modifier_name = copied_text.split('["')[-1].split('"]')[0]

            if not modifier_name:
                bpy.context.window_manager.clipboard = previous_clipboard
                return {'CANCELLED'}

            found_modifier = False
            for mod in context.object.modifiers:
                if mod.name == modifier_name:
                    context.object.modifiers.active = mod
                    found_modifier = True
                    break

            if not found_modifier:
                return {'CANCELLED'}

            if self.type == 'apply modifier':
                bpy.ops.object.ml_modifier_apply('INVOKE_DEFAULT')

            elif self.type == 'remove modifier':
                bpy.ops.object.ml_modifier_remove('INVOKE_DEFAULT')

            bpy.context.window_manager.clipboard = previous_clipboard
            return {'FINISHED'}
           
        else:
            if self.type == 'apply modifier':
                bpy.ops.object.modifier_apply('INVOKE_DEFAULT')
            elif self.type == 'remove modifier':
                bpy.ops.object.modifier_remove('INVOKE_DEFAULT')
        return {'CANCELLED'}
