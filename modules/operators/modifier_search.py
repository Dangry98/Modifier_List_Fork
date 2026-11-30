import bpy
from bpy.props import *
from bpy.types import Operator

from ..properties import SEARCH_COLLECTION_BY_OBJECT_TYPE, add_modifier_by_search_value
from ..utils import get_ml_active_object, object_type_has_modifiers


# Blender keeps the strings of dynamic enum items only as long as Python
# holds a reference to them, so the last items are stored here.
_enum_items_cache = []


def modifier_enum_items(self, context):
    global _enum_items_cache

    # The callback can be called without a context, e.g. when the keymap
    # editor draws the operator's properties.
    if context is None:
        return _enum_items_cache

    ob = get_ml_active_object()
    collection_name = SEARCH_COLLECTION_BY_OBJECT_TYPE.get(ob.type) if ob else None
    if collection_name is None:
        _enum_items_cache = []
        return _enum_items_cache

    mods = getattr(context.window_manager.modifier_list, collection_name)
    _enum_items_cache = [(name, name, "") for name in mods.keys()]
    return _enum_items_cache


class OBJECT_OT_ml_add_modifier_from_search(Operator):
    bl_idname = "object.ml_modifier_add_from_search"
    bl_label = "Add Modifier from Search"
    bl_description = "Search for a modifier and add it to the active object"
    bl_options = {'REGISTER', 'UNDO'}
    bl_property = "modifier_name"

    modifier_name: EnumProperty(items=modifier_enum_items, options={'HIDDEN'})

    @classmethod
    def poll(cls, context):
        ob = get_ml_active_object()

        if not ob:
            return False

        if not object_type_has_modifiers(ob):
            return False

        return ob.library is None or ob.override_library is not None

    def execute(self, context):
        ob = get_ml_active_object()
        ml_props = context.window_manager.modifier_list
        collection = getattr(ml_props, SEARCH_COLLECTION_BY_OBJECT_TYPE[ob.type])
        item = collection.get(self.modifier_name)
        if item is None:
            return {'CANCELLED'}

        add_modifier_by_search_value(item.value)
        return {'FINISHED'}

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {'CANCELLED'}
