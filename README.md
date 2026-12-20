# Auriga

Course de chars romains en 3D, jouable dans le navigateur : en solo, en écran partagé ou en ligne avec des amis.

**Jouer :** https://auriga-sooty.vercel.app

## Contenu

- `index.html` : le jeu complet, dans un seul fichier (Three.js chargé depuis un CDN).
- Le jeu en ligne et les classements passent par Supabase (Realtime et tables `auriga_*`). La clé présente dans le code est la clé publique, prévue pour être visible ; les données sont protégées par les règles d'accès de la base.

## Mise en ligne

Le site est hébergé sur Vercel. Chaque envoi sur la branche `main` met le site à jour.

## Jouer en local

Ouvrez `index.html` dans un navigateur récent, ou servez le dossier :

```bash
python3 -m http.server 8000
```
