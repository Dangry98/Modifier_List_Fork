"""Benchmark for the geometry nodes modifier asset support.

Run inside Blender with a window (menus are only drawn in the UI), with
Modifier List enabled:

    blender --factory-startup --enable-event-simulate --python benchmark_asset_modifiers.py

Measures, with the "Show Geometry Nodes Modifier Assets" preference on
and off:
- Drawing the Add Modifier menu and its Generate submenu.
- Drawing the legacy Add Modifier menu.
- Drawing the Properties Editor modifier panel (search field row etc.).
- Refilling the search lists (done on file load and preference change).
For comparison, it also times scanning the essentials asset library with
bpy.data.libraries.load(), which is what listing assets without
Blender's asset index would cost.

Results are printed and written to benchmark_asset_modifiers.json next to
this file.
"""

import json
import os
import statistics
import time
from pathlib import Path

import bpy

ITERATIONS = 20
OUTPUT = Path(__file__).with_suffix(".json")


def find_addon_package():
    module = bpy.types.OBJECT_MT_ml_modifier_add.__module__
    # e.g. "bl_ext.user_default.modifier_list.modules.ui.modifiers_ui"
    return module[:module.index(".modules.")]


PACKAGE = find_addon_package()
PREFS = bpy.context.preferences.addons[PACKAGE].preferences


class DrawTimer:
    """Wraps the draw method of a registered class to time each call."""

    def __init__(self, cls):
        self.cls = cls
        self.original = cls.draw
        self.times = []
        timer = self

        def draw(self, context):
            start = time.perf_counter()
            timer.original(self, context)
            timer.times.append(time.perf_counter() - start)

        cls.draw = draw

    def restore(self):
        self.cls.draw = self.original


def ms_stats(times):
    if not times:
        return None
    ms = [t * 1000 for t in times]
    return {"n": len(ms), "median_ms": round(statistics.median(ms), 3),
            "mean_ms": round(statistics.mean(ms), 3), "max_ms": round(max(ms), 3)}


def time_scan_essentials():
    version = f"{bpy.app.version[0]}.{bpy.app.version[1]}"
    nodes_dir = Path(bpy.app.binary_path).parent / version / "datafiles" / "assets" / "nodes"
    start = time.perf_counter()
    count = 0
    for blend in nodes_dir.glob("*.blend"):
        with bpy.data.libraries.load(str(blend), assets_only=True) as (data_from, _):
            count += len(data_from.node_groups)
    return {"files_dir": str(nodes_dir), "node_groups": count,
            "ms": round((time.perf_counter() - start) * 1000, 3)}


def time_search_list_refill():
    from importlib import import_module
    properties = import_module(PACKAGE + ".modules.properties")
    times = []
    for _ in range(ITERATIONS):
        start = time.perf_counter()
        properties.set_search_collection_items()
        times.append(time.perf_counter() - start)
    return ms_stats(times)


def setup_scene():
    ob = bpy.data.objects["Cube"]
    bpy.context.view_layer.objects.active = ob
    for mod_type in ("BEVEL", "SUBSURF", "TRIANGULATE"):
        ob.modifiers.new(mod_type.title(), mod_type)
    PREFS.properties_editor_style = 'LIST'
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == 'PROPERTIES')
    area.spaces[0].context = 'MODIFIER'
    region = next(r for r in area.regions if r.type == 'WINDOW')
    return win, area, region


def run():
    from importlib import import_module
    win, area, region = setup_scene()
    results = {"blender": bpy.app.version_string, "iterations": ITERATIONS, "runs": {}}

    menus = {
        "add_menu": "OBJECT_MT_ml_modifier_add",
        "add_menu_generate": "OBJECT_MT_ml_modifier_add_generate",
        "legacy_menu": "OBJECT_MT_ml_add_modifier_menu",
    }
    # Modifier List registers its own DATA_PT_modifiers in place of
    # Blender's, so this is the Properties Editor modifier panel.
    panel_cls = bpy.types.DATA_PT_modifiers

    # A queue of steps run from a timer, so the UI can draw between them.
    steps = []
    timers = {}

    for assets in (True, False):
        key = "assets_on" if assets else "assets_off"

        def set_pref(assets=assets):
            PREFS.show_geometry_nodes_assets = assets
        steps.append(set_pref)

        for name, menu in menus.items():
            def start(name=name, menu=menu, key=key):
                timers[(key, name)] = DrawTimer(getattr(bpy.types, menu))
            steps.append(start)
            for _ in range(ITERATIONS):
                def open_menu(menu=menu):
                    with bpy.context.temp_override(window=win, area=area, region=region):
                        bpy.ops.wm.call_menu(name=menu)
                steps.append(open_menu)
                steps.append(lambda: win.event_simulate(type='ESC', value='PRESS'))

            def stop(name=name, key=key):
                timers[(key, name)].restore()
            steps.append(stop)

        def start_panel(key=key):
            timers[(key, "properties_panel")] = DrawTimer(panel_cls)
        steps.append(start_panel)
        for _ in range(ITERATIONS):
            steps.append(lambda: area.tag_redraw())
        steps.append(lambda key=key: timers[(key, "properties_panel")].restore())

        def refill(key=key):
            results["runs"].setdefault(key, {})["search_list_refill"] = time_search_list_refill()
        steps.append(refill)

    def finish():
        for (key, name), timer in timers.items():
            results["runs"].setdefault(key, {})[name + "_draw"] = ms_stats(timer.times)
        results["scan_essentials_with_libraries_load"] = time_scan_essentials()
        PREFS.show_geometry_nodes_assets = True
        text = json.dumps(results, indent=2)
        print(text)
        OUTPUT.write_text(text)
        if os.environ.get("ML_BENCHMARK_QUIT", "1") == "1":
            bpy.ops.wm.quit_blender()
    steps.append(finish)

    def tick():
        if not steps:
            return None
        steps.pop(0)()
        return 0.05

    # Close the splash screen first.
    win.event_simulate(type='ESC', value='PRESS')
    bpy.app.timers.register(tick, first_interval=1.0)


run()
