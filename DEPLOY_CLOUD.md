# Déploiement permanent - SAHEL-THERM AI

Objectif : une URL fixe qui n'expire jamais, accessible sur téléphone et par tes amis.

## 1. Mettre le code sur GitHub (une seule fois)

Le dépôt sera créé et poussé avec la commande :

```bash
gh repo create TON_PSEUDO/sahel-therm-ai --public --source . --remote origin --push
```

Remplace `TON_PSEUDO` par ton identifiant GitHub. Si le dépôt existe déjà :

```bash
git remote add origin https://github.com/TON_PSEUDO/sahel-therm-ai.git
git push -u origin main
```

## 2. Déployer sur Streamlit Community Cloud (gratuit)

1. Ouvre https://share.streamlit.io et connecte-toi avec **GitHub**.
2. Clique sur **New app**.
3. Choisis : repository `sahel-therm-ai`, branch `main`, main file `app.py`.
4. Clique sur **Deploy**.

Tu obtiens une URL permanente du type :

```text
https://TON_PSEUDO-sahel-therm-ai.streamlit.app
```

Elle ne change plus, même si tu éteins ton Mac.

## 3. Installer sur le téléphone (appli)

- iPhone : ouvre l'URL dans Safari → bouton **Partager** → **Sur l'écran d'accueil**.
- Android : ouvre l'URL dans Chrome → menu ⋮ → **Installer l'application** / **Ajouter à l'écran d'accueil**.

L'icône `S` apparaît sur l'écran d'accueil et l'app s'ouvre en plein écran.

## 4. Mettre à jour après une modification

```bash
git add .
git commit -m "Mise à jour"
git push
```

Streamlit Cloud redéploie automatiquement en quelques minutes.

## Notes

- Le mode démonstration est inclus (`data/mali_grid_DEMO.csv`) : l'app fonctionne tout de suite.
- `static/` contient le manifeste, le service worker et les icônes PWA.
- Pour les vraies données satellitaires, il faudra un compte Google Earth Engine (le mode `--gee` reste local).
