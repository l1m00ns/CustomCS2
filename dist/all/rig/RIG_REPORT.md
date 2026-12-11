# Rig report - CS2 Server-Side Players pack

- Mods: **137**
- Compiled models: **362**
- Canonical bones in contract: **74**
- Body models: **198**
- First-person arms: **145**
- Shared resources: **6**
- Props / other: **1**

## Rig status

- `canonical-linked`: **198**
- `first-person-arms`: **145**
- `duplicate`: **10**
- `shared`: **6**
- `accessory`: **1**
- `conflict`: **1**
- `prop`: **1**

## Body models that need a manual check

None. Every body model carries an animgraph/physics marker.

## Contract

The canonical skeleton is rooted at `root_motion` with `pelvis` as its child, then `spine_0..3 -> neck_0 -> head_0`, arms from `clavicle_*`, legs from `pelvis`, and `wpnPivot -> wpn` for weapon placement. Finger chains and `attachHand_*`/`attachFoot_*`/`ball_*`/`wpnAimIntent`/`attachWorld` complete the 74-bone document.

A `.vmdl_c` is compiled data: this report does not modify it. If a source model is unrigged, use `tools/blender_cs2_rig.py` with `rig/canonical_skeleton.json`, then recompile with `resourcecompiler.exe`.

