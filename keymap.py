import bpy
addon_keymaps = []

def register_keymap():
    """Registers the keymap.
    """
    wm = bpy.context.window_manager

    if wm.keyconfigs.addon:
        km = wm.keyconfigs.addon.keymaps.new(name='3D View', space_type='VIEW_3D')
        kmi = km.keymap_items.new("view3d.modifier_popup", 'SPACE', 'PRESS', alt=True)
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        kmi = km.keymap_items.new("object.ml_modifier_add_from_search", 'W', 'PRESS', ctrl=True)
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        # Modifier List's Add Modifier menu instead of Blender's, so the
        # user's modifier defaults are used.
        kmi = km.keymap_items.new("wm.call_menu", 'A', 'PRESS', shift=True)
        kmi.properties.name = "OBJECT_MT_ml_modifier_add"
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        kmi = km.keymap_items.new("object.ml_modifier_copy", 'C', 'PRESS', ctrl=True)
        kmi.properties.copy = True
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        kmi = km.keymap_items.new("object.ml_modifier_copy", 'V', 'PRESS', ctrl=True)
        kmi.properties.past = True
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        kmi = km.keymap_items.new("object.ml_mouse_hover_op", 'A', 'PRESS', ctrl=True)
        kmi.properties.type = 'apply modifier'
        addon_keymaps.append((km, kmi))

        km = wm.keyconfigs.addon.keymaps.new(name='Property Editor', space_type='PROPERTIES')
        kmi = km.keymap_items.new("object.ml_mouse_hover_op", 'X', 'PRESS', ctrl=True)
        kmi.properties.type = 'remove modifier'
        addon_keymaps.append((km, kmi))

        # Edit Poly: Tab edits the active Edit Poly modifier. The operator's
        # poll fails otherwise, so Blender's own Tab still runs.
        if bpy.app.version >= (5, 2, 0):
            km = wm.keyconfigs.addon.keymaps.new(name='Object Mode')
            kmi = km.keymap_items.new("object.ml_edit_poly_tab", 'TAB', 'PRESS')
            addon_keymaps.append((km, kmi))


def unregister_keymap():
    """Unregisters the keymap.
    """
    for km, kmi in addon_keymaps:
        km.keymap_items.remove(kmi)
    addon_keymaps.clear()
    


