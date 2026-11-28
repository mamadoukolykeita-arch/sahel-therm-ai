#!/usr/bin/env bash
# Passe SAHEL-THERM AI du mode démonstration aux vraies données satellitaires.
# Usage : ./passer_au_reel.sh [ID_PROJET_GOOGLE_CLOUD]
# Une fenêtre du navigateur s'ouvrira pour la connexion Google (une seule fois).
set -euo pipefail
cd "$(dirname "$0")"

PROJECT="${1:-}"
if [ -z "$PROJECT" ]; then
  read -r -p "Identifiant du projet Google Cloud (Entrée pour détection auto) : " PROJECT
fi

if [ -n "$PROJECT" ]; then
  .venv/bin/python run_pipeline.py --gee --project "$PROJECT"
else
  .venv/bin/python run_pipeline.py --gee
fi

if [ ! -s data/mali_grid_2000_2026.csv ]; then
  echo "ERREUR : le fichier de donnees reelles n'a pas ete cree."
  exit 1
fi

echo "=== Donnees reelles generees : $(du -h data/mali_grid_2000_2026.csv | cut -f1) ==="
echo "=== Publication sur le site permanent ==="
git add -f data/mali_grid_2000_2026.csv sahel_therm/data_gee.py passer_au_reel.sh
git commit -m "Donnees satellitaires reelles" || echo "Rien a committer"
git push
echo "TERMINE : https://sahel-therm-ai.onrender.com se met a jour automatiquement."
