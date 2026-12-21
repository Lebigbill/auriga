# Auriga

Course de chars romains en 3D, jouable dans le navigateur : en solo, en écran partagé ou en ligne avec des amis.

**Jouer :** https://auriga-sooty.vercel.app

## Contenu

- `index.html` : le jeu complet, dans un seul fichier (Three.js chargé depuis un CDN).
- `modeles/` : le cheval et les trois auriges réalistes (le Barbu, le Vétéran, le Jeune Numide), générés avec [Meshy](https://www.meshy.ai) puis adaptés au jeu (squelettes, poses, niveaux de détail, textures compressées). Le jeu les charge au démarrage ; s'ils ne se chargent pas, il garde ses modèles sculptés.
- `outils/meshy/` : les modèles d'origine et les scripts qui produisent `modeles/` (voir `outils/meshy/LISEZMOI.md`). Ce dossier n'est pas mis en ligne.
- `ciel/` : ciels photographiés à 360° (fichiers HDR) qui éclairent chaque arène. Ils viennent de [Poly Haven](https://polyhaven.com), sous licence CC0, par l'intermédiaire des exemples de Three.js. Le jeu en charge un seul, celui de l'arène choisie, sauf en qualité Basse.
- Sons et musique : la foule, les acclamations, le galop, le fracas des naufrages, les ébrouements des chevaux et la musique du menu sont de vrais enregistrements de [VidAssets](https://vidassets.io) (*Music/SFX by VidAssets — https://vidassets.io*). Leur licence interdit de les diffuser comme fichiers séparés : ils ne sont donc **pas** dans ce dépôt, mais dans le stockage Supabase du projet (dossier public `auriga-sons`), d'où le jeu les charge. S'ils ne se chargent pas, les sons de synthèse du jeu prennent le relais. Le fouet, la buccina et le roulement des roues restent des sons de synthèse.
- Le spectacle autour de la piste est construit en code : une foule de personnages 3D (plus de 5 000 dans le Circus Maximus) qui suit les chars des yeux, se lève et lève les bras aux dépassements, aux naufrages et à l'arrivée ; la loge de l'empereur (pulvinar) avec l'impératrice, des sénateurs, des gardes, des porte-enseignes, des musiciens (cornu, tuba, orgue hydraulique), la mappa qu'il lâche au départ et son salut au vainqueur sous une pluie de pétales ; et, en solo et en écran partagé, un défilé qui présente chaque aurige avant le départ (touche Entrée ou Échap pour le passer, désactivable dans Réglages).
- Replays comme à la télévision (solo et écran partagé à un seul écran) : après un naufragium et à l'arrivée, le jeu monte lui-même un replay en plusieurs plans (tribune, vue aérienne, travelling, face à l'attelage, ras du sol, caméra embarquée sur la roue), en évitant les plans masqués par le décor. Si les deux premiers, ou le joueur et son voisin, franchissent la ligne à moins d'un quart de seconde, la course se termine par un photo finish (image figée sépia, écart en mètres et en secondes). Le podium propose « Revoir l'arrivée ». Échap, Entrée ou un bouton de manette passent le replay.
- Le jeu en ligne et les classements passent par Supabase (Realtime et tables `auriga_*`). La clé présente dans le code est la clé publique, prévue pour être visible ; les données sont protégées par les règles d'accès de la base.

## Mise en ligne

Le site est hébergé sur Vercel (projet `auriga`), qui déploie à partir de la branche `main` de ce dépôt.

## Jouer en local

Servez le dossier (les ciels photographiés et les modèles réalistes ne se chargent pas si on ouvre simplement le fichier) :

```bash
python3 -m http.server 8000
```

Puis ouvrez http://localhost:8000 dans un navigateur récent.
