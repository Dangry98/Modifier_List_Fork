# Copyright (C) 2019 Antti Tikka

# ***** BEGIN GPL LICENSE BLOCK *****
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
# ***** END GPL LICENSE BLOCK *****

import bpy

from .modules.operators.preferences_active_favourite_modifier_slot_set import UI_OT_ml_active_favourite_modifier_slot_set
from .modules.ui.modifiers_ui import ShowNodeGroupInModifiersList
from .modules.operators.modifier_remove import OBJECT_OT_ml_modifier_remove
from .modules.operators.preferences_modifier_defaults_reset import WM_OT_ml_modifier_defaults_reset
from .modules.operators.object_sync_all_modifiers_between_instances import OBJECT_OT_ml_sync_all_modifiers_between_instances
from .modules.operators.object_sync_active_modifier_between_instances import OBJECT_OT_ml_sync_active_modifier_between_instances
from .modules.operators.gizmo_object_add import OBJECT_OT_ml_gizmo_object_add
from .modules.operators.object_show_references_popup import OBJECT_OT_UnparentCustom
from .modules.ui.modifiers_ui import OBJECT_PT_ml_modifier_extras_for_popup
from .modules.operators.object_apply_all_modifiers import VIEW3D_OT_ml_apply_all_modifiers
from .modules.operators.preferences_active_favourite_modifier_move import UI_OT_ml_active_favourite_modifier_move_up
from .modules.operators.edit_mesh import EditmeshClear
from .modules.operators.geometry_nodes_attribute_search import OBJECT_OT_ml_geometry_nodes_attribute_search
from .modules.operators.modifier_apply import OBJECT_OT_ml_modifier_save_as_shapekey
from .modules.operators.object_toggle_all_modifier_panels import OBJECT_OT_ml_toggle_all_modifiers
from .modules.operators.object_smooth_shading_set import OBJECT_OT_ml_smooth_shading_set
from .modules.operators.gizmo_object_reset_transform import OBJECT_OT_ml_gizmo_object_reset_transform
from .modules.operators.collection_objects_smooth_shading_set import Collection_OT_ml_smooth_shading_set
from .modules.ui.modifiers_ui import OBJECT_PT_ml_modifier_extras_for_sidebar
from .modules.ui.modifiers_ui import (
    OBJECT_MT_ml_add_modifier_menu,
    OBJECT_MT_ml_modifier_add_edit,
    OBJECT_MT_ml_modifier_add_generate,
    OBJECT_MT_ml_modifier_add_deform,
    OBJECT_MT_ml_modifier_add_normals,
    OBJECT_MT_ml_modifier_add_physics,
    OBJECT_MT_ml_modifier_add,
)
from .modules.operators.modifier_add import OBJECT_OT_ml_modifier_add
from .modules.ui.attributes_ui import AtriOP
from .modules.operators.preferences_favourite_modifiers_configuration_popup import WM_OT_ml_favourite_modifiers_configuration_popup
from .modules.operators.gizmo_object_delete import OBJECT_OT_ml_gizmo_object_delete
from .modules.operators.object_toggle_all_modifiers import VIEW3D_OT_ml_toggle_all_modifiers
from .modules.operators.lattice_toggle_editmode_prop_editor import OBJECT_OT_ml_lattice_toggle_editmode_prop_editor
from .modules.operators.object_remove_all_modifiers import VIEW3D_OT_ml_remove_all_modifiers
from .modules.operators.modifier_bake import OBJECT_OT_ml_modifier_bake
from .modules.operators.object_select import OBJECT_OT_ml_select
from .modules.operators.modifier_list_mouse_hover_op import MouseHoverOp
from .modules.operators.modifier_apply import OBJECT_OT_ml_modifier_apply_as_shapekey
from .modules.operators.modifier_move_up import OBJECT_OT_ml_modifier_move_up
from .modules.operators.gizmo_object_child_set import OBJECT_OT_ml_gizmo_object_child_set
from .modules.ui.popup import VIEW3D_OT_ml_modifier_popup
from .modules.operators.collection_select_objects import COLLECTION_OT_ml_select_objects
from .modules.operators.lattice_toggle_editmode import OBJECT_OT_ml_lattice_toggle_editmode
from .modules.operators.object_show_references_popup import OBJECT_OT_ShowReferencesPopup
from .modules.operators.open_preferences_folder import OpenMLPreferencesFolder
from .modules.ui.modifiers_ui import OBJECT_UL_modifier_list
from .modules.ui.modifiers_ui import OBJECT_PT_ml_modifier_extras_for_properties_editor
from .modules.ui.modifiers_ui import OBJECT_PT_ml_gizmo_object_settings
from .modules.operators.preferences_sort_favorite_modifiers import WM_OT_ml_sort_favourite_modifiers
from .modules.operators.modifier_move_down import OBJECT_OT_ml_modifier_move_down
from .modules.operators.object_apply_all_modifiers import VIEW3D_OT_ml_apply_all_modifiers_multi_user_data_dialog
from .modules.operators.modifier_copy import OBJECT_OT_ml_modifier_copy
from .modules.operators.gizmo_object_toggle_visibility import OBJECT_OT_ml_gizmo_object_toggle_visibility
from .modules.operators.gizmo_object_parent_set import OBJECT_OT_ml_gizmo_object_parent_set
from .modules.operators.preferences_active_favourite_modifier_move import UI_OT_ml_active_favourite_modifier_move_down
from .modules.operators.object_pin import UI_OT_ml_object_pin
from .modules.operators.modifier_menu import OBJECT_OT_ml_modifier_add_from_menu
from .modules.operators.edit_mesh import EditmeshModifier
from .modules.operators.collection_objects_display_type_set import COLLECTION_OT_ml_objects_display_type_set
from .modules.ui.sidebar import VIEW3D_PT_ml_attributes
from .modules.operators.preferences_import import WM_OT_ml_preferences_import
from .modules.operators.preferences_favourite_modifier_toggle import UI_OT_ml_favourite_modifier_toggle
from .modules.operators.object_toggle_view_layer_visibility import OBJECT_OT_ml_toggle_visibility_on_view_layer
from .modules.operators.preferences_active_favourite_modifier_remove import WM_OT_ml_active_favourite_modifier_remove
from .modules.operators.modifier_search import OBJECT_OT_ml_add_modifier_from_search
from .modules.operators.modifier_apply import OBJECT_OT_ml_modifier_apply_multi_user_data_dialog
from .modules.operators.modifier_apply import OBJECT_OT_ml_modifier_apply
from .modules.ui.sidebar import VIEW3D_PT_ml_modifiers
from .modules.ui.sidebar import VIEW3D_PT_ml_vertex_groups
from .modules.preferences import Preferences
from .modules.ui.sidebar import update_sidebar_category
from .modules.ui.properties_editor import register_modifier_panel_ui, unregister_modifier_panel_ui
from .modules.preferences import register_ml_prefrences, unregister_ml_preferences
from .modules.ui.sidebar import unregister_sidebar_panels
from .modules.icons import register_icons, unregister_icons
from .modules.ui.sidebar import unregister_sidebar_icon, get_sidebar_icon
from .modules import asset_library_search
from .modules.asset_library_search import WM_OT_ml_rescan_asset_libraries
from .modules.properties import register_ml_properties, unregister_ml_properties, set_search_collection_items
from .keymap import register_keymap, unregister_keymap
from .modules.operators import edit_poly

all_classes = []

all_classes.extend([UI_OT_ml_active_favourite_modifier_slot_set,
ShowNodeGroupInModifiersList,
OBJECT_OT_ml_modifier_remove,
WM_OT_ml_modifier_defaults_reset,
OBJECT_OT_ml_sync_all_modifiers_between_instances,
OBJECT_OT_ml_sync_active_modifier_between_instances,
OBJECT_OT_ml_gizmo_object_add,
OBJECT_OT_UnparentCustom,
OBJECT_PT_ml_modifier_extras_for_popup,
VIEW3D_OT_ml_apply_all_modifiers,
UI_OT_ml_active_favourite_modifier_move_up,
EditmeshClear,
OBJECT_OT_ml_geometry_nodes_attribute_search,
OBJECT_OT_ml_modifier_save_as_shapekey,
OBJECT_OT_ml_toggle_all_modifiers,
OBJECT_OT_ml_smooth_shading_set,
OBJECT_OT_ml_gizmo_object_reset_transform,
Collection_OT_ml_smooth_shading_set,
OBJECT_PT_ml_modifier_extras_for_sidebar,
OBJECT_MT_ml_add_modifier_menu,
WM_OT_ml_rescan_asset_libraries,
OBJECT_MT_ml_modifier_add_edit,
OBJECT_MT_ml_modifier_add_generate,
OBJECT_MT_ml_modifier_add_deform,
OBJECT_MT_ml_modifier_add_normals,
OBJECT_MT_ml_modifier_add_physics,
OBJECT_MT_ml_modifier_add,
OBJECT_OT_ml_modifier_add,
AtriOP,
MouseHoverOp,
WM_OT_ml_favourite_modifiers_configuration_popup,
OBJECT_OT_ml_gizmo_object_delete,
VIEW3D_OT_ml_toggle_all_modifiers,
OBJECT_OT_ml_lattice_toggle_editmode_prop_editor,
VIEW3D_OT_ml_remove_all_modifiers,
OBJECT_OT_ml_modifier_bake,
OBJECT_OT_ml_select,
OBJECT_OT_ml_modifier_apply_as_shapekey,
OBJECT_OT_ml_modifier_move_up,
OBJECT_OT_ml_gizmo_object_child_set,
VIEW3D_OT_ml_modifier_popup,
COLLECTION_OT_ml_select_objects,
OBJECT_OT_ml_lattice_toggle_editmode,
OBJECT_OT_ShowReferencesPopup,
OpenMLPreferencesFolder,
OBJECT_UL_modifier_list,
OBJECT_PT_ml_modifier_extras_for_properties_editor,
OBJECT_PT_ml_gizmo_object_settings,
WM_OT_ml_sort_favourite_modifiers,
OBJECT_OT_ml_modifier_move_down,
VIEW3D_OT_ml_apply_all_modifiers_multi_user_data_dialog,
OBJECT_OT_ml_modifier_copy,
OBJECT_OT_ml_gizmo_object_toggle_visibility,
OBJECT_OT_ml_gizmo_object_parent_set,
UI_OT_ml_active_favourite_modifier_move_down,
UI_OT_ml_object_pin,
OBJECT_OT_ml_modifier_add_from_menu,
EditmeshModifier,
COLLECTION_OT_ml_objects_display_type_set,
VIEW3D_PT_ml_attributes,
WM_OT_ml_preferences_import,
UI_OT_ml_favourite_modifier_toggle,
OBJECT_OT_ml_toggle_visibility_on_view_layer,
WM_OT_ml_active_favourite_modifier_remove,
OBJECT_OT_ml_add_modifier_from_search,
OBJECT_OT_ml_modifier_apply_multi_user_data_dialog,
OBJECT_OT_ml_modifier_apply,
VIEW3D_PT_ml_modifiers,
VIEW3D_PT_ml_vertex_groups,
])

def register():
    for cls in all_classes:
        try:
            bpy.utils.register_class(cls)
        except ValueError:
            pass
    register_ml_properties()
    register_ml_prefrences()
    # The search lists depend on a preference, so fill them again now
    # that the preferences are registered and read.
    set_search_collection_items()
    # Find modifier assets in the asset libraries in the background.
    if (bpy.context.preferences.addons[__package__].preferences.search_asset_libraries
            and bpy.context.preferences.addons[__package__].preferences.show_geometry_nodes_assets):
        asset_library_search.scan()
    register_icons()
    register_modifier_panel_ui()
    update_sidebar_category()
    for cls in edit_poly.classes:
        bpy.utils.register_class(cls)
    edit_poly.register()
    register_keymap()

def unregister():
    asset_library_search.unregister()
    unregister_keymap()
    edit_poly.unregister()
    for cls in reversed(edit_poly.classes):
        bpy.utils.unregister_class(cls)
    unregister_modifier_panel_ui()
    unregister_sidebar_panels()
    unregister_ml_preferences()
    unregister_icons()
    unregister_ml_properties()
    unregister_sidebar_icon()
    for cls in reversed(all_classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
