"""Parametres centraux du projet SAHEL-THERM AI."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)

# Fichier reel (produit par data_gee.py) et fichier de demonstration (simule)
REAL_FILE = DATA_DIR / "mali_grid_2000_2026.csv"
DEMO_FILE = DATA_DIR / "mali_grid_DEMO.csv"

YEAR_START = 2000
YEAR_END = 2026

# Grille regulière (degres). 0.25 deg ~ 28 km : bon compromis precision / vitesse.
GRID_STEP = 0.25
BBOX = dict(west=-12.3, east=4.3, south=10.1, north=25.0)

# Indicateur principal : LST diurne moyenne de la saison chaude (mars-avril-mai), en deg C
TARGET = "lst"
HOT_SEASON = ("03-01", "06-01")  # [debut, fin[

# Charte graphique (couleurs inspirees du Sahel)
COLORS = {
    "sable": "#F6E7C8",
    "ocre": "#E9A23B",
    "orange": "#E4572E",
    "rouge": "#9E1B32",
    "nuit": "#2B1B17",
    "vert": "#3C8D40",
    "bleu": "#2A6F97",
}
