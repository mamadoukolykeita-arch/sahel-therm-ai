# SAHEL-THERM AI

Système intelligent de cartographie, d'analyse et de prédiction des températures de surface au Mali (2000-2026), 100 % Python.

## 1. Installation (déjà faite sur ce Mac)

L'environnement `.venv` utilise **Python 3.13** (Python 3.15 est trop récent pour numpy/scipy).
Toutes les bibliothèques de `requirements.txt` y sont installées.

Pour réinstaller depuis zéro :

```bash
cd "/Users/mamadoukolykeita/Documents/SAHEL-THERM IA"
/opt/homebrew/bin/python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 2. Tester tout de suite (données simulées)

```bash
cd "/Users/mamadoukolykeita/Documents/SAHEL-THERM IA"
source .venv/bin/activate
python run_pipeline.py --demo
streamlit run app.py
```

Ouvrez http://localhost:8501. Un bandeau jaune rappelle que les données sont **SIMULÉES**.

## 2bis. Depuis VS Code (sans OpenCode)

Ouvre le dossier du projet dans VS Code. L'interpréteur est déjà configuré sur `.venv/bin/python`
(voir `.vscode/settings.json`). Installe l'extension **Python** si ce n'est pas déjà fait.

Menu **Terminal → Run Task…** (`Cmd+Maj+P` puis « Tasks: Run Task ») :

- `SAHEL-THERM : installer les dépendances`
- `SAHEL-THERM : pipeline démo`
- `SAHEL-THERM : tests`
- `SAHEL-THERM : app web (mobile)` ← lance le serveur sur `0.0.0.0:8501`

Pour déboguer : onglet **Exécuter** (`Cmd+Maj+D`), choisis « SAHEL-THERM : pipeline démo (debug) »
ou « SAHEL-THERM : app Streamlit (debug) », puis `F5`.

Terminal intégré équivalent :

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
python run_pipeline.py --demo
python -m streamlit run app.py --server.address 0.0.0.0
```

## 3. Utiliser l'application sur le téléphone (même Wi-Fi)

```bash
cd "/Users/mamadoukolykeita/Documents/SAHEL-THERM IA"
./start.sh
```

Le script affiche l'URL à ouvrir sur le téléphone, par exemple `http://192.168.1.24:8501`.
Le Mac et le téléphone doivent être sur **le même Wi-Fi**. Au premier lancement, macOS peut
demander d'autoriser Python à accepter des connexions réseau : cliquez sur **Autoriser**.

Équivalent manuel :

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port 8501
```

Pour connaître l'IP du Mac : `ipconfig getifaddr en0`.

Astuce mobile : dans Chrome, menu ⋮ → « Ajouter à l'écran d'accueil » : l'app se lance comme une appli.
Le fond de carte satellite nécessite Internet sur le téléphone.

## 3bis. Partager avec des amis à distance

Les trois liens sont récapitulés dans `LIEN_PARTAGE.txt` :

- sur ce Mac : `http://localhost:8501`
- sur le téléphone (même Wi-Fi) : `http://192.168.1.24:8501`
- pour tes amis à distance : `https://rescue-birth-longitude-catherine.trycloudflare.com`

Un QR code lisible se trouve dans `QR_CODE_SAHEL.png` (vérifié comme scannable).
Après extinction du Mac, relance `./partager.sh` : il affiche le nouveau lien et régénère le QR code PNG.
N'utilise pas `localhost` sur le téléphone : pour lui, `localhost` désigne le téléphone lui-même.

## 4. Passer aux vraies données satellitaires

1. Créez un compte gratuit Google Earth Engine (usage non commercial) et un projet Google Cloud.
2. `python run_pipeline.py --gee --project VOTRE_PROJET` (première fois : connexion Google dans le navigateur).
3. Le fichier `data/mali_grid_2000_2026.csv` est créé ; l'application l'utilise automatiquement
   (le bandeau « démo » disparaît). Pour revenir à la démo, supprimez ce fichier.
4. Vérifiez la date de fin des images MODIS : si la saison chaude 2026 est incomplète, mettez `YEAR_END = 2025` dans `sahel_therm/config.py`.

## 5. En ligne (gratuit, accessible partout)

Poussez le dossier sur GitHub (avec le CSV réel) et déployez sur **Streamlit Community Cloud** :
https://share.streamlit.io — choisissez le dépôt, le fichier `app.py`, puis déployez.
Ouvrez le lien sur le téléphone et ajoutez-le à l'écran d'accueil.

## Dépannage

- `ModuleNotFoundError: sahel_therm` : lancez toujours la commande depuis le dossier du projet.
- Page blanche sur le téléphone : vérifiez le Wi-Fi, l'IP et le pare-feu macOS.
- Port occupé : `streamlit run app.py --server.address 0.0.0.0 --server.port 8502`.
