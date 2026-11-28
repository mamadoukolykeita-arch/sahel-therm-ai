# Passer aux vraies données sans connexion interactive

Avec un **compte de service**, plus besoin de fenêtre Google au moment du téléchargement :
la clé JSON suffit. Il faut juste la créer une fois dans Google Cloud.

⚠️ Google demande obligatoirement une connexion avec **ton** compte pour créer le projet
et la clé. Ouvre les liens ci-dessous dans **ton navigateur Mac** (Chrome ou Safari),
pas dans le navigateur intégré de l'outil.

## 1. Créer / enregistrer le projet (à faire une seule fois)

1. Va sur https://console.cloud.google.com/projectselector2/home/dashboard
2. Connecte-toi avec ton compte Google.
3. Crée un projet, par exemple `sahel-therm`.
4. Active l'API Earth Engine :
   https://console.cloud.google.com/apis/library/earthengine.googleapis.com
5. Inscris le projet pour un usage **non commercial (gratuit)** :
   https://code.earthengine.google.com/register?project=TON_ID_PROJET
   (remplace `TON_ID_PROJET` par l'identifiant affiché dans la console).
   Remplis le court questionnaire d'éligibilité.

## 2. Créer le compte de service et sa clé

1. Va sur https://console.cloud.google.com/iam-admin/serviceaccounts
2. Clique sur **+ Créer un compte de service**.
3. Nom : `sahel-therm-ee` → **Créer et continuer**.
4. Rôle : **Propriétaire** (le plus simple), puis **Terminé**.
5. Clique sur le compte créé → onglet **Clés** → **Ajouter une clé** →
   **Créer une nouvelle clé** → **JSON** → **Créer**.
6. Le fichier se télécharge dans `~/Downloads` (ex. `sahel-therm-xxxx.json`).
   **Ne le mets jamais sur GitHub.**

## 3. Vérifier la clé

Dans un terminal :

```bash
cd "/Users/mamadoukolykeita/Documents/SAHEL-THERM IA"
.venv/bin/python verifier_ee.py ~/Downloads/sahel-therm-XXXX.json
```

Tu dois voir `SUCCES : Earth Engine repond. Bande test : ['elevation']`.

Si ça échoue, le message indique précisément quelle étape manque
(projet non inscrit, API désactivée, droits, clé invalide).

## 4. Générer et publier les vraies données

```bash
./passer_au_service.sh ~/Downloads/sahel-therm-XXXX.json
```

Le script :
1. vérifie la clé,
2. télécharge les données 2000-2026 sur le Mali (plusieurs minutes),
3. écrit `data/mali_grid_2000_2026.csv`,
4. publie sur GitHub,
5. le site https://sahel-therm-ai.onrender.com se met à jour automatiquement.

Le bandeau « MODE DÉMONSTRATION » disparaît alors de l'application.

## Dépannage

| Erreur | Solution |
|---|---|
| `Project ... is not registered to use Earth Engine` | Étape 1.5 (inscription non commerciale) |
| `API has not been used ... or it is disabled` | Étape 1.4 (activer l'API) |
| `PERMISSION_DENIED` | Étape 2.4 (rôle Propriétaire) |
| `invalid_grant` / `Invalid JWT Signature` | Recréer une clé JSON à l'étape 2.6 |
| Connexion Google refusée dans l'outil | Utiliser ton propre navigateur Mac, pas le navigateur intégré |
