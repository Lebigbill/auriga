# Auriga

Course de chars romains en 3D, jouable dans le navigateur : en solo, en écran partagé ou en ligne avec des amis.

**Jouer :** https://auriga-sooty.vercel.app

## Contenu

- `index.html` : le jeu complet, dans un seul fichier (Three.js chargé depuis un CDN).
- `modeles/` : le cheval et les trois auriges réalistes (le Barbu, le Vétéran, le Jeune Numide), générés avec [Meshy](https://www.meshy.ai) puis adaptés au jeu (squelettes, poses, niveaux de détail, textures compressées). Le jeu les charge au démarrage ; s'ils ne se chargent pas, il garde ses modèles sculptés.
- `outils/meshy/` : les modèles d'origine et les scripts qui produisent `modeles/` (voir `outils/meshy/LISEZMOI.md`). Ce dossier n'est pas mis en ligne.
- **Arènes et circuits** : neuf décors. Cinq arènes ovales (Circus Maximus, désert, nuit, orage à Capoue, hippodrome de Constantinople avec l'obélisque de Théodose, la colonne serpentine, le quadrige de bronze et Sainte-Sophie) et quatre circuits avec virages à gauche et à droite : la Via Sacra au Forum, le Champ de Mars, Alexandrie (jetée de l'Heptastade, épingle au pied du Phare, port et navires) et la Via Appia (tombeaux, pyramides, mausolée de Caecilia Metella, aqueduc, pins parasols).
- `ciel/` : ciels photographiés à 360° (fichiers HDR) qui éclairent chaque arène. Ils viennent de [Poly Haven](https://polyhaven.com), sous licence CC0, par l'intermédiaire des exemples de Three.js. Le jeu en charge un seul, celui de l'arène choisie, sauf en qualité Basse.
- Sons et musique : la foule, les acclamations, le galop, le fracas des naufrages, les ébrouements des chevaux et la musique du menu sont de vrais enregistrements de [VidAssets](https://vidassets.io) (*Music/SFX by VidAssets — https://vidassets.io*). Leur licence interdit de les diffuser comme fichiers séparés : ils ne sont donc **pas** dans ce dépôt, mais dans le stockage Supabase du projet (dossier public `auriga-sons`), d'où le jeu les charge. S'ils ne se chargent pas, les sons de synthèse du jeu prennent le relais. Le fouet, la buccina et le roulement des roues restent des sons de synthèse.
- Le spectacle autour de la piste est construit en code : une foule de personnages 3D (plus de 5 000 dans le Circus Maximus) qui suit les chars des yeux, se lève et lève les bras aux dépassements, aux naufrages et à l'arrivée ; la loge de l'empereur (pulvinar) avec l'impératrice, des sénateurs, des gardes, des porte-enseignes, des musiciens (cornu, tuba, orgue hydraulique), la mappa qu'il lâche au départ et son salut au vainqueur sous une pluie de pétales ; et un défilé qui présente chaque aurige avant le départ (touche Entrée ou Échap pour le passer, désactivable dans Réglages). En ligne, tous les joueurs voient le même défilé, réglé par l'hôte, et il est passé quand chacun l'a demandé.
- Replays comme à la télévision (solo et écran partagé à un seul écran) : après un naufragium et à l'arrivée, le jeu monte lui-même un replay en plusieurs plans (tribune, vue aérienne, travelling, face à l'attelage, ras du sol, caméra embarquée sur la roue), en évitant les plans masqués par le décor. Si les deux premiers, ou le joueur et son voisin, franchissent la ligne à moins d'un quart de seconde, la course se termine par un photo finish (image figée sépia, écart en mètres et en secondes). Le podium propose « Revoir l'arrivée ». Échap, Entrée ou un bouton de manette passent le replay.
- Conduite et pièges :
  - **Dérapage** : freiner en braquant fort à pleine vitesse fait glisser l'arrière du char ; à la sortie d'un dérapage tenu, l'attelage repart avec un élan.
  - **Aspiration** : derrière un autre char, la résistance baisse et une jauge bleue se remplit ; en déboîtant jauge pleine, on prend un élan.
  - **Chausse-trapes** (touche X, 2 par course) : des pointes de fer lâchées derrière soi, qui blessent les chevaux de l'adversaire qui passe dessus.
  - **Pièges de la piste** (désactivables dans Réglages) : sable meuble (ou boue en ville) qui freine, amphores qui se brisent et laissent une flaque d'huile glissante, pierres qui secouent le char.
  - La caméra suit le virage et tremble à grande vitesse, des traits de vitesse apparaissent, la manette vibre aux chocs.
- **Entraînement** : un tutoriel guidé en douze leçons avec Magister, l'instructeur (conduite, borne, fouet, dérapage, aspiration, coup de faux, pilum, chausse-trapes, pièges, faveur de la foule). Tab ou le bouton Select passe une leçon. Le premier entraînement terminé rapporte 50 deniers.
- L'IA cherche l'aspiration dans les lignes droites, évite les pièges, lâche des chausse-trapes et commet des erreurs selon la difficulté. En Novice et en Aurige, elle reste un peu plus proche du joueur (léger élastique), pas en Champion ni dans la course du jour.
- Le jeu en ligne et les classements passent par Supabase (Realtime et tables `auriga_*`). La clé présente dans le code est la clé publique, prévue pour être visible ; les données sont protégées par les règles d'accès de la base.
- **Anti-triche** : avec un profil en ligne, les deniers, la carrière, l'écurie, les améliorations et les achats de l'atelier sont tenus par le serveur. Le navigateur ne fait que demander : le serveur note le départ de chaque course, vérifie à l'arrivée que la durée réelle, le temps annoncé et le classement sont possibles, puis calcule lui-même les gains (paris compris, avec une cote plafonnée à VIII). Une course ne compte qu'une fois, une seule course peut être en cours par profil, et les gains sont plafonnés à 25 000 deniers par jour. Les meilleurs temps, les fantômes, les points de faction et le classement en ligne ne sont acceptés que pour une course que le serveur a vue partir. Sans connexion au serveur, la partie reste jouable, mais ce qui est gagné hors ligne reste dans ce navigateur.

## Mise en ligne

Le site est hébergé sur Vercel (projet `auriga`), qui déploie à partir de la branche `main` de ce dépôt.

## Jouer en local

Servez le dossier (les ciels photographiés et les modèles réalistes ne se chargent pas si on ouvre simplement le fichier) :

```bash
python3 -m http.server 8000
```

Puis ouvrez http://localhost:8000 dans un navigateur récent.
