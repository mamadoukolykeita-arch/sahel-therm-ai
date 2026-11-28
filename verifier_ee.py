"""Verifie une cle de compte de service Google Earth Engine.

Usage :
    .venv/bin/python verifier_ee.py /chemin/vers/ma-cle.json

Affiche un message precis en francais si quelque chose manque cote Google Cloud.
"""
import json
import os
import sys

import ee


def main():
    key = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("EE_SERVICE_ACCOUNT_JSON")
    if not key:
        print("ERREUR : donne le chemin de la cle JSON.")
        print("Exemple : .venv/bin/python verifier_ee.py ~/Downloads/ma-cle.json")
        return 1

    key = os.path.expanduser(key)
    if not os.path.isfile(key):
        print(f"ERREUR : fichier introuvable : {key}")
        return 1

    with open(key, "r", encoding="utf-8") as fh:
        try:
            info = json.load(fh)
        except json.JSONDecodeError:
            print("ERREUR : le fichier n'est pas un JSON valide. Telecharge une nouvelle cle.")
            return 1

    email = info.get("client_email")
    project = info.get("project_id")
    print(f"Compte de service : {email}")
    print(f"Projet Google Cloud : {project}")

    if not email or not project or "private_key" not in info:
        print("ERREUR : cle incomplete (client_email, project_id ou private_key manquant).")
        return 1

    try:
        credentials = ee.ServiceAccountCredentials(email, key)
        ee.Initialize(credentials=credentials, project=project)
        bands = ee.Image("USGS/SRTMGL1_003").bandNames().getInfo()
        print(f"SUCCES : Earth Engine repond. Bande test : {bands}")
        print("Tu peux lancer : ./passer_au_service.sh " + key)
        return 0
    except Exception as err:
        msg = str(err)
        print("ECHEC :", msg)
        low = msg.lower()
        if "not registered" in low:
            print("-> Le projet n'est pas inscrit : ouvre le lien indique dans l'erreur")
            print("   et complete le formulaire d'usage non commercial (gratuit).")
        elif "api has not been used" in low or "disabled" in low or "permission_denied" in low:
            print("-> API desactivee : https://console.cloud.google.com/apis/library/earthengine.googleapis.com")
        elif "invalid_grant" in low or "jwt" in low or "signature" in low:
            print("-> Cle invalide ou expiree : cree une nouvelle cle JSON dans IAM > Comptes de service.")
        elif "permission" in low:
            print("-> Droits manquants : donne le role 'Proprietaire' ou 'Earth Engine Resource Viewer'")
            print("   au compte de service dans IAM > Comptes de service.")
        return 2


if __name__ == "__main__":
    sys.exit(main())
