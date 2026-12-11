# Material path repairs

Compiled models sometimes reference a material at a path the archive does not ship verbatim. A local file with the same trailing path was linked into the referenced location; the original material is untouched.

| Reference | Source | Mod |
|-----------|--------|-----|
| `models/nozb1/lego_player_model/materials/main_body/body.vmat` | `custom_models/466019_Lego-Player-Model/game/materials/main_body/body.vmat_c` | 466019 |
| `models/nozb1/lego_player_model/materials/officeman/body.vmat` | `custom_models/466019_Lego-Player-Model/game/materials/officeman/body.vmat_c` | 466019 |
| `models/nozb1/lego_player_model/materials/santa/body.vmat` | `custom_models/466019_Lego-Player-Model/game/materials/santa/body.vmat_c` | 466019 |
| `models/nozb1/lego_player_model/materials/zombie/body.vmat` | `custom_models/466019_Lego-Player-Model/game/materials/zombie/body.vmat_c` | 466019 |
| `models/nozb1/skeleton_player_model/materials/skeleton_body.vmat` | `custom_models/466908_Skeleton-Player-Model/game/materials/skeleton_body.vmat_c` | 466908 |
| `models/nozb1/shark_player_model/materials/leftshark_colourable.vmat` | `custom_models/467458_Shark-Player-Model/game/materials/leftshark_colourable.vmat_c` | 467458 |
| `models/nozb1/miamoto_fr_player_model/materials/body.vmat` | `custom_models/468504_Miamoto-Player-Model/game/materials/body.vmat_c` | 468504 |
| `models/nozb1/miamoto_fr_player_model/materials/face.vmat` | `custom_models/468504_Miamoto-Player-Model/game/materials/face.vmat_c` | 468504 |
| `models/nozb1/miamoto_fr_player_model/materials/hat.vmat` | `custom_models/468504_Miamoto-Player-Model/game/materials/hat.vmat_c` | 468504 |
| `models/nozb1/bananas_nozb_model/materials/banana_mat.vmat` | `custom_models/474395_Banan-Rola-Player-Model/game/materials/banana_mat.vmat_c` | 474395 |
| `models/nozb1/bananas_nozb_model/materials/eye_mat.vmat` | `custom_models/474395_Banan-Rola-Player-Model/game/materials/eye_mat.vmat_c` | 474395 |
| `models/nozb1/icecream_player_model/materials/icecream_mat.vmat` | `custom_models/475043_IceCream-Player-Model/game/materials/icecream_mat.vmat_c` | 475043 |
| `models/player/kuristaja/billy/jigsaw.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/billy/jigsaw.vmat_c` | 513904 |
| `materials/models/player/kuristaja/billy/jigsaw.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/billy/jigsaw.vmat_c` | 513904 |
| `materials/models/player/kuristaja/billy/jigsaw_eyes.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/billy/jigsaw_eyes.vmat_c` | 513904 |
| `materials/models/player/kuristaja/billy/jigsaw_hair.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/billy/jigsaw_hair.vmat_c` | 513904 |
| `materials/models/player/kuristaja/billy/jigsaw_shoes_red.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/billy/jigsaw_shoes_red.vmat_c` | 513904 |
| `models/player/kuristaja/krueger/claw_metal.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/claw_metal.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/claw_metal.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/claw_metal.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/eyes.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/eyes.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/hat.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/hat.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/metal.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/metal.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/mouth.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/mouth.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/pants.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/pants.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/shoes.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/shoes.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/skin.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/skin.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/sweater_red.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/sweater_red.vmat_c` | 513904 |
| `materials/models/player/kuristaja/krueger/sweater_arms.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/krueger/sweater_arms.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_chainsaw.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_chainsaw.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_clothes.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_clothes.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_eyes_mouth.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_eyes_mouth.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_hair.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_hair.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_mallet.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_mallet.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_mask_apron.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_mask_apron.vmat_c` | 513904 |
| `materials/models/player/kuristaja/leatherface/leatherface_skin.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/leatherface/leatherface_skin.vmat_c` | 513904 |
| `models/player/kuristaja/myers/shape_body_bc.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_body_bc.vmat_c` | 513904 |
| `materials/models/player/kuristaja/myers/shape_body_bc.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_body_bc.vmat_c` | 513904 |
| `materials/models/player/kuristaja/myers/shape_hair_bc.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_hair_bc.vmat_c` | 513904 |
| `materials/models/player/kuristaja/myers/shape_hands.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_hands.vmat_c` | 513904 |
| `materials/models/player/kuristaja/myers/shape_head_bc.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_head_bc.vmat_c` | 513904 |
| `materials/models/player/kuristaja/myers/shape_skin_bc.vmat` | `custom_models/513904_Horror-Pack-CS2/game/horrorpack/models/player/kuristaja/myers/shape_skin_bc.vmat_c` | 513904 |
