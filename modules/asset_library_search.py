"""Geometry nodes modifier assets from the user's asset libraries for the
search field (optional, see the "Search Asset Libraries" preference).

Python has no access to Blender's asset index, so the asset libraries are
scanned by asset_scan_worker.py in a separate background Blender process.
The results are cached per .blend file by modification time and size, so
only new or changed files are opened again. The cached results are used
right away and the search list is updated when a scan finishes.
"""

import json
import os
import subprocess
import sys

import bpy

from .. import __package__ as base_package

_WORKER = os.path.join(os.path.dirname(__file__), "asset_scan_worker.py")
_POLL_SECONDS = 0.5

# (library name, path relative to the library, asset name) of the
# geometry nodes modifier assets found in the last scan.
_assets = []
_process = None


def _cache_dir():
    path = bpy.utils.user_resource('CONFIG', path=base_package, create=True)
    return path


def _cache_path():
    return os.path.join(_cache_dir(), "asset_library_modifiers.json")


def _libraries():
    libraries = []
    for library in bpy.context.preferences.filepaths.asset_libraries:
        if not getattr(library, "enabled", True):
            continue
        if library.path and os.path.isdir(bpy.path.abspath(library.path)):
            libraries.append({"name": library.name, "path": bpy.path.abspath(library.path)})
    return libraries


def _load_cache():
    global _assets
    try:
        with open(_cache_path(), encoding="utf-8") as f:
            files = json.load(f).get("files", {})
    except (OSError, ValueError):
        files = {}

    library_names = {library["name"] for library in _libraries()}
    _assets = sorted(
        (entry["library"], entry["relative_path"], name)
        for entry in files.values() if entry.get("library") in library_names
        for name in entry.get("assets", ())
    )


def library_assets():
    """(library name, relative .blend path, asset name) of the modifier
    assets in the user's asset libraries, from the last scan."""
    return _assets


def is_scanning():
    return _process is not None


def _poll_scan():
    global _process
    if _process is None:
        return None
    if _process.poll() is None:
        return _POLL_SECONDS

    _process = None
    _load_cache()
    _update_search_lists()
    return None


def _update_search_lists():
    from .properties import set_search_collection_items
    set_search_collection_items()


def scan():
    """Use the cached results now and start a background scan for
    changes. Does nothing if a scan is already running."""
    global _process
    _load_cache()
    _update_search_lists()

    libraries = _libraries()
    if _process is not None or not libraries:
        return

    job_path = os.path.join(_cache_dir(), "asset_library_scan_job.json")
    with open(job_path, "w", encoding="utf-8") as f:
        json.dump({"libraries": libraries, "cache": _cache_path()}, f)

    creation_flags = 0
    if sys.platform == "win32":
        # Don't open a console window.
        creation_flags = subprocess.CREATE_NO_WINDOW
    _process = subprocess.Popen(
        [bpy.app.binary_path, "--background", "--factory-startup",
         "--python", _WORKER, "--", job_path],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=creation_flags)

    if not bpy.app.timers.is_registered(_poll_scan):
        bpy.app.timers.register(_poll_scan, first_interval=_POLL_SECONDS, persistent=True)


def clear():
    """Forget the found assets (the preference was turned off)."""
    global _assets
    _assets = []
    _update_search_lists()


def unregister():
    global _process
    if bpy.app.timers.is_registered(_poll_scan):
        bpy.app.timers.unregister(_poll_scan)
    if _process is not None and _process.poll() is None:
        _process.kill()
    _process = None


class WM_OT_ml_rescan_asset_libraries(bpy.types.Operator):
    bl_idname = "wm.ml_rescan_asset_libraries"
    bl_label = "Rescan Asset Libraries"
    bl_description = ("Look for new or changed geometry nodes modifier assets in the asset "
                      "libraries for the search field")
    bl_options = {'INTERNAL'}

    def execute(self, context):
        scan()
        return {'FINISHED'}
