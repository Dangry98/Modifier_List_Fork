"""Tests for the Edit Poly modifier (Blender 5.2+).

Run with the rest of the suite (source/tests/main.py). Each test builds its
own scene, so they don't depend on each other.
"""

import os
import tempfile

import bmesh
import bpy

try:
    import pytest
    requires_5_2 = pytest.mark.skipif(bpy.app.version < (5, 2, 0),
                                      reason="Edit Poly requires Blender 5.2+")
except ImportError:  # Allows calling the tests without pytest
    def requires_5_2(func):
        return func

from ...modules.operators import edit_poly as ep


# Helpers
# ======================================================================

def _reset_scene():
    # Make sure no edit session is left over from a previous test
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    ep._active_sessions.clear()


def _grid_with_displace(strength=0.5):
    """5x5 vertex grid with a Displace modifier, active and selected."""
    _reset_scene()
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=4, y_subdivisions=4, size=2)
    ob = bpy.context.active_object
    disp = ob.modifiers.new("Displace", 'DISPLACE')
    disp.strength = strength
    return ob, disp


def _add_edit_poly(ob, start_editing=False):
    result = bpy.ops.object.ml_edit_poly_add(start_editing=start_editing)
    assert result == {'FINISHED'}
    mod = next(m for m in ob.modifiers if ep.is_edit_poly_modifier(m))
    return mod


def _evaluated_coords(ob):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    depsgraph.update()
    ob_eval = ob.evaluated_get(depsgraph)
    mesh = ob_eval.to_mesh()
    coords = [v.co.copy() for v in mesh.vertices]
    ob_eval.to_mesh_clear()
    return coords


def _edit_cache(edit_func):
    """Run edit_func(bm) on the cache of the current edit session, then
    leave Edit Mode the native way (like pressing Tab) and let the handler
    end the session."""
    cache = bpy.context.active_object
    assert ep.is_session_cache(cache)
    bm = bmesh.from_edit_mesh(cache.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    edit_func(bm)
    bmesh.update_edit_mesh(cache.data)
    bpy.ops.object.mode_set(mode='OBJECT')
    ep._finish_stale_sessions()


# Tests
# ======================================================================

@requires_5_2
def test_add_after_active_bakes_upstream():
    ob, disp = _grid_with_displace()
    ob.modifiers.new("Subdivision", 'SUBSURF')
    ob.ml_modifier_active_index = 0
    bpy.ops.object.ml_edit_poly_add(insert_after_active=True, start_editing=False)

    assert [m.name for m in ob.modifiers] == ["Displace", "Edit Poly", "Subdivision"]
    mod = ob.modifiers["Edit Poly"]
    cache = ep.get_cache(mod)
    assert cache is not None
    assert len(cache.data.vertices) == 25
    assert not cache.users_collection, "cache must not be linked to a scene"
    assert ep.get_input(mod, ep.SOCKET_UP_COUNT) == 25


@requires_5_2
def test_unlinked_cache_drives_output():
    """The output must come from the cache even if it was never linked to a
    scene. Guards against the modifier silently passing upstream through."""
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    cache = ep.get_cache(mod)
    ep.set_input(mod, ep.SOCKET_FOLLOW, False)
    for v in cache.data.vertices:
        v.co.z += 5.0
    cache.data.update()
    coords = _evaluated_coords(ob)
    assert all(abs(co.z - 5.25) < 1e-4 for co in coords)


@requires_5_2
def test_edit_session_round_trip():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    before = _evaluated_coords(ob)

    bpy.ops.object.ml_edit_poly_edit()
    cache = bpy.context.active_object
    assert cache.mode == 'EDIT' and ep.is_session_cache(cache)

    def edit(bm):
        bm.verts[0].co.z += 1.0
        bmesh.ops.extrude_face_region(bm, geom=[bm.faces[5]])
    _edit_cache(edit)

    assert bpy.context.active_object == ob
    assert not cache.users_collection
    assert ep.PROP_SESSION_SOURCE not in cache
    after = _evaluated_coords(ob)
    assert len(after) > len(before), "extruded vertices must show up"
    assert abs((after[0] - before[0]).z - 1.0) < 1e-4


@requires_5_2
def test_follow_upstream():
    ob, disp = _grid_with_displace(strength=0.5)
    mod = _add_edit_poly(ob)
    baked = _evaluated_coords(ob)

    # Without a texture, Displace moves by (1 - mid level 0.5) * strength,
    # so going from 0.5 to 1.5 adds 0.5
    disp.strength = 1.5
    followed = _evaluated_coords(ob)
    assert abs((followed[3] - baked[3]).z - 0.5) < 1e-4

    ep.set_input(mod, ep.SOCKET_FOLLOW, False)
    frozen = _evaluated_coords(ob)
    assert (frozen[3] - baked[3]).length < 1e-5


@requires_5_2
def test_upstream_topology_change_stops_following():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    baked = _evaluated_coords(ob)

    subsurf = ob.modifiers.new("Upstream Subdivision", 'SUBSURF')
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    coords = _evaluated_coords(ob)
    assert len(coords) == len(baked), "output must stay the cache mesh"
    assert all((a - b).length < 1e-5 for a, b in zip(coords, baked))
    ob.modifiers.remove(subsurf)


@requires_5_2
def test_duplicate_gets_own_cache_on_edit():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    cache = ep.get_cache(mod)

    bpy.ops.object.duplicate()
    dup = bpy.context.active_object
    dup_mod = dup.modifiers[mod.name]
    assert ep.get_cache(dup_mod) == cache

    dup.ml_modifier_active_index = list(dup.modifiers).index(dup_mod)
    bpy.ops.object.ml_edit_poly_edit()
    assert ep.get_cache(dup_mod) != cache
    bpy.ops.object.ml_edit_poly_edit()  # Finish through the operator
    assert bpy.context.active_object == dup and dup.mode == 'OBJECT'


@requires_5_2
def test_rebuild_discards_edits():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob, start_editing=True)
    _edit_cache(lambda bm: bmesh.ops.extrude_face_region(bm, geom=[bm.faces[0]]))
    assert len(ep.get_cache(mod).data.vertices) > 25

    bpy.ops.object.ml_edit_poly_rebuild(modifier_name=mod.name)
    assert len(ep.get_cache(mod).data.vertices) == 25


@requires_5_2
def test_material_slots_follow_source():
    ob, disp = _grid_with_displace()
    mat_a = bpy.data.materials.new("EP_A")
    ob.data.materials.append(mat_a)
    mod = _add_edit_poly(ob)
    assert list(ep.get_cache(mod).data.materials) == [mat_a]

    mat_b = bpy.data.materials.new("EP_B")
    ob.data.materials.append(mat_b)
    bpy.ops.object.ml_edit_poly_edit()
    cache = bpy.context.active_object
    assert list(cache.data.materials) == [mat_a, mat_b]
    bpy.ops.object.ml_edit_poly_edit()


@requires_5_2
def test_hidden_object_refuses_edit():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    ob.hide_set(True)
    with_error = None
    try:
        ep.start_session(bpy.context, ob, mod)
    except RuntimeError as e:
        with_error = str(e)
    ob.hide_set(False)
    assert with_error is not None
    assert not ep.get_cache(mod).users_collection


@requires_5_2
def test_missing_attributes_are_restored():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    mesh = ep.get_cache(mod).data
    mesh.attributes.remove(mesh.attributes[ep.ATTR_IDX])
    ep.ensure_cache_attributes(mesh, ep.get_input(mod, ep.SOCKET_UP_COUNT))
    assert ep.ATTR_IDX in mesh.attributes

    # With a different vertex count, nothing may follow anymore
    mesh.attributes.remove(mesh.attributes[ep.ATTR_IDX])
    ep.ensure_cache_attributes(mesh, 999)
    values = [d.value for d in mesh.attributes[ep.ATTR_BASE].data]
    assert not any(values)


@requires_5_2
def test_outdated_node_group_is_upgraded():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    cache = ep.get_cache(mod)
    old_group = mod.node_group
    old_group_name = old_group.name
    old_group[ep.PROP_NG_VERSION] = 1
    ep.set_input(mod, ep.SOCKET_FOLLOW, False)

    ep.upgrade_node_groups()
    assert mod.node_group.get(ep.PROP_NG_VERSION) == ep.NODE_GROUP_VERSION
    assert mod.node_group.name == ep.NODE_GROUP_NAME
    assert len([ng for ng in bpy.data.node_groups if ep.is_edit_poly_node_group(ng)]) == 1
    assert ep.get_cache(mod) == cache
    assert ep.get_input(mod, ep.SOCKET_FOLLOW) is False
    assert ep.get_input(mod, ep.SOCKET_UP_COUNT) == 25


@requires_5_2
def test_ml_remove_deletes_unused_cache():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    cache_name = ep.get_cache(mod).name
    ob.ml_modifier_active_index = list(ob.modifiers).index(mod)
    bpy.ops.object.ml_modifier_remove()
    assert not any(ep.is_edit_poly_modifier(m) for m in ob.modifiers)
    assert cache_name not in bpy.data.objects


@requires_5_2
def test_ml_apply_bakes_and_deletes_cache():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob, start_editing=True)
    _edit_cache(lambda bm: bmesh.ops.extrude_face_region(bm, geom=[bm.faces[0]]))
    cache_name = ep.get_cache(mod).name
    # The Edit Poly result already contains Displace, so drop it first
    ob.modifiers.remove(disp)
    ob.ml_modifier_active_index = 0
    bpy.ops.object.ml_modifier_apply()
    assert not ob.modifiers
    assert len(ob.data.vertices) > 25
    assert cache_name not in bpy.data.objects


@requires_5_2
def test_undo_handler_unlinks_stray_cache():
    ob, disp = _grid_with_displace()
    mod = _add_edit_poly(ob)
    cache = ep.get_cache(mod)
    # The state after undoing past the end of a session: linked, no session
    bpy.context.scene.collection.objects.link(cache)
    ep._undo_post_handler()
    assert not cache.users_collection


@requires_5_2
def test_save_and_reload_mid_session():
    ob, disp = _grid_with_displace()
    _add_edit_poly(ob, start_editing=True)
    ob_name = ob.name
    bpy.ops.object.mode_set(mode='OBJECT')  # Saved right after leaving Edit Mode

    path = os.path.join(tempfile.mkdtemp(), "edit_poly_mid_session.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    ep._finish_stale_sessions()

    caches = [o for o in bpy.data.objects if o.get(ep.PROP_IS_CACHE)]
    assert caches and all(not c.users_collection for c in caches)
    assert len(_evaluated_coords(bpy.data.objects[ob_name])) == 25
