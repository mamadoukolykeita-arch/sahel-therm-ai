#!/usr/bin/env bash
# Relance l'application + le tunnel public et affiche le lien à envoyer.
# Usage après un redémarrage du Mac : ./partager.sh
set -euo pipefail
cd "$(dirname "$0")"

# 1. Lancer l'application si elle ne répond pas déjà.
if ! curl -sf http://localhost:8501/_stcore/health >/dev/null 2>&1; then
  echo "=== Lancement de l'application ==="
  nohup ./start.sh > /tmp/sahel_streamlit.log 2>&1 &
fi

# 2. Lancer le tunnel cloudflared s'il n'est pas déjà actif.
if ! pgrep -f "cloudflared tunnel --protocol http2 --url http://localhost:8501" >/dev/null 2>&1; then
  echo "=== Lancement du tunnel public ==="
  : > /tmp/cloudflared.log
  nohup /opt/homebrew/bin/cloudflared tunnel --protocol http2 --url http://localhost:8501 > /tmp/cloudflared.log 2>&1 &
fi

# 3. Attendre que l'URL publique apparaisse (max 40 s).
URL=""
for i in $(seq 1 40); do
  URL=$(grep -Eo 'https://[a-zA-Z0-9.-]+\.trycloudflare\.com' /tmp/cloudflared.log 2>/dev/null | tail -1 || true)
  [ -n "$URL" ] && break
  sleep 1
done

echo ""
echo "============================================================"
if [ -n "$URL" ]; then
  echo "LIEN PUBLIC A ENVOYER A TES AMIS :"
  echo "$URL"
  .venv/bin/python -c 'import qrcode,sys; q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_H,box_size=12,border=4); q.add_data(sys.argv[1]); q.make(fit=True); q.make_image(fill_color="#2B1B17",back_color="white").save("QR_CODE_SAHEL.png")' "$URL" || true
  echo "QR CODE : fichier QR_CODE_SAHEL.png dans ce dossier"
else
  echo "URL pas encore disponible. Regarde : tail -20 /tmp/cloudflared.log"
fi
echo "Garde ce Mac allume pendant les tests."
echo "============================================================"
