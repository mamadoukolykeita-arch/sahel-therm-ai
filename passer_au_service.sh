#!/usr/bin/env bash
# Passe SAHEL-THERM AI aux vraies donnees avec un compte de service (sans login interactif).
#
# Usage :
#   ./passer_au_service.sh /chemin/vers/ma-cle.json
#   ./passer_au_service.sh                    # cherche automatiquement la cle dans ~/Downloads
set -euo pipefail
cd "$(dirname "$0")"

KEY="${1:-${EE_SERVICE_ACCOUNT_JSON:-}}"

if [ -z "$KEY" ]; then
  echo "Recherche d'une cle de compte de service..."
  KEY=$(find "$HOME/Downloads" "$HOME/Documents" -maxdepth 3 -type f -name '*.json' 2>/dev/null \
    | while read -r f; do
        if grep -q '"client_email"' "$f" 2>/dev/null && grep -q '"private_key"' "$f" 2>/dev/null; then
          echo "$f"; break
        fi
      done)
fi

if [ -z "$KEY" ] || [ ! -f "$KEY" ]; then
  echo "ERREUR : aucune cle trouvee."
  echo "Telecharge la cle JSON depuis Google Cloud (IAM > Comptes de service > Cles)."
  echo "Puis relance : ./passer_au_service.sh ~/Downloads/ma-cle.json"
  exit 1
fi

KEY=$(python3 -c 'import os,sys; print(os.path.abspath(os.path.expanduser(sys.argv[1])))' "$KEY")
echo "Cle utilisee : $KEY"

echo "=== Verification Earth Engine ==="
if ! .venv/bin/python verifier_ee.py "$KEY"; then
  echo "Arret : corrige le point indique ci-dessus, puis relance."
  exit 1
fi

export EE_SERVICE_ACCOUNT_JSON="$KEY"

echo "=== Telechargement des vraies donnees (peut prendre plusieurs minutes) ==="
.venv/bin/python run_pipeline.py --gee

if [ ! -s data/mali_grid_2000_2026.csv ]; then
  echo "ERREUR : le fichier de donnees reelles n'a pas ete cree."
  exit 1
fi

echo "=== Donnees reelles : $(du -h data/mali_grid_2000_2026.csv | cut -f1) ==="
echo "=== Publication ==="
git add -f data/mali_grid_2000_2026.csv sahel_therm/data_gee.py verifier_ee.py passer_au_service.sh SERVICE_ACCOUNT.md .gitignore
git commit -m "Donnees satellitaires reelles (compte de service)" || echo "Rien a committer"
git push
echo "TERMINE : https://sahel-therm-ai.onrender.com se met a jour tout seul."
