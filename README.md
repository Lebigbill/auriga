# Auriga

Course de chars romains en 3D, jouable dans le navigateur : en solo, en écran partagé ou en ligne avec des amis.

**Jouer :** https://auriga-sooty.vercel.app

## Contenu

- `index.html` : le jeu complet, dans un seul fichier (Three.js chargé depuis un CDN).
- `ciel/` : ciels photographiés à 360° (fichiers HDR) qui éclairent chaque arène. Ils viennent de [Poly Haven](https://polyhaven.com), sous licence CC0, par l'intermédiaire des exemples de Three.js. Le jeu en charge un seul, celui de l'arène choisie, sauf en qualité Basse.
- Le jeu en ligne et les classements passent par Supabase (Realtime et tables `auriga_*`). La clé présente dans le code est la clé publique, prévue pour être visible ; les données sont protégées par les règles d'accès de la base.

## Mise en ligne

Le site est hébergé sur Vercel (projet `auriga`), qui déploie à partir de la branche `main` de ce dépôt.

## Jouer en local

Servez le dossier (les ciels photographiés ne se chargent pas si on ouvre simplement le fichier) :

```bash
python3 -m http.server 8000
```

Puis ouvrez http://localhost:8000 dans un navigateur récent.
