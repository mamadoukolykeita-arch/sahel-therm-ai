"""Telechargement des VRAIES donnees satellitaires via Google Earth Engine (gratuit, compte requis).

Jeux de donnees (identifiants du catalogue Earth Engine) :
  - MODIS/061/MOD11A2        : temperature de surface (LST_Day_1km, facteur 0.02, Kelvin)
  - MODIS/061/MOD13A2        : NDVI (facteur 0.0001)
  - UCSB-CHG/CHIRPS/DAILY    : precipitations (mm/jour)
  - USGS/SRTMGL1_003         : altitude (m)
  - USDOS/LSIB_SIMPLE/2017   : frontieres (masque du Mali)

Usage :  python run_pipeline.py --gee --project VOTRE_PROJET_GCP
"""
import json
import os
import time

import numpy as np
import pandas as pd

from .config import BBOX, GRID_STEP, HOT_SEASON, REAL_FILE, YEAR_END, YEAR_START

CHUNK = 600  # nombre de cellules par requete (evite les depassements de memoire)


def init_ee(project=None):
    """Initialise Earth Engine.

    Trois chemins, dans cet ordre :
      1. Compte de service : variable EE_SERVICE_ACCOUNT_JSON (chemin vers une cle JSON).
         Aucune connexion interactive, ideal pour un terminal ou un serveur.
      2. Identifiants deja presents (ee.Initialize classique).
      3. Connexion interactive (fenetre du navigateur) en dernier recours.
    """
    import ee

    project = project or os.environ.get("EE_PROJECT")
    key_path = os.environ.get("EE_SERVICE_ACCOUNT_JSON")

    if key_path:
        key_path = os.path.expanduser(key_path)
        if not os.path.isfile(key_path):
            raise FileNotFoundError(f"Fichier de cle introuvable : {key_path}")
        with open(key_path, "r", encoding="utf-8") as fh:
            info = json.load(fh)
        email = info.get("client_email")
        project = project or info.get("project_id")
        if not email or not project:
            raise ValueError("Cle JSON invalide : client_email ou project_id manquant.")
        credentials = ee.ServiceAccountCredentials(email, key_path)
        ee.Initialize(credentials=credentials, project=project)
        print(f"Earth Engine connecte avec le compte de service : {email}")
        return ee

    def initialize():
        if project:
            ee.Initialize(project=project)
        else:
            ee.Initialize()

    try:
        initialize()
    except Exception:
        print("Connexion a Google Earth Engine : une fenetre du navigateur va s'ouvrir.")
        ee.Authenticate(auth_mode="localhost")
        try:
            initialize()
        except Exception as err:
            raise RuntimeError(
                "Authentification reussie mais aucun projet Google Cloud n'est detecte. "
                "Relance avec : python run_pipeline.py --gee --project TON_PROJET"
            ) from err
    return ee


def mali_geometry(ee):
    return (ee.FeatureCollection("USDOS/LSIB_SIMPLE/2017")
            .filter(ee.Filter.eq("country_na", "Mali")).geometry())


def last_lst_date(ee):
    """Date de la derniere image LST disponible (pour verifier que la saison chaude est complete)."""
    col = ee.ImageCollection("MODIS/061/MOD11A2").sort("system:time_start", False)
    ms = col.first().get("system:time_start").getInfo()
    return pd.to_datetime(ms, unit="ms")


def year_image(ee, year):
    d0, d1 = HOT_SEASON
    lst = (ee.ImageCollection("MODIS/061/MOD11A2").filterDate(f"{year}-{d0}", f"{year}-{d1}")
           .select("LST_Day_1km").mean().multiply(0.02).subtract(273.15).rename("lst"))
    ndvi = (ee.ImageCollection("MODIS/061/MOD13A2").filterDate(f"{year}-01-01", f"{year + 1}-01-01")
            .select("NDVI").mean().multiply(0.0001).rename("ndvi"))
    rain = (ee.ImageCollection("UCSB-CHG/CHIRPS/DAILY").filterDate(f"{year}-01-01", f"{year + 1}-01-01")
            .select("precipitation").sum().rename("rain"))
    elev = ee.Image("USGS/SRTMGL1_003").rename("elevation")
    return ee.Image.cat([lst, ndvi, rain, elev])


def make_cells_ee(ee, step=GRID_STEP):
    """Grille reguliere couvrant la boite englobante, filtree sur le vrai contour du Mali."""
    geom = mali_geometry(ee)
    lons = np.arange(BBOX["west"] + step / 2, BBOX["east"], step)
    lats = np.arange(BBOX["south"] + step / 2, BBOX["north"], step)
    feats = []
    for lat in lats:
        for lon in lons:
            feats.append(ee.Feature(ee.Geometry.Point([float(lon), float(lat)]),
                                    {"lat": round(float(lat), 4), "lon": round(float(lon), 4)}))
    fc = ee.FeatureCollection(feats).filterBounds(geom)
    info = fc.getInfo()["features"]
    cells = pd.DataFrame([f["properties"] for f in info]).drop_duplicates().reset_index(drop=True)
    cells["cell_id"] = np.arange(len(cells))
    return cells


def download(project=None, step=GRID_STEP, y0=YEAR_START, y1=YEAR_END, out=REAL_FILE):
    ee = init_ee(project)
    last = last_lst_date(ee)
    print(f"Derniere image MODIS LST disponible : {last.date()}")
    if last < pd.Timestamp(f"{y1}-06-01"):
        print(f"  /!\\ La saison chaude {y1} (mars-mai) n'est pas complete : fixez YEAR_END = {y1 - 1} "
              f"dans config.py ou acceptez une annee {y1} partielle.")

    cells = make_cells_ee(ee, step)
    print(f"{len(cells)} cellules dans le Mali (pas = {step} deg)")
    half_m = step * 111_000 / 2
    all_rows = []
    for year in range(y0, y1 + 1):
        img = year_image(ee, year)
        parts = []
        for i in range(0, len(cells), CHUNK):
            sub = cells.iloc[i:i + CHUNK]
            fc = ee.FeatureCollection([
                ee.Feature(ee.Geometry.Point([r.lon, r.lat]).buffer(half_m),
                           {"cell_id": int(r.cell_id)}) for r in sub.itertuples()])
            for attempt in range(3):
                try:
                    res = img.reduceRegions(collection=fc, reducer=ee.Reducer.mean(),
                                            scale=2000, tileScale=4).getInfo()["features"]
                    break
                except Exception as e:  # reessai simple
                    print("   erreur, nouvel essai :", e)
                    time.sleep(5)
            else:
                raise RuntimeError("Echec repete du telechargement")
            parts.append(pd.DataFrame([f["properties"] for f in res]))
        d = pd.concat(parts, ignore_index=True)
        d["year"] = year
        all_rows.append(d)
        print(f"  {year} OK")

    df = pd.concat(all_rows, ignore_index=True).merge(cells[["cell_id", "lat", "lon"]], on="cell_id")
    df = df.dropna(subset=["lst"]).sort_values(["cell_id", "year"])
    df[["lst", "ndvi", "rain", "elevation"]] = df[["lst", "ndvi", "rain", "elevation"]].round(3)
    df = df[["year", "cell_id", "lat", "lon", "lst", "ndvi", "rain", "elevation"]]
    df.to_csv(out, index=False)
    print("Fichier ecrit :", out, df.shape)
    return df
