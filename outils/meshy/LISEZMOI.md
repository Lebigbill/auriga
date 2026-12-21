# Préparation des modèles réalistes (Meshy)

Le cheval et les trois auriges du jeu ont été générés avec [Meshy](https://www.meshy.ai) (texte → modèle 3D texturé, puis squelette pour les auriges).
Ce dossier contient les fichiers d'origine et les scripts qui les transforment en `modeles/*.bin` et `modeles/*.jpg`, les fichiers que le jeu charge.
Il n'est pas mis en ligne (voir `.vercelignore`).

## Fichiers d'origine (`sources/`)

- `cheval.glb` : cheval bai texturé (Meshy 6, environ 30 000 triangles).
- `aurige_rig.glb` : aurige texturé (« le Barbu »), avec le squelette automatique de Meshy (24 os), en pose A.
- Les deux autres auriges (« le Vétéran » et « le Jeune Numide ») ne sont pas dans ce dossier : leurs fichiers d'origine (`aurige2_rig.glb`, `aurige3_rig.glb`, environ 11 Mo chacun) restent téléchargeables depuis le compte Meshy.
- `*_apercu.png` : rendus d'aperçu fournis par Meshy.

## Cheval

Le cheval Meshy est recalé sur le cheval sculpté du jeu, pour réutiliser son squelette, ses allures, ses crins simulés et son harnais :

1. `rigid.py` : mise à l'échelle et orientation (sol en y = 0, avant vers +z).
2. `warp.py` : correspondances entre les deux chevaux (anneaux sur les jambes, le tronc et l'encolure ; recalage de la tête).
3. `stage2.py` : déformation lisse (plaque mince) du cheval Meshy vers la silhouette du cheval sculpté.
4. `final_horse.py` : lissage des zones pliées, queue aplatie (remplacée par les crins simulés), poids du squelette et masques de robe reportés depuis le cheval sculpté, niveaux de détail, textures. Écrit `modeles/cheval.bin` et `modeles/cheval_*.jpg`.

Les étapes 2 à 4 lisent `horse_proc.json`, l'export du cheval sculpté : il se régénère avec `exporte_cheval.js`, sur une copie du jeu servie en local qui expose `window.__dbg = { HORSE }`.

Dans le jeu, la texture baie est recolorée pour les quatre robes (bai, alezan, noir, gris pommelé), en gardant le relief et les détails de la texture.

## Aurige

`prep_driver.py` (un aurige à la fois) :

1. remet l'aurige de la pose A dans la pose de repos du jeu (bras le long du corps, jambes droites, pieds vers l'avant) ;
2. ferme les mains (Meshy ne fournit pas d'os de doigts) ;
3. reporte les poids des 24 os de Meshy sur les 17 os du squelette `HUMAN` du jeu ;
4. calcule les articulations, les repères de la tête (yeux, calotte) et le creux des poings (où passent les rênes) ;
5. écrit `modeles/<nom>.bin` et `modeles/<nom>_*.jpg`.

Les trois auriges ont le même costume (tunique blanche, que le jeu teint aux couleurs de l'équipe) ; seuls le visage, la peau et la stature changent. Dans le jeu, le choix se fait dans l'atelier (onglet « Aurige ») et chaque adversaire en reçoit un au hasard.

`mkpose.py` écrit un GLB de contrôle de la pose obtenue.

## Lancer

```bash
npm install
```

```bash
python3 rigid.py && python3 warp.py && python3 stage2.py && python3 final_horse.py
```

```bash
python3 prep_driver.py sources/aurige_rig.glb aurige
```

```bash
python3 prep_driver.py sources/aurige2_rig.glb aurige2
```

```bash
python3 prep_driver.py sources/aurige3_rig.glb aurige3
```

Il faut Python 3 avec numpy, scipy et Pillow, et Node.js pour la simplification des maillages (meshoptimizer).

## Format des fichiers `.bin`

En-tête de 4 lettres (`AUR1` pour le cheval, `AURD` pour l'aurige), puis des tableaux consécutifs (petit-boutiste) : positions (float32), normales (int16 normalisés), UV (uint16 normalisés), os (uint8 ×4), poids (uint8 ×4), puis trois listes de triangles (uint16) pour les niveaux de détail. Le cheval ajoute des masques de robe et l'occlusion ambiante ; l'aurige ajoute, juste après son en-tête, un bloc JSON (articulations et repères).
