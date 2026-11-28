#!/usr/bin/env bash
# Affiche le lien permanent (Render) et les liens locaux, et régénère le QR code.
# Le lien permanent fonctionne même si ce Mac est éteint.
set -euo pipefail
cd "$(dirname "$0")"

URL="https://sahel-therm-ai.onrender.com"

# Lancement local uniquement pour les tests sur ce Mac.
if ! curl -sf http://localhost:8501/_stcore/health >/dev/null 2>&1; then
  echo "=== Lancement de l'application locale ==="
  nohup ./start.sh > /tmp/sahel_streamlit.log 2>&1 &
fi

echo ""
echo "============================================================"
echo "LIEN PERMANENT A ENVOYER A TES AMIS :"
echo "$URL"
echo ""
echo "Mac (local) :             http://localhost:8501"
echo "Téléphone même Wi-Fi :    http://192.168.1.24:8501"
echo ""
.venv/bin/python -c 'import qrcode,sys; q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H,box_size=12,border=4); q.add_data(sys.argv[1]); q.make(fit=True); q.make_image(fill_color="#2B1B17",back_color="white").save("QR_CODE_SAHEL.png")' "$URL"
echo "QR CODE : QR_CODE_SAHEL.png (pointe vers le lien permanent)"
echo "Installer sur téléphone : Safari/Chrome → Ajouter à l'écran d'accueil"
echo "============================================================"
