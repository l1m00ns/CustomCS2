# CustomCS2

**137 mods de joueurs server-side pour Counter-Strike 2, téléchargés, normalisés, indexés et validés.**

[![Release](https://img.shields.io/github/v/release/l1m00ns/CustomCS2?sort=semver)](https://github.com/l1m00ns/CustomCS2/releases/latest)
![Mods](https://img.shields.io/badge/GameBanana_mods-137%2F137-brightgreen)
![Indexed models](https://img.shields.io/badge/indexed_models-351-blue)
![Body models](https://img.shields.io/badge/body_models-198-success)
![Validation](https://img.shields.io/badge/missing_models-0-success)
![Skeleton](https://img.shields.io/badge/canonical_bones-74-purple)

> **Pack complet :** [release `v1.0.0`](https://github.com/l1m00ns/CustomCS2/releases/latest) · **Guide d’intégration :** [`HowToUse.md`](HowToUse.md) · **Index internal :** [`dist/all/MODEL_INDEX.json`](dist/all/MODEL_INDEX.json) · **Catalogue exhaustif :** [`catalog.json`](catalog.json) · **Catalogue lisible :** [`custom_models/CATALOG.md`](custom_models/CATALOG.md)

---

## Téléchargement

Le pack binaire complet est dans la **release GitHub** :

**[CustomCS2 v1.0.0 — CustomCS2-v1.0.0.7z](https://github.com/l1m00ns/CustomCS2/releases/latest)**

- Archive : `CustomCS2-v1.0.0.7z` (696 MiB ; 1,50 Go décompressé)
- Contenu : `dist/all/csgo/` (arbre drop-in), `HowToUse.md`, `MODEL_INDEX.json`, les rapports et les arbres de secours des deux mods en collision.
- SHA-256 : `a5adda7218f275951f9de6c894bb0fc4a4f435014218db7e1dfc7e636107c090`

Le dépôt Git contient aussi l’arbre compilé complet dans `dist/all/csgo/` (1,5 Go) pour que tous les modèles soient directement présents dans le repository. La release reste l’archive unique recommandée pour installer le pack sans cloner 1,5 Go d’historique. Compte un clone initial lourd.

### Installation rapide

```text
1. Télécharger CustomCS2-v1.0.0.7z
2. Extraire l’archive
3. Copier le CONTENU de dist/all/csgo/ dans :
   ...\Counter-Strike Global Offensive\game\csgo\
4. Fusionner les dossiers, ne pas remplacer le dossier csgo entier
5. Lire HowToUse.md avant de toucher aux collisions ou aux offsets
```

Sous Windows, l’équivalent en ligne de commande :

```bat
robocopy "CustomCS2\dist\all\csgo" "C:\Program Files (x86)\Steam\steamapps\common\Counter-Strike Global Offensive\game\csgo" /E
```

> Le pack est livré en **fichiers loose**, pas en VPK. L’internal scanne `csgo\characters\models` et précache des chemins `.vmdl` ; un VPK fonctionne seulement si les mêmes chemins internes sont montés avant le scan.

---

## Contenu vérifié

| Élément | Valeur |
|---|---:|
| Mods GameBanana — catégorie **25415 / Server-Side Players** | **137 / 137** |
| Modèles compilés `.vmdl_c` | **362** |
| Modèles indexés pour l’internal | **351** |
| Modèles `body` jouables | **198** |
| Bras first-person / parties de corps | **145** |
| Ressources partagées | **6** |
| Accessoire | **1** |
| Prop (`info_player_start`) | **1** |
| Miroirs de compatibilité `characters/models/_compat/...` | **26** |
| Réparations de chemins matériaux | **41** |
| Collisions de chemins | **3** |
| Body `canonical-linked` | **198 / 198** |
| Body `needs-review` | **0** |
| Modèles indexés absents | **0** |
| Miroirs absents | **0** |
| Modèles sans mesh MDAT/MVTX | **0** |
| Os du skeleton canonique | **74** |

**362 − 351 = 11 entrées non indexées** : 10 doublons de modèles `Gameserver` identiques et 1 conflit de chemin documenté. Aucun modèle unique n’a été perdu.

### Validation matériaux

- **35 entrées** de matériaux manquants dans le pack, correspondant à **19 chemins uniques**.
- **18 / 19** ont été vérifiés dans le VPK CS2 installé (`dist/all/BASE_GAME_MATERIALS.md`).
- **1** reste introuvable : `materials/models/weapons/v_models/arms/t_base_fingerless_glove.vmat`, référencé par les **9 modèles du Prisoners Pack** (matériau de gant/bras). Voir les limites connues.

---

## Ce qui est versionné ici

```text
.
├── README.md
├── catalog.json                        # catalogue exhaustif : 137 mods, 362 sources, 351 indexés, 376 fichiers de release
├── HowToUse.md                         # guide complet : installation, internal, rig, dépannage
├── Method/
│   └── customodelchanger.cpp           # internal existant : scan, precache, SetModel
├── custom_models/
│   ├── CATALOG.md                      # 137 mods + auteurs + liens GameBanana
│   ├── catalog.json                    # métadonnées complètes
│   └── catalog.tsv
├── dist/
│   ├── all/
│   │   ├── csgo/                       # arbre compilé drop-in (1,5 Go, versionné)
│   │   ├── MODEL_INDEX.json            # source de vérité pour l’internal
│   │   ├── VALIDATION.md
│   │   ├── COLLISIONS.md
│   │   ├── MATERIAL_ALIASES.md
│   │   ├── BASE_GAME_MATERIALS.md
│   │   ├── README.md
│   │   └── rig/                        # copie des contrats de skeleton
│   └── data/collisions/                # copies perdantes des 3 collisions
├── rig/
│   ├── canonical_skeleton.txt          # 74 os, nom + parent
│   ├── canonical_skeleton.json
│   ├── RIG_REPORT.md
│   ├── rig_index.json                  # profils des 362 modèles
│   └── animation/skeletons/characters/
│       ├── worldmodel.vnmskel
│       └── viewmodel.vnmskel
└── tools/
    ├── gb_download.py                  # catalogue + téléchargement + extraction
    ├── build_catalog.py                # génère catalog.json racine
    ├── rig_profile.py                  # classification et rig index
    ├── build_dist.py                   # fusion, miroirs, alias matériaux
    ├── validate_pack.py                # validation finale
    ├── check_basegame.py               # vérification dans le VPK du jeu
    └── blender_cs2_rig.py              # armature canonique pour source non riggée
```

Les dossiers `characters/`, `materials/`, `skins/`, `effects/`, `extras/` et `custom_models/<mod_id>/` de la machine locale sont des sources de travail : ils ne sont pas poussés dans Git. `gb_download.py` permet de les reconstruire. Les binaires tiers `tools/source2viewer/` et `tools/7zip/` sont également exclus. Les 1,5 Go de `dist/all/csgo/`, eux, sont bien versionnés.

---

## Démarrage dans l’internal

`dist/all/MODEL_INDEX.json` est la seule source de vérité. Chaque entrée contient :

| Champ | Rôle |
|---|---|
| `mod_id`, `mod_name`, `author` | identification et crédits |
| `type` | `body`, `arms`, `shared`, `accessory`, `prop` |
| `rig_status` | `canonical-linked`, `first-person-arms`, `shared`, etc. |
| `install_path` | fichier réel dans `csgo/` (`.vmdl_c`) |
| `internal_path` | chemin à passer à `SetModel` (`.vmdl`) |
| `precache_path` | chemin à précacher avant `SetModel` (`.vmdl`) |
| `materials` | matériaux référencés par le modèle |
| `notes` | avertissements éventuels |

### Règles minimales

```cpp
// 1. Scanner uniquement les modèles de joueur
std::string root = gameDir + "\\csgo\\characters\\models";

// 2. Ne garder que les vrais corps jouables
if (entry.type != "body" || entry.rig_status != "canonical-linked") continue;

// 3. Précacher le chemin logique .vmdl, jamais le .vmdl_c
PrecacheResource(entry.precache_path);

// 4. Appliquer au pawn local au stage FRAME_RENDER_END (6), une seule fois
fnSetModel(localPawn, entry.internal_path.c_str());
```

- `internal_path` est déjà en `.vmdl` : le jeu résout le `.vmdl_c` compilé.
- Les **26 outliers** sont exposés par des miroirs `characters/models/_compat/<mod_id>/...` ; le `.vmdl_c` original et ses matériaux restent à leur emplacement d’origine.
- `type == "arms"` ne doit **pas** être proposé comme modèle de joueur : ce sont des bras/viewmodels ou des parties de corps.
- Les offsets de `Method/customodelchanger.cpp` (`dwLocalPlayerPawn`, `fnSetModel`, vtable `FrameStageNotify`) sont propres au build CS2 actuel. Après une update du jeu, il faut les re-dumper.

Le détail complet — scan root, precache, stage 6, collisions, matériaux, dépannage — est dans **[`HowToUse.md`](HowToUse.md)**.

---

## Collisions

Trois chemins sont écrits par plusieurs mods. Le premier mod dans l’ordre numérique gagne dans l’arbre fusionné ; les copies perdantes sont conservées dans `dist/data/collisions/<mod_id>/`.

| Chemin | Mod perdant | Arbre de secours |
|---|---|---|
| `materials/skeleton_body.vmat_c` | 474395 | `custom_models/474395_Banan-Rola-Player-Model/game/` |
| `materials/skeleton_body_vmat_g_tambientocclusion_9782fd5c.vtex_c` | 474395 | `custom_models/474395_Banan-Rola-Player-Model/game/` |
| `characters/models/toppi/gfl2/gfl2_makiatto_dress.vmdl_c` | 578068 | `custom_models/578068_Makiatto-Girls-Frontline-2/game/` |

Pour utiliser un mod perdant, installe **son arbre `game/` complet** au lieu du `dist/all` fusionné, ou copie son arbre de secours par-dessus. Les deux arbres complets sont inclus dans l’archive de release.

---

## Skeleton et rigs

Les `.vmdl_c` sont des ressources **compilées** : on ne peut pas y injecter proprement de nouveaux os. Le pack ne prétend pas le faire. Il fournit :

- `rig/animation/skeletons/characters/worldmodel.vnmskel` — skeleton joueur extrait de l’installation CS2 ;
- `rig/animation/skeletons/characters/viewmodel.vnmskel` — skeleton first-person ;
- `rig/canonical_skeleton.txt` / `.json` — contrat de **74 os** avec parents et casse `_L`/`_R` ;
- `rig/rig_index.json` — profil de chacun des 362 modèles ;
- `tools/blender_cs2_rig.py` — armature canonique pour une source **non riggée** ;
- `rig/RIG_REPORT.md` — bilan humain.

**198 / 198 bodies** sont `canonical-linked` et **0** est `needs-review`. Les 145 bras, 6 ressources partagées, 1 accessoire et 1 prop ne sont pas des corps jouables.

Pour une source non riggée, le script Blender construit l’armature, mais le résultat doit être importé dans les Workshop Tools, vérifié (poids, hitboxes, matériaux), puis recompilé avec `resourcecompiler.exe`. Le script n’a pas été exécuté dans cet environnement : Blender/bpy n’y est pas installé.

---

## Validation et régénération

```bash
python tools/validate_pack.py
```

Sortie attendue :

```text
models=351 types={'body': 198, 'arms': 145, 'accessory': 1, 'shared': 6, 'prop': 1}
missing_models=0 missing_mirrors=0 no_mesh=0 missing_materials=35 needs_review=0
```

Régénération complète :

```bash
pip install requests py7zr rarfile

python tools/gb_download.py --catalog-only     # métadonnées GameBanana
python tools/gb_download.py                    # télécharge/extrait les 137 mods
python tools/rig_profile.py                    # rig_index.json + RIG_REPORT.md
python tools/build_dist.py                     # dist/all + miroirs + alias
python tools/validate_pack.py                  # VALIDATION.md + validation.json
python tools/check_basegame.py --csgo "E:/SteamLibrary/steamapps/common/Counter-Strike Global Offensive/game/csgo"
```

Le téléchargement des sources représente ~1,1 Go d’archives et ~1,5 Go d’assets extraits. Le script est resumable : un mod `complete` est ignoré sauf avec `--force`.

---

## Limites connues

1. **Un matériau introuvable** : `materials/models/weapons/v_models/arms/t_base_fingerless_glove.vmat` (9 modèles Prisoners Pack). Les 18 autres références uniques sont présentes dans le VPK CS2. Si les gants apparaissent roses, fournir/remplacer ce matériau dans la source puis recompiler.
2. **Trois collisions** de chemins, documentées ci-dessus. Pour les mods 474395 et 578068, ne pas utiliser l’arbre fusionné seul.
3. **145 entrées `arms`** : ce ne sont pas des joueurs complets ; le menu de l’internal doit filtrer `type == "body"`.
4. **Aucun `.vmdl_c` modifié** : les skeletons existants sont validés/classés, pas réécrits. Pour une source sans rig, passer par Blender + Workshop Tools.
5. **Offsets propres au build** : après une update CS2, re-dump `dwLocalPlayerPawn`, le pattern `fnSetModel` et la vtable `FrameStageNotify`.
6. **Pas de VPK** : le pack est volontairement en loose files pour que le scan `characters/models` et les chemins matériaux restent inchangés.

---

## Crédits

Les 137 mods viennent de **GameBanana — Counter-Strike 2 / Skins / Server-Side Players (catégorie 25415)**. La liste complète, les liens et les auteurs sont dans [`custom_models/CATALOG.md`](custom_models/CATALOG.md).

| Auteur | Mods |
|---|---:|
| NOZB | 96 |
| kolkazadrot | 11 |
| ToppiToppi | 8 |
| Levchik | 4 |
| ZaihnY | 4 |
| Wcsnik | 3 |
| nuclear silo | 2 |
| twyxe | 2 |
| Night Fighter | 2 |
| p0Pu1ar | 1 |
| five5laps | 1 |
| Stepanof | 1 |
| Kuristaja | 1 |
| Darnias | 1 |

**Licences :** les modèles, textures et matériaux appartiennent à leurs auteurs respectifs. Ce dépôt ne donne aucune licence globale sur ces assets. Avant une redistribution publique ou commerciale, vérifie les conditions de chaque mod sur GameBanana et contacte son auteur. Le code des scripts de ce dépôt est fourni tel quel, sans garantie.

Le fichier `worldmodel.vnmskel` a été extrait localement de l’installation CS2 pour la validation ; il n’est pas destiné à être redistribué comme asset de jeu.

---

## Outils utilisés

- Python 3.11, `requests`, `py7zr`, `rarfile`
- 7-Zip / `bsdtar` pour les archives RAR/7z
- ValveResourceFormat / Source2Viewer CLI 21.2 pour l’inspection des ressources et l’extraction du skeleton
- ImGui / DX11 / MinHook pour l’internal existant (`Method/customodelchanger.cpp`)

## Liens

- [GameBanana — Server-Side Players (25415)](https://gamebanana.com/mods/cats/25415)
- [Guide d’intégration complet](HowToUse.md)
- [Index des 351 modèles](dist/all/MODEL_INDEX.json)
- [Rapport de validation](dist/all/VALIDATION.md)
- [Catalogue des 137 mods](custom_models/CATALOG.md)
- [Release v1.0.0](https://github.com/l1m00ns/CustomCS2/releases/latest)

---

*Dernière génération : 11 décembre 2026. Destiné aux configurations server-side : vérifie quels assets doivent être déployés côté serveur et côté client, et précache toujours les chemins `.vmdl` avant `SetModel`.*
