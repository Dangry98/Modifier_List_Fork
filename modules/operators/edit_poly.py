"""Edit Poly modifier (Blender 5.2+).

A non-destructive "Edit Poly" style modifier, inspired by 3ds Max's Edit Poly
and by RARA's Edit Poly Modifier add-on.

How it works
------------
* The modifier is a Geometry Nodes modifier using the "ML Edit Poly" node group.
* The result of the modifiers above it ("upstream") is baked once into a
  hidden *cache object*. The cache object is not linked to any scene; it is
  only referenced by the modifier's "Cache" input, so it doesn't clutter the
  outliner.
* The node group outputs the cache mesh instead of the upstream mesh, so every
  edit made to the cache shows up in the stack, and modifiers below it keep
  working on the edited mesh.
* Each cache vertex stores its upstream index and baked position as point
  attributes. With "Follow Upstream" on, vertex movement of the upstream
  modifiers (e.g. changing a Displace strength) is added on top of the edits,
  as long as the upstream vertex count stays the same.
* "Edit" links the cache object into the scene, puts it on top of the source
  object and enters Edit Mode on it. Leaving Edit Mode (Tab) ends the session
  and unlinks the cache again.
"""

import bpy
import numpy as np

from ... import __package__ as base_package

MIN_BLENDER_VERSION = (5, 2, 0)

NODE_GROUP_NAME = "ML Edit Poly"
# Bump when the node group layout changes. Older groups are rebuilt and the
# modifiers using them moved over (see upgrade_node_groups).
NODE_GROUP_VERSION = 2
PROP_NG_VERSION = "ml_edit_poly_version"
MODIFIER_NAME = "Edit Poly"
CACHE_SUFFIX = "_EditPolyCache"

# Interface socket names (identifiers are looked up from these)
SOCKET_CACHE = "Cache"
SOCKET_FOLLOW = "Follow Upstream"
SOCKET_UP_COUNT = "Upstream Points"

# Point attributes written on the cache mesh
ATTR_IDX = "ml_ep_idx"      # INT: upstream vertex index
ATTR_POS = "ml_ep_pos"      # FLOAT_VECTOR: upstream position at bake time
ATTR_BASE = "ml_ep_base"    # BOOLEAN: vertex comes from upstream

# Custom properties on the cache object
PROP_IS_CACHE = "ml_edit_poly_cache"
PROP_SESSION_SOURCE = "ml_edit_poly_session_source"
PROP_SESSION_MOD = "ml_edit_poly_session_modifier"
PROP_SESSION_SRC_HIDDEN = "ml_edit_poly_session_source_hidden"

# Names of cache objects with an active edit session (fast path for handler)
_active_sessions = set()


def is_supported_version():
    return bpy.app.version >= MIN_BLENDER_VERSION


# Node group
# ======================================================================

def _build_node_group():
    ng = bpy.data.node_groups.new(NODE_GROUP_NAME, 'GeometryNodeTree')
    try:
        _fill_node_group(ng)
    except Exception:
        bpy.data.node_groups.remove(ng)
        raise
    ng[PROP_NG_VERSION] = NODE_GROUP_VERSION
    return ng


def _fill_node_group(ng):
    ng.is_modifier = True
    ng.description = "Modifier List: Edit Poly. Outputs the edited cache mesh"

    iface = ng.interface
    iface.new_socket("Geometry", in_out='INPUT', socket_type='NodeSocketGeometry')
    cache_sock = iface.new_socket(SOCKET_CACHE, in_out='INPUT', socket_type='NodeSocketObject')
    cache_sock.description = "Object that holds the edited mesh"
    # Managed by the add-on, so not shown in Blender's own modifier panel
    cache_sock.hide_in_modifier = True
    follow = iface.new_socket(SOCKET_FOLLOW, in_out='INPUT', socket_type='NodeSocketBool')
    follow.default_value = True
    follow.description = ("Add vertex movement of the modifiers above on top of the edits. "
                          "Only works while their vertex count is unchanged")
    count = iface.new_socket(SOCKET_UP_COUNT, in_out='INPUT', socket_type='NodeSocketInt')
    count.default_value = 0
    count.min_value = 0
    count.description = "Upstream vertex count at bake time"
    count.hide_in_modifier = True
    iface.new_socket("Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')

    nodes, links = ng.nodes, ng.links

    def node(type_, loc, **attrs):
        n = nodes.new(type_)
        n.location = loc
        for k, v in attrs.items():
            setattr(n, k, v)
        return n

    gin = node("NodeGroupInput", (-1200, 0))
    gout = node("NodeGroupOutput", (800, 0))

    obj_info = node("GeometryNodeObjectInfo", (-900, 200), transform_space='ORIGINAL')
    links.new(gin.outputs[SOCKET_CACHE], obj_info.inputs["Object"])

    attr_idx = node("GeometryNodeInputNamedAttribute", (-900, -100), data_type='INT')
    attr_idx.inputs["Name"].default_value = ATTR_IDX
    attr_pos = node("GeometryNodeInputNamedAttribute", (-900, -260), data_type='FLOAT_VECTOR')
    attr_pos.inputs["Name"].default_value = ATTR_POS
    attr_base = node("GeometryNodeInputNamedAttribute", (-900, -420), data_type='BOOLEAN')
    attr_base.inputs["Name"].default_value = ATTR_BASE

    # Upstream position of the vertex this cache vertex was baked from
    position = node("GeometryNodeInputPosition", (-900, -580))
    sample = node("GeometryNodeSampleIndex", (-600, -200), data_type='FLOAT_VECTOR', domain='POINT')
    links.new(gin.outputs[0], sample.inputs["Geometry"])
    links.new(position.outputs[0], sample.inputs["Value"])
    links.new(attr_idx.outputs["Attribute"], sample.inputs["Index"])

    delta = node("ShaderNodeVectorMath", (-350, -200), operation='SUBTRACT')
    links.new(sample.outputs[0], delta.inputs[0])
    links.new(attr_pos.outputs["Attribute"], delta.inputs[1])

    # Only follow while the upstream vertex count matches the bake
    up_size = node("GeometryNodeAttributeDomainSize", (-600, -500), component='MESH')
    links.new(gin.outputs[0], up_size.inputs["Geometry"])
    same_count = node("FunctionNodeCompare", (-350, -500), data_type='INT', operation='EQUAL')
    links.new(up_size.outputs["Point Count"], same_count.inputs[0])
    links.new(gin.outputs[SOCKET_UP_COUNT], same_count.inputs[1])

    and_a = node("FunctionNodeBooleanMath", (-150, -420), operation='AND')
    links.new(gin.outputs[SOCKET_FOLLOW], and_a.inputs[0])
    links.new(same_count.outputs[0], and_a.inputs[1])
    and_b = node("FunctionNodeBooleanMath", (50, -420), operation='AND')
    links.new(and_a.outputs[0], and_b.inputs[0])
    links.new(attr_base.outputs["Attribute"], and_b.inputs[1])

    set_pos = node("GeometryNodeSetPosition", (250, 100))
    links.new(obj_info.outputs["Geometry"], set_pos.inputs["Geometry"])
    links.new(and_b.outputs[0], set_pos.inputs["Selection"])
    links.new(delta.outputs[0], set_pos.inputs["Offset"])

    # No cache (or an empty one): pass the upstream geometry through
    cache_size = node("GeometryNodeAttributeDomainSize", (250, 350), component='MESH')
    links.new(obj_info.outputs["Geometry"], cache_size.inputs["Geometry"])
    has_cache = node("FunctionNodeCompare", (450, 350), data_type='INT', operation='GREATER_THAN')
    links.new(cache_size.outputs["Point Count"], has_cache.inputs[0])
    has_cache.inputs[1].default_value = 0

    switch = node("GeometryNodeSwitch", (600, 0), input_type='GEOMETRY')
    links.new(has_cache.outputs[0], switch.inputs["Switch"])
    links.new(gin.outputs[0], switch.inputs["False"])
    links.new(set_pos.outputs[0], switch.inputs["True"])
    links.new(switch.outputs[0], gout.inputs[0])


def is_edit_poly_node_group(ng):
    # The version property survives renaming; the name check covers groups
    # made before the property existed.
    return ng is not None and (PROP_NG_VERSION in ng or ng.name.startswith(NODE_GROUP_NAME))


def is_edit_poly_modifier(mod):
    return mod is not None and mod.type == 'NODES' and is_edit_poly_node_group(mod.node_group)


def _is_current_node_group(ng):
    return (ng.library is None and ng.get(PROP_NG_VERSION) == NODE_GROUP_VERSION
            and all(_group_socket(ng, name) for name in (SOCKET_CACHE, SOCKET_FOLLOW, SOCKET_UP_COUNT)))


def _group_socket(ng, name):
    for item in ng.interface.items_tree:
        if item.item_type == 'SOCKET' and item.in_out == 'INPUT' and item.name == name:
            return item
    return None


def _find_current_node_group():
    for ng in bpy.data.node_groups:
        if is_edit_poly_node_group(ng) and _is_current_node_group(ng):
            return ng
    return None


def get_node_group():
    """Return the current node group. Older or broken versions are replaced
    and the modifiers using them are moved to the new one."""
    ng = _find_current_node_group()
    if ng is None:
        ng = _build_node_group()
        upgrade_node_groups(ng)
    return ng


def upgrade_node_groups(new_ng=None):
    """Move Edit Poly modifiers from outdated node groups to the current one."""
    outdated = [ng for ng in bpy.data.node_groups
                if is_edit_poly_node_group(ng) and not _is_current_node_group(ng)
                and ng.library is None]
    if not outdated:
        return
    if new_ng is None:
        new_ng = _find_current_node_group() or _build_node_group()
    for ob in bpy.data.objects:
        if ob.library is not None:
            continue
        for mod in ob.modifiers:
            if mod.type != 'NODES' or mod.node_group not in outdated:
                continue
            values = {name: _read_input_safe(mod, name)
                      for name in (SOCKET_CACHE, SOCKET_FOLLOW, SOCKET_UP_COUNT)}
            mod.node_group = new_ng
            for name, value in values.items():
                if value is not None:
                    set_input(mod, name, value)
    for ng in outdated:
        if ng.users == 0:
            bpy.data.node_groups.remove(ng)
    if NODE_GROUP_NAME not in bpy.data.node_groups:
        new_ng.name = NODE_GROUP_NAME


# Modifier input access (Blender 5.2 "properties.inputs" API)
# ======================================================================

def _socket_identifier(mod, name):
    item = _group_socket(mod.node_group, name) if mod.node_group else None
    return item.identifier if item else None


def get_input(mod, name):
    ident = _socket_identifier(mod, name)
    if ident is None:
        return None
    return getattr(mod.properties.inputs, ident).value


def _read_input_safe(mod, name):
    try:
        return get_input(mod, name)
    except (AttributeError, TypeError):
        return None


def set_input(mod, name, value):
    ident = _socket_identifier(mod, name)
    if ident is not None:
        getattr(mod.properties.inputs, ident).value = value
        if name == SOCKET_CACHE:
            # Setting an object input from Python doesn't rebuild the depsgraph
            # relations, so a cache not linked to any scene would never be
            # evaluated. Re-assigning the node group rebuilds them and keeps
            # the input values.
            mod.node_group = mod.node_group
        # Setting the value from Python doesn't tag the object for re-evaluation
        mod.id_data.update_tag()


def get_cache(mod):
    cache = get_input(mod, SOCKET_CACHE)
    return cache if cache is not None and cache.type == 'MESH' else None


def get_active_modifier(ob):
    if ob is None or not ob.modifiers:
        return None
    index = getattr(ob, "ml_modifier_active_index", -1)
    if 0 <= index < len(ob.modifiers):
        return ob.modifiers[index]
    return ob.modifiers.active


# Baking
# ======================================================================

def _write_cache_attributes(mesh):
    for name in (ATTR_IDX, ATTR_POS, ATTR_BASE):
        attr = mesh.attributes.get(name)
        if attr is not None:
            mesh.attributes.remove(attr)

    n = len(mesh.vertices)
    co = np.empty(n * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", co)

    mesh.attributes.new(ATTR_IDX, 'INT', 'POINT').data.foreach_set(
        "value", np.arange(n, dtype=np.int32))
    mesh.attributes.new(ATTR_POS, 'FLOAT_VECTOR', 'POINT').data.foreach_set("vector", co)
    mesh.attributes.new(ATTR_BASE, 'BOOLEAN', 'POINT').data.foreach_set(
        "value", np.ones(n, dtype=bool))


def ensure_cache_attributes(mesh, up_count):
    """Restore the bookkeeping attributes if the user deleted them.

    With an unchanged vertex count the indices still line up, so the current
    positions become the new reference. Otherwise no vertex can be matched to
    upstream, so all of them stop following instead of jumping.
    """
    if all(name in mesh.attributes for name in (ATTR_IDX, ATTR_POS, ATTR_BASE)):
        return
    _write_cache_attributes(mesh)
    if len(mesh.vertices) != up_count:
        mesh.attributes[ATTR_BASE].data.foreach_set(
            "value", np.zeros(len(mesh.vertices), dtype=bool))


def sync_materials(ob, mesh):
    """Give the cache mesh the source object's material slots, so material
    indices map to the same materials as on the source."""
    materials = [slot.material for slot in ob.material_slots]
    if list(mesh.materials) == materials:
        return
    mesh.materials.clear()
    for mat in materials:
        mesh.materials.append(mat)


def bake_upstream(context, ob, mod):
    """Evaluate the stack above mod and store it in the modifier's cache."""
    mod_index = ob.modifiers.find(mod.name)
    saved = []
    for m in ob.modifiers[mod_index:]:
        saved.append((m, m.show_viewport))
        m.show_viewport = False

    try:
        depsgraph = context.evaluated_depsgraph_get()
        depsgraph.update()
        ob_eval = ob.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(
            ob_eval, preserve_all_data_layers=True, depsgraph=depsgraph)
    finally:
        for m, state in saved:
            m.show_viewport = state

    _write_cache_attributes(mesh)
    sync_materials(ob, mesh)

    cache = get_cache(mod)
    if cache is None:
        cache = bpy.data.objects.new(ob.name + CACHE_SUFFIX, mesh)
        cache[PROP_IS_CACHE] = True
        set_input(mod, SOCKET_CACHE, cache)
    else:
        old = cache.data
        cache.data = mesh
        if old.users == 0:
            bpy.data.meshes.remove(old)
    mesh.name = cache.name

    set_input(mod, SOCKET_UP_COUNT, len(mesh.vertices))
    return cache


def _modifiers_using_cache(cache):
    result = []
    for ob in bpy.data.objects:
        for m in ob.modifiers:
            if is_edit_poly_modifier(m) and get_input(m, SOCKET_CACHE) == cache:
                result.append((ob, m))
    return result


def remove_cache_if_unused(cache):
    """Delete a cache object and its mesh once no Edit Poly modifier uses it."""
    if cache is None or cache.name not in bpy.data.objects:
        return
    if _modifiers_using_cache(cache):
        return
    _active_sessions.discard(cache.name)
    mesh = cache.data
    bpy.data.objects.remove(cache)
    if mesh is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)


def make_cache_single_user(ob, mod):
    """Duplicated objects share the cache. Give mod its own copy before editing."""
    cache = get_cache(mod)
    if cache is None:
        return None
    if len(_modifiers_using_cache(cache)) <= 1:
        return cache
    new_cache = cache.copy()
    new_cache.data = cache.data.copy()
    new_cache.name = ob.name + CACHE_SUFFIX
    new_cache.data.name = new_cache.name
    set_input(mod, SOCKET_CACHE, new_cache)
    return new_cache


# Edit session
# ======================================================================

def session_error(context, ob):
    """Reason the object can't be edited with Edit Poly, or None."""
    if ob.library is not None or ob.override_library is not None:
        return "Can't edit a linked or overridden object"
    if not ob.visible_get(view_layer=context.view_layer):
        return "The object is hidden or in an excluded collection"
    return None


def start_session(context, ob, mod):
    error = session_error(context, ob)
    if error:
        raise RuntimeError(error)

    if ob.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    cache = make_cache_single_user(ob, mod)
    if cache is None:
        cache = bake_upstream(context, ob, mod)
    ensure_cache_attributes(cache.data, get_input(mod, SOCKET_UP_COUNT) or 0)
    sync_materials(ob, cache.data)

    # The scene collection is always visible, so the cache is editable there
    collection = context.scene.collection
    if cache.name not in collection.objects:
        collection.objects.link(cache)

    cache.matrix_world = ob.matrix_world.copy()
    cache.hide_viewport = False
    cache.hide_set(False)
    cache.hide_select = False
    cache[PROP_SESSION_SOURCE] = ob
    cache[PROP_SESSION_MOD] = mod.name
    cache[PROP_SESSION_SRC_HIDDEN] = False

    prefs = context.preferences.addons[base_package].preferences
    show_end_result = getattr(prefs, "edit_poly_show_end_result", True)
    if show_end_result:
        # The source object shows the final result live, the cache draws as a cage
        cache.display_type = 'WIRE'
    else:
        cache.display_type = 'TEXTURED'
        ob.hide_set(True)
        cache[PROP_SESSION_SRC_HIDDEN] = True

    for o in context.selected_objects:
        o.select_set(False)
    cache.select_set(True)
    context.view_layer.objects.active = cache
    bpy.ops.object.mode_set(mode='EDIT')
    _active_sessions.add(cache.name)
    return cache


def end_session(context, cache):
    """Leave edit mode on the cache, unlink it and make the source active again."""
    _active_sessions.discard(cache.name)
    view_layer = context.view_layer

    if cache.mode == 'EDIT' and view_layer.objects.active == cache:
        bpy.ops.object.mode_set(mode='OBJECT')
    elif cache.mode == 'EDIT':
        cache.update_from_editmode()

    src = cache.get(PROP_SESSION_SOURCE)
    src_hidden = cache.get(PROP_SESSION_SRC_HIDDEN, False)
    for key in (PROP_SESSION_SOURCE, PROP_SESSION_MOD, PROP_SESSION_SRC_HIDDEN):
        if key in cache:
            del cache[key]

    for coll in list(cache.users_collection):
        coll.objects.unlink(cache)

    if src is not None and src.name in view_layer.objects:
        if src_hidden:
            src.hide_set(False)
        for o in context.selected_objects:
            o.select_set(False)
        src.select_set(True)
        view_layer.objects.active = src


def is_session_cache(ob):
    return ob is not None and ob.get(PROP_IS_CACHE) and ob.get(PROP_SESSION_SOURCE) is not None


def _finish_stale_sessions():
    """Timer callback: end sessions whose cache left Edit Mode natively (Tab)."""
    context = bpy.context
    if context.view_layer is None:
        return None
    for name in list(_active_sessions):
        cache = bpy.data.objects.get(name)
        if cache is None or not is_session_cache(cache):
            _active_sessions.discard(name)
            continue
        if cache.mode != 'EDIT':
            try:
                end_session(context, cache)
            except Exception as e:
                print(f"Modifier List: Edit Poly: failed to end session: {e}")
                _active_sessions.discard(name)
    return None


@bpy.app.handlers.persistent
def _depsgraph_handler(scene, depsgraph):
    if not _active_sessions:
        return
    for name in _active_sessions:
        cache = bpy.data.objects.get(name)
        if cache is None or cache.mode != 'EDIT':
            if not bpy.app.timers.is_registered(_finish_stale_sessions):
                bpy.app.timers.register(_finish_stale_sessions, first_interval=0.0)
            return


def _collect_linked_caches():
    _active_sessions.clear()
    for ob in bpy.data.objects:
        if ob.get(PROP_IS_CACHE) and ob.users_collection:
            if ob.get(PROP_SESSION_SOURCE) is None:
                # Leftover without a session: just unlink it
                for coll in list(ob.users_collection):
                    coll.objects.unlink(ob)
            else:
                _active_sessions.add(ob.name)


@bpy.app.handlers.persistent
def _load_post_handler(*args):
    # A file saved during an edit session: resume tracking, so leaving
    # Edit Mode cleans up. If not in Edit Mode anymore, clean up now.
    _collect_linked_caches()
    if is_supported_version():
        upgrade_node_groups()
    if _active_sessions:
        bpy.app.timers.register(_finish_stale_sessions, first_interval=0.1)


@bpy.app.handlers.persistent
def _undo_post_handler(*args):
    _collect_linked_caches()


# Operators
# ======================================================================

def _poll_mesh_object(context):
    ob = context.active_object
    return is_supported_version() and ob is not None and ob.type == 'MESH'


class OBJECT_OT_ml_edit_poly_add(bpy.types.Operator):
    bl_idname = "object.ml_edit_poly_add"
    bl_label = "Edit Poly"
    bl_description = ("Add an Edit Poly modifier. Bakes the modifiers above it into an "
                      "editable mesh, without applying them.\n\n"
                      "Ctrl - Add after the active modifier")
    bl_options = {'REGISTER', 'UNDO'}

    insert_after_active: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})  # type: ignore
    start_editing: bpy.props.BoolProperty(
        name="Start Editing", default=True, options={'SKIP_SAVE'},
        description="Enter Edit Mode on the new modifier right away")  # type: ignore

    @classmethod
    def poll(cls, context):
        if not is_supported_version():
            cls.poll_message_set("Edit Poly requires Blender 5.2 or newer")
            return False
        return _poll_mesh_object(context)

    def invoke(self, context, event):
        if event.ctrl:
            self.insert_after_active = True
        return self.execute(context)

    def execute(self, context):
        ob = context.active_object
        if ob.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')

        active = get_active_modifier(ob)
        mod = ob.modifiers.new(MODIFIER_NAME, 'NODES')
        if mod is None:
            self.report({'ERROR'}, "Could not add modifier")
            return {'CANCELLED'}
        mod.node_group = get_node_group()
        mod.show_group_selector = False
        mod.show_in_editmode = False
        if hasattr(mod, "show_manage_panel"):
            mod.show_manage_panel = False

        new_index = ob.modifiers.find(mod.name)
        if self.insert_after_active and active is not None:
            target_index = ob.modifiers.find(active.name) + 1
            if target_index < new_index:
                ob.modifiers.move(new_index, target_index)
                new_index = target_index
        ob.ml_modifier_active_index = new_index
        ob.modifiers.active = mod

        try:
            bake_upstream(context, ob, mod)
        except Exception as e:
            ob.modifiers.remove(mod)
            self.report({'ERROR'}, f"Edit Poly: bake failed: {e}")
            return {'CANCELLED'}

        if self.start_editing:
            try:
                start_session(context, ob, mod)
            except RuntimeError as e:
                # The modifier is added; only editing it right away failed
                self.report({'WARNING'}, f"Edit Poly: {e}")
        return {'FINISHED'}


class OBJECT_OT_ml_edit_poly_edit(bpy.types.Operator):
    bl_idname = "object.ml_edit_poly_edit"
    bl_label = "Edit Poly: Edit"
    bl_description = "Edit the mesh of the active Edit Poly modifier. Press Tab to finish"
    bl_options = {'REGISTER', 'UNDO'}

    modifier_name: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})  # type: ignore

    @classmethod
    def poll(cls, context):
        if not _poll_mesh_object(context):
            return False
        ob = context.active_object
        if is_session_cache(ob):
            return True
        if context.mode not in {'OBJECT', 'EDIT_MESH'}:
            return False
        return is_edit_poly_modifier(get_active_modifier(ob))

    def execute(self, context):
        ob = context.active_object
        if is_session_cache(ob):
            end_session(context, ob)
            return {'FINISHED'}

        mod = ob.modifiers.get(self.modifier_name) if self.modifier_name else get_active_modifier(ob)
        if not is_edit_poly_modifier(mod):
            self.report({'ERROR'}, "Active modifier is not an Edit Poly modifier")
            return {'CANCELLED'}
        try:
            start_session(context, ob, mod)
        except RuntimeError as e:
            self.report({'ERROR'}, f"Edit Poly: {e}")
            return {'CANCELLED'}
        return {'FINISHED'}


class OBJECT_OT_ml_edit_poly_tab(bpy.types.Operator):
    """Tab in Object Mode: edit the Edit Poly cache when an Edit Poly modifier
    is active. Otherwise the poll fails and Blender's own Tab runs."""
    bl_idname = "object.ml_edit_poly_tab"
    bl_label = "Edit Poly: Toggle Edit Mode"
    bl_options = {'REGISTER', 'UNDO', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        prefs = context.preferences.addons[base_package].preferences
        if not getattr(prefs, "edit_poly_tab_override", True):
            return False
        if context.mode != 'OBJECT' or not _poll_mesh_object(context):
            return False
        ob = context.active_object
        if len(context.selected_objects) > 1:
            return False
        mod = get_active_modifier(ob)
        # Hidden, frozen, linked or overridden: fall back to Blender's own Tab
        return (is_edit_poly_modifier(mod) and mod.show_viewport
                and session_error(context, ob) is None)

    def execute(self, context):
        return bpy.ops.object.ml_edit_poly_edit()


class OBJECT_OT_ml_edit_poly_rebuild(bpy.types.Operator):
    bl_idname = "object.ml_edit_poly_rebuild"
    bl_label = "Rebuild Edit Poly"
    bl_description = ("Bake the modifiers above again and discard all edits "
                      "of the active Edit Poly modifier")
    bl_options = {'REGISTER', 'UNDO'}

    modifier_name: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})  # type: ignore

    @classmethod
    def poll(cls, context):
        return _poll_mesh_object(context) and context.mode == 'OBJECT'

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(
            self, event, title="Rebuild Edit Poly",
            message="All edits of this modifier will be lost.", confirm_text="Rebuild")

    def execute(self, context):
        ob = context.active_object
        mod = ob.modifiers.get(self.modifier_name) if self.modifier_name else get_active_modifier(ob)
        if not is_edit_poly_modifier(mod):
            self.report({'ERROR'}, "Active modifier is not an Edit Poly modifier")
            return {'CANCELLED'}
        make_cache_single_user(ob, mod)
        bake_upstream(context, ob, mod)
        return {'FINISHED'}


# UI
# ======================================================================

def draw_edit_poly_stack_box(layout, ob):
    """Stack style uses Blender's own modifier panels, which can't show
    operator buttons. Draw the Edit Poly controls above the stack instead."""
    mod = ob.modifiers.active if ob and ob.modifiers else None
    if not is_edit_poly_modifier(mod):
        return
    box = layout.box()
    box.label(text=mod.name, icon='EDITMODE_HLT')
    draw_edit_poly_settings(box, ob, mod)


def draw_edit_poly_settings(layout, ob, mod):
    """Settings drawn in Modifier List's modifier panel."""
    if not is_supported_version():
        layout.label(text="Edit Poly requires Blender 5.2+", icon='ERROR')
        return

    cache = get_cache(mod)
    col = layout.column()

    row = col.row(align=True)
    row.scale_y = 1.4
    row.operator("object.ml_edit_poly_edit", text="Edit", icon='EDITMODE_HLT').modifier_name = mod.name

    follow_ident = _socket_identifier(mod, SOCKET_FOLLOW)
    if follow_ident:
        col.prop(getattr(mod.properties.inputs, follow_ident), "value", text=SOCKET_FOLLOW)

    if cache is None:
        col.label(text="No cache. Rebuild to create one", icon='ERROR')
    else:
        up_count = get_input(mod, SOCKET_UP_COUNT)
        mesh = cache.data
        info = col.column(align=True)
        info.scale_y = 0.8
        info.label(text=f"Verts {len(mesh.vertices):,}  Faces {len(mesh.polygons):,}")
        if get_input(mod, SOCKET_FOLLOW):
            upstream_count = _current_upstream_count(ob, mod)
            if upstream_count is not None and upstream_count != up_count:
                warn = col.row()
                warn.alert = True
                warn.label(text="Upstream vertex count changed: not following", icon='ERROR')

    col.operator("object.ml_edit_poly_rebuild", text="Rebuild", icon='FILE_REFRESH').modifier_name = mod.name


def _current_upstream_count(ob, mod):
    """Vertex count the modifier currently gets as input, from the evaluated
    stack of the previous modifier. Only cheap info is used: None if unknown."""
    index = ob.modifiers.find(mod.name)
    if index <= 0:
        return len(ob.data.vertices)
    for m in ob.modifiers[:index]:
        if m.show_viewport and m.type not in _DEFORM_ONLY_TYPES:
            return None  # A generating modifier: can't know without evaluating
    return len(ob.data.vertices)


_DEFORM_ONLY_TYPES = {
    'ARMATURE', 'CAST', 'CURVE', 'DISPLACE', 'HOOK', 'LAPLACIANDEFORM', 'LATTICE',
    'MESH_DEFORM', 'SHRINKWRAP', 'SIMPLE_DEFORM', 'SMOOTH', 'CORRECTIVE_SMOOTH',
    'LAPLACIANSMOOTH', 'SURFACE_DEFORM', 'WARP', 'WAVE', 'VOLUME_DISPLACE',
    'GREASE_PENCIL_SMOOTH', 'NORMAL_EDIT', 'WEIGHTED_NORMAL', 'UV_PROJECT',
    'UV_WARP', 'VERTEX_WEIGHT_EDIT', 'VERTEX_WEIGHT_MIX', 'VERTEX_WEIGHT_PROXIMITY',
    'DATA_TRANSFER', 'MESH_CACHE', 'MESH_SEQUENCE_CACHE',
}


def draw_add_menu_item(self, context):
    if not is_supported_version():
        return
    ob = context.active_object
    if ob and ob.type == 'MESH':
        self.layout.operator(OBJECT_OT_ml_edit_poly_add.bl_idname, icon='EDITMODE_HLT')


def draw_edit_mode_header(self, context):
    """Show a Finish button in the 3D View header during an edit session."""
    if is_session_cache(context.active_object):
        row = self.layout.row()
        row.alert = True
        row.operator(OBJECT_OT_ml_edit_poly_edit.bl_idname, text="Finish Edit Poly", icon='CHECKMARK')


classes = (
    OBJECT_OT_ml_edit_poly_add,
    OBJECT_OT_ml_edit_poly_edit,
    OBJECT_OT_ml_edit_poly_tab,
    OBJECT_OT_ml_edit_poly_rebuild,
)


def register():
    if hasattr(bpy.types, "OBJECT_MT_modifier_add_edit"):
        bpy.types.OBJECT_MT_modifier_add_edit.append(draw_add_menu_item)
    bpy.types.VIEW3D_HT_header.append(draw_edit_mode_header)
    bpy.app.handlers.depsgraph_update_post.append(_depsgraph_handler)
    bpy.app.handlers.load_post.append(_load_post_handler)
    bpy.app.handlers.undo_post.append(_undo_post_handler)
    bpy.app.handlers.redo_post.append(_undo_post_handler)


def unregister():
    if hasattr(bpy.types, "OBJECT_MT_modifier_add_edit"):
        bpy.types.OBJECT_MT_modifier_add_edit.remove(draw_add_menu_item)
    bpy.types.VIEW3D_HT_header.remove(draw_edit_mode_header)
    for handlers, func in ((bpy.app.handlers.depsgraph_update_post, _depsgraph_handler),
                           (bpy.app.handlers.load_post, _load_post_handler),
                           (bpy.app.handlers.undo_post, _undo_post_handler),
                           (bpy.app.handlers.redo_post, _undo_post_handler)):
        if func in handlers:
            handlers.remove(func)
    if bpy.app.timers.is_registered(_finish_stale_sessions):
        bpy.app.timers.unregister(_finish_stale_sessions)
