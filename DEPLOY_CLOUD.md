# Hébergement permanent - SAHEL-THERM AI ✅

**EN LIGNE :** https://sahel-therm-ai.onrender.com

Le site est déployé sur Render depuis le dépôt GitHub :
https://github.com/mamadoukolykeita-arch/sahel-therm-ai

- Le `Dockerfile` installe les dépendances et lance Streamlit sur le port fourni par Render.
- Le `render.yaml` décrit le service gratuit.
- `static/` contient le manifeste, le service worker et les icônes pour installer l'app sur téléphone.

## Installer sur le téléphone

- iPhone : Safari → **Partager** → **Sur l'écran d'accueil**.
- Android : Chrome → menu ⋮ → **Installer l'application**.

## Mettre à jour

```bash
cd "/Users/mamadoukolykeita/Documents/SAHEL-THERM IA"
git add .
git commit -m "Mise à jour"
git push
```

Render redéploie automatiquement en quelques minutes. Le lien ne change pas.

## À savoir

- Plan gratuit : le service s'endort après inactivité ; première visite ~50 secondes.
- Ton Mac peut rester éteint : l'application tourne dans le cloud.
- Pour les vraies données satellitaires : voir `SERVICE_ACCOUNT.md` (compte de service, sans connexion interactive) ou lancer `./passer_au_reel.sh` (connexion Google classique). Les deux méthodes publient automatiquement le CSV sur le site.
