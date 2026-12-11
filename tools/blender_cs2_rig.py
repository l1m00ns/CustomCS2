#!/usr/bin/env python3
"""Create a CS2 canonical armature and optionally bind an imported mesh.

Run with Blender (4.x) headless:

    blender --background --python tools/blender_cs2_rig.py -- \
        --canonical rig/canonical_skeleton.json \
        --out rig/cs2_canonical.blend

    blender --background --python tools/blender_cs2_rig.py -- \
        --canonical rig/canonical_skeleton.json \
        --mesh path/to/source.fbx \
        --out rig/rigged.blend

This is a *template* rigger for unrigged source meshes. It uses the canonical
bone names and hierarchy, approximate humanoid rest positions, and automatic
weights. It is not a precision retargeter for an already-rigged model: preserve
the original skinning whenever the source has it, and recompile the result with
CS2's resourcecompiler before shipping. See HowToUse.md.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

try:
    import bpy
    from mathutils import Vector
except ImportError:  # allow syntax checking without Blender
    bpy = None
    Vector = None


# Approximate rest layout in metres. It is deliberately simple: the purpose is
# a valid canonical hierarchy, not a substitute for Valve's bind pose.
LAYOUT = {
    "root_motion": (0.0, 0.0, 0.0, 0.0, 0.0, 0.10),
    "pelvis": (0.0, 0.0, 0.95, 0.0, 0.0, 1.08),
    "spine_0": (0.0, 0.0, 1.08, 0.0, 0.0, 1.20),
    "spine_1": (0.0, 0.0, 1.20, 0.0, 0.0, 1.32),
    "spine_2": (0.0, 0.0, 1.32, 0.0, 0.0, 1.44),
    "spine_3": (0.0, 0.0, 1.44, 0.0, 0.0, 1.54),
    "neck_0": (0.0, 0.0, 1.54, 0.0, 0.0, 1.64),
    "head_0": (0.0, 0.0, 1.64, 0.0, 0.0, 1.82),
}

for side, sign in (("L", 1.0), ("R", -1.0)):
    LAYOUT[f"clavicle_{side}"] = (0.02 * sign, 0.0, 1.50, 0.18 * sign, 0.0, 1.50)
    LAYOUT[f"arm_upper_{side}"] = (0.18 * sign, 0.0, 1.50, 0.45 * sign, 0.0, 1.42)
    LAYOUT[f"arm_lower_{side}"] = (0.45 * sign, 0.0, 1.42, 0.68 * sign, 0.0, 1.34)
    LAYOUT[f"hand_{side}"] = (0.68 * sign, 0.0, 1.34, 0.80 * sign, 0.0, 1.30)
    LAYOUT[f"leg_upper_{side}"] = (0.11 * sign, 0.0, 0.95, 0.11 * sign, 0.0, 0.55)
    LAYOUT[f"leg_lower_{side}"] = (0.11 * sign, 0.0, 0.55, 0.11 * sign, 0.0, 0.12)
    LAYOUT[f"ankle_{side}"] = (0.11 * sign, 0.0, 0.12, 0.11 * sign, 0.08, 0.06)
    LAYOUT[f"ball_{side}"] = (0.11 * sign, 0.08, 0.06, 0.11 * sign, 0.20, 0.04)
    LAYOUT[f"attachHand_{side}"] = (0.80 * sign, 0.0, 1.30, 0.80 * sign, 0.0, 1.40)
    LAYOUT[f"attachFoot_{side}"] = (0.11 * sign, 0.0, 0.12, 0.11 * sign, 0.0, 0.22)


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--canonical", default="rig/canonical_skeleton.json")
    parser.add_argument("--mesh")
    parser.add_argument("--out", default="rig/cs2_canonical.blend")
    return parser.parse_args(argv)


def build_armature(canonical: list[dict]) -> "bpy.types.Object":
    arm_data = bpy.data.armatures.new("cs2_canonical")
    arm_obj = bpy.data.objects.new("cs2_canonical", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    created = {}
    for bone in canonical:
        name = bone["name"]
        if name not in LAYOUT:
            # Fingers and helpers: short bone from the parent position.
            parent = created.get(bone["parent"])
            if parent is not None:
                head = parent.tail
            else:
                head = Vector((0.0, 0.0, 1.5))
            tail = head + Vector((0.0, 0.0, 0.04))
        else:
            x1, y1, z1, x2, y2, z2 = LAYOUT[name]
            head, tail = Vector((x1, y1, z1)), Vector((x2, y2, z2))
        eb = arm_data.edit_bones.new(name)
        eb.head = head
        eb.tail = tail
        eb.use_deform = True
        created[name] = eb
    for bone in canonical:
        name = bone["name"]
        parent = bone["parent"]
        if parent != "-" and parent in created:
            created[name].parent = created[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def main() -> int:
    if bpy is None:
        print("This script must run inside Blender (bpy not found).", file=sys.stderr)
        return 2
    args = parse_args()
    canonical_path = Path(args.canonical)
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    arm_obj = build_armature(canonical)

    if args.mesh:
        mesh_path = Path(args.mesh)
        suffix = mesh_path.suffix.lower()
        if suffix == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(mesh_path))
        elif suffix in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(mesh_path))
        elif suffix == ".obj":
            bpy.ops.wm.obj_import(filepath=str(mesh_path))
        else:
            raise SystemExit(f"unsupported mesh format: {suffix}")
        meshes = [o for o in bpy.context.selected_objects if o.type == "MESH"]
        for mesh in meshes:
            mesh.select_set(True)
        arm_obj.select_set(True)
        bpy.context.view_layer.objects.active = arm_obj
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out.resolve()))
    print(f"wrote {out} with {len(canonical)} bones")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
