import bpy


BLENDER_VERSION_MAJOR_POINT_MINOR = float(bpy.app.version_string[0:4].strip("."))

_mods_enum = bpy.types.Modifier.bl_rna.properties['type'].enum_items
# There's' a modifier called "Surface" which needs to be filtered out
# because it's not meant to be seen by users.
auto_smooth = ('Auto Smooth', 'MOD_EDGESPLIT', 'AUTO_SMOOTH')
# The "Freeze Mesh" entry was called "Edit Mesh" (and briefly "Freeze Modifiers")
# before. The 'EDIT_MESH'
# identifier, the operator idnames and the stored object properties keep the
# old naming so existing .blend files, keymaps and preferences keep working.
FREEZE_MESH_NAME = "Freeze Mesh"
FREEZE_MESH_LEGACY_NAMES = ("Edit Mesh", "Freeze Modifiers")
FREEZE_MESH_NODE_GROUP_NAMES = (FREEZE_MESH_NAME,) + FREEZE_MESH_LEGACY_NAMES


def is_freeze_mesh_node_group(node_group):
    """True for the node group used by the Freeze Mesh modifier,
    including node groups created under the old "Edit Mesh" or "Freeze Modifiers" names.
    """
    if node_group is None:
        return False
    return any(name in node_group.name for name in FREEZE_MESH_NODE_GROUP_NAMES)


def is_freeze_mesh_modifier(mod):
    return mod.type == 'NODES' and is_freeze_mesh_node_group(mod.node_group)


edit_mesh = (FREEZE_MESH_NAME, 'EDITMODE_HLT', 'EDIT_MESH')
# Edit Poly is a Geometry Nodes based pseudo modifier (see operators/edit_poly.py)
edit_poly = ('Edit Poly', 'MESH_DATA', 'EDIT_POLY')
_mods =[(mod.name, mod.icon, mod.identifier) for mod in _mods_enum
                                   if mod.name != "Surface" and "GREASE_PENCIL" not in mod.identifier]
_mods.insert(next(_mods.index(mod) for mod in _mods if mod[0] == "Array"), auto_smooth)
_mods.insert(next(_mods.index(mod) for mod in _mods if mod[0] == "Array"), edit_mesh)
if bpy.app.version >= (5, 2, 0):
    _mods.insert(next(_mods.index(mod) for mod in _mods if mod[0] == "Array"), edit_poly)

ALL_MODIFIERS_NAMES_ICONS_TYPES = _mods

# === All modifier by categories ===
# Matched by identifier, so renaming the entries doesn't break the categories
_edit_end = next(_mods.index(mod) + 1 for mod in reversed(_mods) if mod[2] in {"EDIT_MESH", "EDIT_POLY"})
_gen_start = next(_mods.index(mod) for mod in _mods if mod[0] == "Array")
_gen_end = next(_mods.index(mod) + 1 for mod in _mods if mod[0] == "Wireframe")
_def_start = next(_mods.index(mod) for mod in _mods if mod[0] == "Armature")
_def_end = next(_mods.index(mod) + 1 for mod in _mods if mod[0] == "Wave")
_sim_start = next(_mods.index(mod) for mod in _mods if mod[0] == "Cloth")
_sim_end = next(_mods.index(mod) + 1 for mod in _mods if mod[0] == "Soft Body")

ALL_EDIT_NAMES_ICONS_TYPES = [mod for mod in _mods[0:_edit_end]]
ALL_GENERATE_NAMES_ICONS_TYPES = [mod for mod in _mods[_gen_start:_gen_end]]
ALL_DEFORM_NAMES_ICONS_TYPES = [mod for mod in _mods[_def_start:_def_end]]
ALL_SIMULATE_NAMES_ICONS_TYPES = [mod for mod in _mods[_sim_start:_sim_end]]

# === Mesh modifiers by categories ===
# Modifiers that don't apply to meshes need to be filtered out

MESH_EDIT_NAMES_ICONS_TYPES = ALL_EDIT_NAMES_ICONS_TYPES
MESH_GENERATE_NAMES_ICONS_TYPES = [mod for mod in ALL_GENERATE_NAMES_ICONS_TYPES
                                   if mod[0] != "Mesh to Volume"]
MESH_DEFORM_NAMES_ICONS_TYPES = [mod for mod in ALL_DEFORM_NAMES_ICONS_TYPES
                                 if mod[0] != "Volume Displace"]
MESH_SIMULATE_NAMES_ICONS_TYPES = ALL_SIMULATE_NAMES_ICONS_TYPES

MESH_ALL_NAMES_ICONS_TYPES = (
    MESH_EDIT_NAMES_ICONS_TYPES
    + MESH_GENERATE_NAMES_ICONS_TYPES
    + MESH_DEFORM_NAMES_ICONS_TYPES
    + MESH_SIMULATE_NAMES_ICONS_TYPES
)

# === Curve, surface and text modifiers by categories ===
CURVE_SURFACE_TEXT_EDIT_NAMES_ICONS_TYPES = [
    ('Mesh Cache', 'MOD_MESHDEFORM', 'MESH_CACHE'),
    ('Mesh Sequence Cache', 'MOD_MESHDEFORM', 'MESH_SEQUENCE_CACHE'),
    ('Auto Smooth', 'MOD_EDGESPLIT', 'AUTO_SMOOTH'),
]

CURVE_TEXT_GENERATE_NAMES_ICONS_TYPES = [
    ('Array', 'MOD_ARRAY', 'ARRAY'),
    ('Bevel', 'MOD_BEVEL', 'BEVEL'),
    ('Build', 'MOD_BUILD', 'BUILD'),
    ('Decimate', 'MOD_DECIM', 'DECIMATE'),
    ('Edge Split', 'MOD_EDGESPLIT', 'EDGE_SPLIT'),
    ('Mirror', 'MOD_MIRROR', 'MIRROR'),
    ('Remesh', 'MOD_REMESH', 'REMESH'),
    ('Screw', 'MOD_SCREW', 'SCREW'),
    ('Solidify', 'MOD_SOLIDIFY', 'SOLIDIFY'),
    ('Subdivision Surface', 'MOD_SUBSURF', 'SUBSURF'),
    ('Triangulate', 'MOD_TRIANGULATE', 'TRIANGULATE'),
    ('Weld', 'AUTOMERGE_OFF', 'WELD')
]

if BLENDER_VERSION_MAJOR_POINT_MINOR >= 3.3:
    CURVE_TEXT_GENERATE_NAMES_ICONS_TYPES.insert(5, ('Geometry Nodes', 'GEOMETRY_NODES', 'NODES'))
elif BLENDER_VERSION_MAJOR_POINT_MINOR >= 3.0:
    CURVE_TEXT_GENERATE_NAMES_ICONS_TYPES.insert(5, ('Geometry Nodes', 'NODETREE', 'NODES'))

SURFACE_GENERATE_NAMES_ICONS_TYPES = [
    ('Array', 'MOD_ARRAY', 'ARRAY'),
    ('Bevel', 'MOD_BEVEL', 'BEVEL'),
    ('Build', 'MOD_BUILD', 'BUILD'),
    ('Decimate', 'MOD_DECIM', 'DECIMATE'),
    ('Edge Split', 'MOD_EDGESPLIT', 'EDGE_SPLIT'),
    ('Mirror', 'MOD_MIRROR', 'MIRROR'),
    ('Remesh', 'MOD_REMESH', 'REMESH'),
    ('Screw', 'MOD_SCREW', 'SCREW'),
    ('Solidify', 'MOD_SOLIDIFY', 'SOLIDIFY'),
    ('Subdivision Surface', 'MOD_SUBSURF', 'SUBSURF'),
    ('Triangulate', 'MOD_TRIANGULATE', 'TRIANGULATE'),
    ('Weld', 'AUTOMERGE_OFF', 'WELD')
]

CURVE_SURFACE_TEXT_DEFORM_NAMES_ICONS_TYPES = [
    ('Armature', 'MOD_ARMATURE', 'ARMATURE'),
    ('Cast', 'MOD_CAST', 'CAST'),
    ('Curve', 'MOD_CURVE', 'CURVE'),
    ('Hook', 'HOOK', 'HOOK'),
    ('Lattice', 'MOD_LATTICE', 'LATTICE'),
    ('Mesh Deform', 'MOD_MESHDEFORM', 'MESH_DEFORM'),
    ('Shrinkwrap', 'MOD_SHRINKWRAP', 'SHRINKWRAP'),
    ('Simple Deform', 'MOD_SIMPLEDEFORM', 'SIMPLE_DEFORM'),
    ('Smooth', 'MOD_SMOOTH', 'SMOOTH'),
    ('Warp', 'MOD_WARP', 'WARP'),
    ('Wave', 'MOD_WAVE', 'WAVE')
]

CURVE_SURFACE_TEXT_SIMULATE_NAMES_ICONS_TYPES = [
    ('Soft Body', 'MOD_SOFT', 'SOFT_BODY')
]

CURVE_TEXT_ALL_NAMES_ICONS_TYPES = (
    CURVE_SURFACE_TEXT_EDIT_NAMES_ICONS_TYPES
    + CURVE_TEXT_GENERATE_NAMES_ICONS_TYPES
    + CURVE_SURFACE_TEXT_DEFORM_NAMES_ICONS_TYPES
    + CURVE_SURFACE_TEXT_SIMULATE_NAMES_ICONS_TYPES
)

SURFACE_ALL_NAMES_ICONS_TYPES = (
    CURVE_SURFACE_TEXT_EDIT_NAMES_ICONS_TYPES
    + SURFACE_GENERATE_NAMES_ICONS_TYPES
    + CURVE_SURFACE_TEXT_DEFORM_NAMES_ICONS_TYPES
    + CURVE_SURFACE_TEXT_SIMULATE_NAMES_ICONS_TYPES
)

# === Curves modifiers by categories ===
if BLENDER_VERSION_MAJOR_POINT_MINOR >= 3.3:
    CURVES_GENERATE_NAMES_ICONS_TYPES = (
        ("Geometry Nodes", 'GEOMETRY_NODES', 'NODES'),
    )
else:
    CURVES_GENERATE_NAMES_ICONS_TYPES = (
        ("Geometry Nodes", 'NODETREE', 'NODES'),
    )

CURVES_ALL_NAMES_ICONS_TYPES = CURVES_GENERATE_NAMES_ICONS_TYPES

# === Lattice modifiers by categories ===
LATTICE_EDIT_NAMES_ICONS_TYPES = (
    ('Mesh Cache', 'MOD_MESHDEFORM', 'MESH_CACHE'),
)

LATTICE_DEFORM_NAMES_ICONS_TYPES = (
    ('Armature', 'MOD_ARMATURE', 'ARMATURE'),
    ('Cast', 'MOD_CAST', 'CAST'),
    ('Curve', 'MOD_CURVE', 'CURVE'),
    ('Hook', 'HOOK', 'HOOK'),
    ('Lattice', 'MOD_LATTICE', 'LATTICE'),
    ('Mesh Deform', 'MOD_MESHDEFORM', 'MESH_DEFORM'),
    ('Shrinkwrap', 'MOD_SHRINKWRAP', 'SHRINKWRAP'),
    ('Simple Deform', 'MOD_SIMPLEDEFORM', 'SIMPLE_DEFORM'),
    ('Warp', 'MOD_WARP', 'WARP'),
    ('Wave', 'MOD_WAVE', 'WAVE'),
)

LATTICE_SIMULATE_NAMES_ICONS_TYPES = (
    ('Soft Body', 'MOD_SOFT', 'SOFT_BODY'),
)

LATTICE_ALL_NAMES_ICONS_TYPES = (
    LATTICE_EDIT_NAMES_ICONS_TYPES
    + LATTICE_DEFORM_NAMES_ICONS_TYPES
    + LATTICE_SIMULATE_NAMES_ICONS_TYPES
)

# === Point Cloud modifiers by categories ===
if BLENDER_VERSION_MAJOR_POINT_MINOR >= 3.3:
    POINTCLOUD_GENERATE_NAMES_ICONS_TYPES = (
        ("Geometry Nodes", 'GEOMETRY_NODES', 'NODES'),
    )
else:
    POINTCLOUD_GENERATE_NAMES_ICONS_TYPES = (
        ("Geometry Nodes", 'NODETREE', 'NODES'),
    )

POINTCLOUD_ALL_NAMES_ICONS_TYPES = (
    POINTCLOUD_GENERATE_NAMES_ICONS_TYPES
)

# === Empty modifiers by categories ===
# Empties can have geometry nodes modifiers from Blender 5.2.
if BLENDER_VERSION_MAJOR_POINT_MINOR >= 5.2:
    EMPTY_GENERATE_NAMES_ICONS_TYPES = (
        ("Geometry Nodes", 'GEOMETRY_NODES', 'NODES'),
    )
else:
    EMPTY_GENERATE_NAMES_ICONS_TYPES = ()

EMPTY_ALL_NAMES_ICONS_TYPES = EMPTY_GENERATE_NAMES_ICONS_TYPES

# === Volume modifiers by categories ===
VOLUME_GENERATE_NAMES_ICONS_TYPES = (
    ('Mesh to Volume', 'VOLUME_DATA', 'MESH_TO_VOLUME'),
)

VOLUME_DEFORM_NAMES_ICONS_TYPES = (
    ('Volume Displace', 'VOLUME_DATA', 'VOLUME_DISPLACE'),
)

VOLUME_ALL_NAMES_ICONS_TYPES = (
    VOLUME_GENERATE_NAMES_ICONS_TYPES
    + VOLUME_DEFORM_NAMES_ICONS_TYPES
)


# === Geometry nodes modifier assets ===
# Object types that can have a geometry nodes modifier (and so can show
# geometry nodes modifier assets in the add menu).
GEOMETRY_NODES_SUPPORTED_OBJECT_TYPES = {
    'MESH', 'CURVE', 'CURVES', 'FONT', 'VOLUME', 'POINTCLOUD'
}
if BLENDER_VERSION_MAJOR_POINT_MINOR >= 5.2:
    GEOMETRY_NODES_SUPPORTED_OBJECT_TYPES.add('EMPTY')

# Essentials assets that Blender (5.0+) lists in its own Generate menu
# next to the built-in modifiers, as (name, icon). Blender skips the
# essentials when drawing the Generate catalog and adds these by hand,
# so do the same here.
if BLENDER_VERSION_MAJOR_POINT_MINOR >= 5.0:
    ESSENTIALS_GENERATE_ASSETS = (
        ("Array", 'MOD_ARRAY'),
        ("Curve to Tube", 'MOD_CURVE_TO_TUBE'),
        ("Scatter on Surface", 'MOD_SCATTER_ON_SURFACE'),
    )
else:
    ESSENTIALS_GENERATE_ASSETS = ()

# Prefix of the value (in place of a modifier type) of an essentials
# geometry nodes modifier asset, followed by the asset's name.
ESSENTIALS_ASSET_PREFIX = "ESSENTIALS_ASSET:"

# Essentials assets can be favourites. They're stored with this suffix,
# because a favourite named just "Array" is the built-in modifier.
ASSET_FAVOURITE_SUFFIX = " (Asset)"

# Favourite name, icon and value of the essentials assets.
ESSENTIALS_ASSET_FAVOURITES = tuple(
    (name + ASSET_FAVOURITE_SUFFIX, icon, ESSENTIALS_ASSET_PREFIX + name)
    for name, icon in ESSENTIALS_GENERATE_ASSETS
)

# Object types whose Generate menu gets ESSENTIALS_GENERATE_ASSETS.
# Blender also lists them for surfaces, but surfaces can't have a
# geometry nodes modifier, so they're left out here.
ESSENTIALS_GENERATE_OBJECT_TYPES = {'MESH', 'CURVE', 'FONT'}

# Built-in modifiers that have a geometry nodes asset replacement. These
# get a "(Legacy)" suffix in menus when assets are shown, like Blender.
LEGACY_MODIFIER_TYPES = {'ARRAY'} if ESSENTIALS_GENERATE_ASSETS else set()


# === Don't support show_in_editmode ===
DONT_SUPPORT_SHOW_IN_EDITMODE = {
    'MESH_SEQUENCE_CACHE',
    'BUILD',
    'DECIMATE',
    'MULTIRES',
    'CLOTH',
    'COLLISION',
    'DYNAMIC_PAINT',
    'EXPLODE',
    'FLUID_SIMULATION',
    'PARTICLE_SYSTEM',
    'SMOKE',
    'SOFT_BODY',
    'VOLUME_TO_MESH',
    'MESH_TO_VOLUME',
    'VOLUME_DISPLACE'
}

# === Support show_on_cage ===
_deform_mods = {mod for _, _, mod in ALL_DEFORM_NAMES_ICONS_TYPES}
_other_show_on_cage_mods = {
    'DATA_TRANSFER',
    'NORMAL_EDIT',
    'WEIGHTED_NORMAL',
    'UV_PROJECT',
    'VERTEX_WEIGHT_EDIT',
    'VERTEX_WEIGHT_MIX',
    'VERTEX_WEIGHT_PROXIMITY',
    'ARRAY',
    'EDGE_SPLIT',
    'MASK',
    'MIRROR',
    'SOLIDIFY',
    'SUBSURF',
    'TRIANGULATE',
    'WELD',
    'NODES',
}
SUPPORT_SHOW_ON_CAGE = _deform_mods.union(_other_show_on_cage_mods)

# === Support use_apply_on_spline ===
SUPPORT_USE_APPLY_ON_SPLINE = {
    'ARMATURE',
    'CAST',
    'CURVE',
    'LATTICE',
    'SHRINKWRAP',
    'SIMPLE_DEFORM',
    'SMOOTH',
    'WARP',
    'WAVE',
}

# === Support apply_as_shape_key ===
_deform_mods = {mod for name, icon, mod in ALL_DEFORM_NAMES_ICONS_TYPES}
_other_shape_key_mods = {'CLOTH', 'SOFT_BODY', 'MESH_CACHE'}
SUPPORT_APPLY_AS_SHAPE_KEY = _deform_mods.union(_other_shape_key_mods)

# === Don't support copy ===
DONT_SUPPORT_COPY = {
    'CLOTH',
    'COLLISION',
    'DYNAMIC_PAINT',
    'FLUID',  # From 2.82 onwards
    'FLUID_SIMULATION',  # Before 2.82
    'PARTICLE_SYSTEM',
    'SMOKE',  # Before 2.82
    'SOFT_BODY'
}

# === Have the ability to use an object to define the center of the effect ===
HAVE_GIZMO_PROPERTY = {
    'NORMAL_EDIT': "target",
    'VERTEX_WEIGHT_PROXIMITY': "target",
    'ARRAY': "offset_object",
    'MIRROR': "mirror_object",
    'SCREW': "object",
    'CAST': "object",
    'HOOK': "object",
    'LATTICE': "object",
    'SIMPLE_DEFORM': "origin",
    'WAVE': "start_position_object"
}
