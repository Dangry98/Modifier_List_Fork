"""Finds the geometry nodes modifier assets in asset libraries.

Runs in a separate background Blender process started by
asset_library_search.py, so the user's open file is never touched:

    blender -b --factory-startup --python asset_scan_worker.py -- <job.json>

job.json: {"libraries": [{"name": ..., "path": ...}], "cache": <path>}

The cache is a JSON file with the modifier assets per .blend file. Files
whose modification time and size haven't changed since the last scan are
not opened again.
"""

import json
import os
import sys

import bpy

CACHE_VERSION = 1


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def blend_files(root):
    for dir_path, dir_names, file_names in os.walk(root):
        # Skip hidden folders and Blender's own backup/cache folders.
        dir_names[:] = [d for d in dir_names if not d.startswith(".")]
        for name in file_names:
            if name.endswith(".blend"):
                yield os.path.join(dir_path, name)


def modifier_assets_in(path):
    """Names of the node group assets in a .blend file that are
    geometry nodes modifiers."""
    with bpy.data.libraries.load(path, link=True, assets_only=True) as (data_from, data_to):
        data_to.node_groups = list(data_from.node_groups)

    names = [ng.name for ng in data_to.node_groups
             if ng is not None and getattr(ng, "is_modifier", True)
             and ng.bl_idname == 'GeometryNodeTree']

    for ng in data_to.node_groups:
        if ng is not None:
            bpy.data.node_groups.remove(ng)
    return names


def main():
    job = read_json(sys.argv[sys.argv.index("--") + 1])
    old = read_json(job["cache"]) or {}
    old_files = old.get("files", {}) if old.get("version") == CACHE_VERSION else {}

    files = {}
    for library in job["libraries"]:
        root = os.path.normpath(library["path"])
        if not os.path.isdir(root):
            continue
        for path in blend_files(root):
            try:
                stat = os.stat(path)
            except OSError:
                continue
            entry = {
                "library": library["name"],
                "relative_path": os.path.relpath(path, root).replace("\\", "/"),
                "mtime": stat.st_mtime,
                "size": stat.st_size,
            }
            cached = old_files.get(path)
            if (cached and cached.get("mtime") == entry["mtime"]
                    and cached.get("size") == entry["size"]
                    and cached.get("library") == entry["library"]):
                entry["assets"] = cached.get("assets", [])
            else:
                try:
                    entry["assets"] = modifier_assets_in(path)
                except Exception as e:  # A broken or newer-version file.
                    print(f"Modifier List: couldn't read {path}: {e}")
                    entry["assets"] = []
            files[path] = entry

    tmp = job["cache"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"version": CACHE_VERSION, "files": files}, f)
    os.replace(tmp, job["cache"])


main()
