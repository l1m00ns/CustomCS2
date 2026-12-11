# HowToUse — Pack de modèles CS2 « Server-Side Players »

Dernière génération : 11 décembre 2026. Tout est déjà téléchargé, extrait, rangé, indexé et validé.

## 0. Chiffres du pack

| Élément | Valeur |
|---|---|
| Mods GameBanana (catégorie 25415) | **137 / 137** |
| Archives sources | **1,1 Gio** |
| Assets extraits | **1,55 Go** (1,44 Gio) |
| Modèles compilés `.vmdl_c` | **362** |
| Modèles indexés pour l’internal | **351** (10 doublons `Gameserver` + 1 conflit exclus) |
| Modèles « body » jouables | **198** |
| Bras first-person / parties de corps | **145** |
| Ressources partagées | **6** |
| Accessoire | **1** |
| Prop (`info_player_start`) | **1** |
| Miroirs de compatibilité | **26** |
| Collisions de chemins | **3** |
| Réparations de chemins matériaux | **41** |
| Os du skeleton canonique | **74** |

Rapports à lire avant de toucher au code :

- `custom_models/CATALOG.md` — les 137 mods, auteurs, statut, nombre de modèles.
- `dist/all/MODEL_INDEX.json` — la source de vérité pour l’internal.
- `dist/all/VALIDATION.md` — modèles, miroirs, mesh, matériaux.
- `dist/all/COLLISIONS.md` — les 3 chemins en conflit.
- `dist/all/MATERIAL_ALIASES.md` — les 41 réparations de chemins.
- `dist/all/BASE_GAME_MATERIALS.md` — vérification des matériaux base-game.
- `rig/RIG_REPORT.md` — type et état de rig des 362 modèles.

## 1. Arborescence

```text
.
├── custom_models/                  # 137 dossiers, un par mod
│   ├── catalog.json                # métadonnées GameBanana
│   ├── catalog.tsv
│   ├── CATALOG.md
│   └── <mod_id>_<slug>/
│       ├── mod.json                # métadonnées + inventaire + erreurs
│       ├── source/                 # archive originale (zip/rar/7z)
│       ├── game/                   # arbre CS2 prêt à copier
│       └── rig/rig_profile.json    # type + marqueurs du modèle
├── dist/
│   ├── all/
│   │   ├── csgo/                   # arbre fusionné drop-in
│   │   ├── MODEL_INDEX.json        # index internal (351 entrées)
│   │   ├── VALIDATION.md
│   │   ├── COLLISIONS.md
│   │   ├── MATERIAL_ALIASES.md
│   │   └── README.md
│   └── data/
│       └── collisions/<mod_id>/    # copies perdantes des 3 collisions
├── rig/
│   ├── canonical_skeleton.txt      # 74 os, nom + parent
│   ├── canonical_skeleton.json
│   ├── RIG_REPORT.md
│   └── animation/skeletons/characters/
│       ├── worldmodel.vnmskel      # extrait du jeu installé
│       └── viewmodel.vnmskel
├── tools/
│   ├── gb_download.py              # catalogue + téléchargement + extraction
│   ├── rig_profile.py              # classification/rig index
│   ├── build_dist.py               # fusion + miroirs + alias matériaux
│   ├── validate_pack.py            # validation finale
│   └── blender_cs2_rig.py          # armature canonique pour source non riggée
└── Method/
    └── customodelchanger.cpp       # internal existant (scan + precache + SetModel)
```

## 2. Installation

### 2.1 Drop-in complet (recommandé)

Copier **le contenu** de `dist/all/csgo/` dans le dossier `game/csgo/` du jeu :

```text
...\Counter-Strike Global Offensive\game\csgo\
```

Fusionner, ne pas remplacer le dossier `csgo` entier. Les fichiers sont des hardlinks vers `custom_models/` : tu peux supprimer `custom_models/` après copie réelle, mais garde-le pour la traçabilité et les mises à jour.

Le pack contient déjà les chemins `characters/models/...`, `materials/...`, et les miroirs `characters/models/_compat/...` pour les 26 modèles jouables/bras qui n’étaient pas sous `characters/models`.

### 2.2 Installation par mod (obligatoire pour les 3 collisions)

Chaque dossier `custom_models/<mod_id>_<slug>/game/` est un arbre complet et indépendant. Pour un mod qui utilise un matériau en conflit avec un autre, copie **son** `game/` au lieu du `dist/all/csgo` fusionné.

Les 3 collisions :

| Chemin | Mod perdant |
|---|---|
| `materials/skeleton_body.vmat_c` | 474395 |
| `materials/skeleton_body_vmat_g_tambientocclusion_9782fd5c.vtex_c` | 474395 |
| `characters/models/toppi/gfl2/gfl2_makiatto_dress.vmdl_c` | 578068 |

La copie perdante est dans `dist/data/collisions/<mod_id>/<chemin>`. Le premier mod dans l’ordre numérique garde le chemin dans `dist/all/csgo`.

### 2.3 VPK / addon

Le pack est livré en **fichiers loose**, pas en VPK. C’est volontaire : l’internal scanne `characters/models` et précache des chemins `.vmdl`. Si tu veux un VPK, monte-le avant le scan et garde les mêmes chemins internes.

Ne copie pas les wrappers `csgo_addons/`, `Downloadserver/` ou `Gameserver/` : `build_dist.py` les a déjà aplatis. Le seul dossier `Downloadserver/` restant dans `dist/all/csgo` est conservé pour les références internes du Misc Pack ; les miroirs `_compat` pointent vers la bonne copie.

## 3. Choisir un modèle

`dist/all/MODEL_INDEX.json` est la seule liste à utiliser. Exemple d’entrée :

```json
{
  "mod_id": 691873,
  "mod_name": "Megumin Konosuba",
  "author": "kolkazadrot",
  "type": "body",
  "rig_status": "canonical-linked",
  "install_path": "characters/models/kolka/2026/megumin/megumin.vmdl_c",
  "internal_path": "characters/models/kolka/2026/megumin/megumin.vmdl",
  "precache_path": "characters/models/kolka/2026/megumin/megumin.vmdl",
  "file": "megumin.vmdl_c",
  "size": 244662,
  "variant": false,
  "materials": ["characters/models/kolka/2026/megumin/mat/bodt.vmat"],
  "notes": []
}
```

Règles :

- `type == "body"` et `rig_status == "canonical-linked"` : modèle jouable complet.
- `type == "arms"` : bras first-person / partie de corps. **Ne pas** l’utiliser comme modèle de joueur.
- `type == "shared"` : ressource partagée (animset, gants, bare arms). **Ne pas** l’afficher dans le menu.
- `type == "accessory"` : manche/accessoire, pas un corps.
- `type == "prop"` : `info_player_start`, pas un joueur.
- `internal_path` est le chemin à passer à `SetModel` et au precache. Il est déjà en `.vmdl` (pas `.vmdl_c`).
- `install_path` est le fichier réel dans `csgo/`. Pour les 26 outliers, `install_path` reste à son emplacement d’origine (matériaux compris), et `internal_path` pointe vers le miroir `_compat`.

## 4. Intégration dans un internal CS2

Le code existant `Method/customodelchanger.cpp` fait déjà les trois étapes : scan, precache, `SetModel`. Voici ce qu’il faut respecter.

### 4.1 Scan root

Le code actuel :

```cpp
char cwd[MAX_PATH];
GetCurrentDirectoryA(MAX_PATH, cwd);
std::string root = cwd;
auto pos = root.find("bin\\win64");
if (pos != std::string::npos) {
    root.replace(pos, 9, "csgo\\characters\\models");
}
```

Donc le menu ne voit que `csgo/characters/models`. C’est pour ça que les 26 outliers ont un miroir :

```text
characters/models/_compat/<mod_id>/...
```

Le miroir est un hardlink du `.vmdl_c` original ; les références matériaux du binaire restent celles du chemin d’origine, qui existe toujours dans `csgo/`.

Si tu lances l’internal depuis un autre dossier, remplace le scan root par :

```cpp
std::string root = gameDir + "\\csgo\\characters\\models";
```

Ne scanne pas `csgo/` entier : tu inclurais `materials`, les VPK et les animsets.

### 4.2 Precache avant SetModel

Le code existant :

```cpp
void PrecacheResource(const std::string& path) {
    CBufferString names;
    names.Insert(0, path.c_str(), -1, false);
    fnPrecache(IRS, &names, "");
}
```

Règles :

1. Toujours précacher le chemin `internal_path` (`.vmdl`) **avant** `SetModel`.
2. Ne pas précacher un `.vmdl_c` : le jeu attend la ressource logique `.vmdl` et résout le compilé.
3. Si le modèle est un miroir `_compat`, précache le chemin du miroir. Les matériaux restent résolus depuis le chemin d’origine.
4. Un modèle sans `PrecacheResource` peut apparaître invisible, rose, ou faire crash le client au premier rendu.

### 4.3 SetModel au bon moment

Le code actuel applique le modèle à `FRAME_RENDER_END` (stage 6) via `hkFrameStageNotify`. Garde ce moment : le pawn et les modèles sont valides, et le changement est appliqué une seule fois (`g_NeedSetModel`).

```cpp
if (stage == 6 && g_NeedSetModel) {
    ChangeModelNow(); // PrecacheResource(path); fnSetModel(pawn, path.c_str());
}
```

Ne rappelle pas `SetModel` à chaque frame. Si le serveur réapplique son modèle, le modèle local sera écrasé : c’est une limite du remplacement client, pas du pack.

### 4.4 Offsets et signatures

Le fichier contient des valeurs spécifiques au build :

- `dwLocalPlayerPawn = 0x233F698`
- pattern `fnSetModel`
- `ResourceSystem013`
- `CBufferString::Insert` (mangled `?Insert@CBufferString@@QEAAPEBDHPEBDH_N@Z`)
- `Source2Client002` + vtable `[36]` pour `FrameStageNotify`

Après une mise à jour CS2, ces valeurs peuvent bouger. Le pack ne les met pas à jour : re-dump les offsets avec ton outil habituel, puis rebuild l’internal. Un `SetModel` qui ne fait rien est presque toujours un offset/pattern mort, pas un problème de modèle.

### 4.5 Matériaux

Les `.vmdl_c` référencent des matériaux par chemins absolus, par exemple :

```text
characters/models/kolka/2026/megumin/mat/bodt.vmat
```

Le fichier réel doit être :

```text
csgo/characters/models/kolka/2026/megumin/mat/bodt.vmat_c
```

C’est pour cette raison qu’il ne faut **jamais** déplacer un `.vmdl_c` seul. `build_dist.py` préserve l’arbre et crée des alias quand l’auteur référence un chemin légèrement différent (`MATERIAL_ALIASES.md`).

Les 35 entrées restantes correspondent à **19 chemins uniques**. `tools/check_basegame.py` en a vérifié **18/19 dans le VPK du jeu installé** (`BASE_GAME_MATERIALS.md`). Le seul non résolu est `materials/models/weapons/v_models/arms/t_base_fingerless_glove.vmat`, référencé par les 9 modèles du Prisoners Pack (matériau de gant/bras) ; il n’existe pas dans le VPK CS2. Si ces modèles affichent des gants roses, c’est ce chemin qu’il faut fournir ou remplacer dans la source puis recompiler.

### 4.6 Ce qu’il ne faut pas faire

- Ne pas renommer un `.vmdl_c` ou son dossier « pour faire propre ».
- Ne pas copier uniquement le `.vmdl_c` sans `materials/`.
- Ne pas passer un chemin `characters/models/_compat/...` au precache si tu as copié le modèle à un autre endroit.
- Ne pas monter deux packs qui écrivent le même chemin matériau (voir collisions).
- Ne pas injecter un skeleton dans un `.vmdl_c` : c’est un format compilé. Voir section 5.

## 5. Skeleton et rigs

### 5.1 Contrat canonique CS2

Le skeleton de référence extrait du jeu est dans :

```text
rig/animation/skeletons/characters/worldmodel.vnmskel
```

Le contrat texte (74 os, nom + parent) est dans :

```text
rig/canonical_skeleton.txt
rig/canonical_skeleton.json
```

Hiérarchie principale :

```text
root_motion
└── pelvis
    ├── spine_0 -> spine_1 -> spine_2 -> spine_3
    │   ├── neck_0 -> head_0
    │   ├── clavicle_L -> arm_upper_L -> arm_lower_L -> hand_L
    │   └── clavicle_R -> arm_upper_R -> arm_lower_R -> hand_R
    ├── leg_upper_L -> leg_lower_L -> ankle_L -> ball_L
    └── leg_upper_R -> leg_lower_R -> ankle_R -> ball_R

root_motion
├── wpnPivot -> wpn -> wpnHand_L / wpnHand_R / wpnTip / wpnEnd
├── wpnAimIntent
└── attachWorld
```

Os optionnels/utiles : `attachHand_L/R`, `attachFoot_L/R`, `ball_L/R`, `wpnAimIntent`, `attachWorld`, les 5 chaînes de doigts par main (`finger_*_meta`, `0`, `1`, `2`).

### 5.2 Ce que signifie `rig_status`

| Statut | Nombre | Signification |
|---|---:|---|
| `canonical-linked` | **198** | Body complet, lié au skeleton/animgraph joueur CS2. Utilisable. |
| `first-person-arms` | **145** | Bras/viewmodel ou partie de corps. Pas un modèle joueur autonome. |
| `shared` | **6** | Animset/gants/ressource partagée. Ne pas afficher. |
| `accessory` | **1** | Manche/accessoire. |
| `prop` | **1** | `info_player_start`. |

Aucun body n’est en `needs-review`. Les 198 bodies ont un marqueur animgraph/skeleton ou physique dans le binaire compilé.

### 5.3 Pourquoi on n’« ajoute » pas un skeleton à un `.vmdl_c`

Un `.vmdl_c` est un **resource compilé** Source 2 : mesh, buffers, physique, matériaux, références d’animgraph et squelette sont sérialisés. On ne peut pas ajouter des os en éditant le binaire sans casser les offsets et les hashes.

Les modèles de cette catégorie sont des modèles serveur déjà riggés. Le travail utile est :

1. vérifier le contrat (`rig_status`) ;
2. garder les noms d’os canoniques et la casse `_L`/`_R` ;
3. garder `wpnPivot`/`wpn` et les attachments ;
4. recompiler depuis les sources si un modèle est réellement T-pose ou sans squelette.

### 5.4 Rigging d’une source non riggée

`tools/blender_cs2_rig.py` construit une armature canonique de 74 os et peut binder un mesh importé :

```bash
blender --background --python tools/blender_cs2_rig.py -- \
  --canonical rig/canonical_skeleton.json \
  --out rig/cs2_canonical.blend
```

Avec un mesh source :

```bash
blender --background --python tools/blender_cs2_rig.py -- \
  --canonical rig/canonical_skeleton.json \
  --mesh path/to/source.fbx \
  --out rig/rigged.blend
```

Le script utilise des positions de repos **approximatives** : c’est un template pour une source sans rig, pas un retargeter de précision. Pour un modèle déjà riggé, préserve le skinning d’origine. Pour compiler :

1. exporter en FBX/DMX depuis Blender ;
2. importer dans ModelDoc / le projet CS2 Workshop Tools ;
3. vérifier le skeleton, les poids, les matériaux, les hitboxes ;
4. compiler avec `resourcecompiler.exe` ;
5. packer en addon/VPK et monter avant le scan.

`resourcecompiler.exe` n’est pas présent dans l’installation CS2 actuelle (Workshop Tools non installés). Installe les outils Workshop pour compiler.

### 5.5 Pièges AG2 / casse / armes

- `root_motion` doit être le seul root ; `pelvis` son enfant.
- Les os doivent être en `_L` / `_R` **majuscule**. Un modèle avec `_l`/`_r` peut se binder à moitié ou T-pose.
- Ne renomme pas les **physics shapes** en même temps que les os : elles ont leur propre casse.
- `wpnPivot` et `wpn` sont souvent à l’identité ; c’est l’animgraph qui les drive. Si l’arme est mal placée, c’est ce couple qu’il faut ajuster, pas le mesh.
- Les bras first-person sont un asset séparé (`viewmodel.vnmskel`). Un body `worldmodel` ne fournit pas les bras.
- Un modèle sans `PHYS` peut rester visuellement correct mais n’a pas de hitbox/ragdoll : ce n’est pas un problème pour un remplacement local, mais c’est un problème pour du serveur.

## 6. Validation / régénération

Commandes :

```bash
python tools/gb_download.py --catalog-only     # métadonnées seulement
python tools/gb_download.py --refresh          # télécharge/extrait ce qui manque
python tools/gb_download.py --renormalize      # aplati les wrappers + .bz2
python tools/rig_profile.py                    # rig_index.json + RIG_REPORT.md
python tools/build_dist.py                     # dist/all + miroirs + alias
python tools/validate_pack.py                  # VALIDATION.md + validation.json
```

Résultat attendu après `validate_pack.py` :

```text
models=351 types={'body': 198, 'arms': 145, 'accessory': 1, 'shared': 6, 'prop': 1}
missing_models=0 missing_mirrors=0 no_mesh=0 missing_materials=35 needs_review=0
```

`missing_materials=35` est attendu : ce sont des références base-game/externes, listées dans `dist/all/VALIDATION.md`.

## 7. Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Le modèle n’apparaît pas dans le menu | Pas sous `characters/models` | Utiliser `MODEL_INDEX.internal_path` (miroir `_compat`) ou corriger le scan root. |
| Crash au moment de sélectionner | Modèle non précaché, chemin `.vmdl_c`, fichier absent | Précacher `precache_path`, vérifier `install_path`, rebuild l’index. |
| T-pose | Skeleton/AG2 incompatible, casse `_l/_r`, animgraph absent | Vérifier `rig_status`; utiliser le mod seul; recompiler depuis la source. |
| Modèle invisible / rose / noir | Matériaux introuvables | Lire `VALIDATION.md` et `MATERIAL_ALIASES.md`; vérifier le matériau base-game; installer le mod seul. |
| Mauvais modèle / texture d’un autre mod | Collision de chemins | Installer `custom_models/<mod_id>/game` au lieu du `dist/all` fusionné. |
| Modèle minuscule / géant / décalé | Échelle ou unités source | Corriger dans ModelDoc/Blender et recompiler; ne pas bricoler le `.vmdl_c`. |
| Armes/bras à la place du corps | `type=arms` sélectionné | Filtrer `type=body` dans le menu. |
| Le modèle se remet à celui du serveur | Le serveur réapplique son modèle | Remplacement local uniquement; tester hors serveur qui force les modèles. |
| Plus rien après une update CS2 | Offsets/pattern morts | Re-dump `dwLocalPlayerPawn`, `fnSetModel`, `FrameStageNotify`; rebuild. |
| `SetModel` ne fait rien | Pawn local null, mauvais stage, mauvais chemin | Vérifier `GetLocalPlayerInstance`, stage 6, chemin `.vmdl`, precache. |

## 8. Protocole agent LLM

Cette section est le contrat à donner à un agent qui doit intégrer le pack dans un internal. Elle remplace toute instruction de persona ou de style qui ne concernerait pas les assets.

### 8.1 Règles non négociables

1. Lire `dist/all/MODEL_INDEX.json` avant toute action. Ne jamais deviner un chemin.
2. Filtrer `type == "body"` et `rig_status == "canonical-linked"`.
3. Utiliser `precache_path` pour le precache et `internal_path` pour `SetModel`.
4. Copier `dist/all/csgo/*` dans `game/csgo/` en préservant l’arborescence.
5. Ne jamais déplacer/renommer un `.vmdl_c` ni son dossier.
6. Pour un outlier, utiliser le miroir `_compat`; ne pas déplacer l’original.
7. Pour une collision, installer le `game/` du mod concerné, pas le fusionné.
8. Vérifier `dist/all/VALIDATION.md` et `MATERIAL_ALIASES.md` avant de déclarer un modèle bon.
9. Lancer `python tools/validate_pack.py` après toute modification de l’arbre.
10. Rapporter le mod id, le chemin exact, le statut et les erreurs. Ne pas dire « ça marche » sans commande exécutée.

### 8.2 Prompt à copier pour un agent

```text
Tu intègres le pack CS2 « Server-Side Players » dans un internal existant.

Source de vérité :
- dist/all/MODEL_INDEX.json
- dist/all/VALIDATION.md
- dist/all/COLLISIONS.md
- dist/all/MATERIAL_ALIASES.md
- rig/RIG_REPORT.md

Procédure obligatoire :
1. Lis MODEL_INDEX.json et ne garde que type=body + rig_status=canonical-linked.
2. Pour chaque modèle choisi, lis internal_path, precache_path et install_path.
3. Copie dist/all/csgo/* dans game/csgo/ en conservant les chemins.
   Pour les 26 outliers, le miroir characters/models/_compat/... est déjà créé.
4. Dans l’internal, scanne uniquement game/csgo/characters/models.
5. Précache precache_path (extension .vmdl, jamais .vmdl_c) avant SetModel.
6. Appelle SetModel sur le pawn local au stage FRAME_RENDER_END (6), une seule fois.
7. Si un matériau manque, vérifie d’abord s’il est base-game dans VALIDATION.md,
   puis installe le mod seul depuis custom_models/<mod_id>/game/.
8. Si un chemin est en collision, n’utilise pas dist/all pour ce mod :
   utilise custom_models/<mod_id>/game/.
9. Après modification, exécute python tools/validate_pack.py et rapporte
   missing_models, missing_mirrors, no_mesh, missing_materials, needs_review.
10. Ne renomme jamais un .vmdl_c. Ne déplace jamais un modèle hors de son arbre.
    N’injecte pas de skeleton dans un .vmdl_c compilé : recompile depuis la source.

Réponse attendue : tableau mod_id | model | type | rig_status | internal_path |
statut de copie | matériaux manquants | action. Puis les commandes exécutées et
les résultats exacts. Aucune affirmation non vérifiée.
```

## 9. Crédits et licences

- Les 137 mods proviennent de GameBanana, catégorie **25415 — Server-Side Players** (CS2). Les auteurs sont listés dans `custom_models/CATALOG.md` et dans chaque `mod.json`.
- Les modèles, textures et matériaux appartiennent à leurs auteurs. Ce pack est une copie locale pour ton usage ; ne le republie pas sans autorisation des auteurs.
- Le skeleton `worldmodel.vnmskel` a été extrait localement de l’installation CS2 pour la validation ; il n’est pas destiné à être redistribué.
- Outils utilisés : Python 3.11, `requests`, `py7zr`, `rarfile`, 7-Zip/bsdtar, ValveResourceFormat / Source2Viewer CLI 21.2.

## 10. Limites connues

- `dist/all` fusionne 137 mods. Trois chemins sont en collision ; pour les mods 474395 et 578068, utilise l’arbre par mod.
- 35 références matériaux (19 chemins uniques) ne sont pas dans le pack : 18/19 sont vérifiés base-game, 1 est introuvable (`t_base_fingerless_glove.vmat`, Prisoners Pack). Voir `dist/all/BASE_GAME_MATERIALS.md`.
- 145 entrées sont des bras first-person ou des parties de corps, pas des joueurs complets. Le menu doit les filtrer.
- Les `.vmdl_c` n’ont pas été modifiés. Le pack valide et classe les skeletons existants ; il n’invente pas de rig dans un binaire compilé. Pour une source non riggée, `tools/blender_cs2_rig.py` fournit l’armature canonique, mais le script Blender n’a pas été exécuté ici (Blender/bpy absent de la machine).
- Les offsets de l’internal (`dwLocalPlayerPawn`, `fnSetModel`, vtable 36) sont propres au build CS2 actuel et doivent être re-dump après une update.
