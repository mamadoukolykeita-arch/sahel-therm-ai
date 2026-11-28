#!/usr/bin/env bash
# Lance SAHEL-THERM AI sur le reseau local (accessible depuis un telephone).
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "Environnement manquant. Creation avec Python 3.13..."
  /opt/homebrew/bin/python3.13 -m venv .venv
  .venv/bin/python -m pip install --upgrade pip
  .venv/bin/python -m pip install -r requirements.txt
fi

# Adresse IP locale (Wi-Fi en0, sinon on laisse Streamlit afficher l'URL).
IP=$(ipconfig getifaddr en0 2>/dev/null || true)
if [ -n "$IP" ]; then
  echo "=== Ouvrez sur le telephone : http://$IP:8501 ==="
fi
echo "=== Sur ce Mac : http://localhost:8501 ==="

exec .venv/bin/python -m streamlit run app.py \
  --server.address 0.0.0.0 \
  --server.port 8501 \
  --server.headless true \
  ${IP:+--browser.serverAddress "$IP"}
