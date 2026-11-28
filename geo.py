"""Geographie du Mali : contour simplifie, villes, grille, masque.

ATTENTION : le contour ci-dessous est APPROXIMATIF (demonstration). En mode reel (Google Earth
Engine) le masque officiel LSIB est utilise. Pour la soutenance, remplacez-le par une
frontiere officielle (geoBoundaries / GADM) si vous voulez un trace exact.
"""
import numpy as np
from matplotlib.path import Path as MPath

from .config import BBOX, GRID_STEP

# (longitude, latitude), sens horaire, depuis l'extreme ouest
MALI_POLYGON = [
    (-12.25, 14.75), (-11.45, 15.65), (-9.40, 15.40), (-7.30, 15.80), (-5.50, 16.20),
    (-6.20, 19.50), (-6.00, 23.00), (-4.83, 25.00), (1.20, 21.00), (3.20, 19.50),
    (4.25, 19.15), (4.20, 16.60), (3.60, 15.40), (1.00, 14.90), (0.20, 14.95),
    (-0.30, 15.00), (-1.20, 14.60), (-2.20, 14.20), (-2.80, 13.60), (-3.30, 13.20),
    (-4.40, 12.30), (-5.30, 11.80), (-5.50, 10.40), (-6.50, 10.40), (-7.60, 10.10),
    (-8.30, 10.20), (-8.40, 11.20), (-9.30, 12.00), (-10.30, 12.20), (-11.40, 12.40),
    (-11.90, 13.30), (-12.20, 14.00), (-12.25, 14.75),
]

CITIES = {
    "Bamako": (12.639, -8.003),
    "Kayes": (14.447, -11.445),
    "Sikasso": (11.318, -5.667),
    "Segou": (13.431, -6.264),
    "Mopti": (14.484, -4.183),
    "Tombouctou": (16.766, -3.007),
    "Gao": (16.272, -0.045),
    "Kidal": (18.441, 1.407),
    "Taoudenni": (22.676, -3.984),
}

# Bandes de latitude approximatives (zones climatiques indicatives)
LAT_BANDS = [
    ("Sud soudanien (<12.5N)", 0.0, 12.5),
    ("Soudano-sahelien (12.5-15N)", 12.5, 15.0),
    ("Sahel (15-18N)", 15.0, 18.0),
    ("Sahelo-saharien (18-21N)", 18.0, 21.0),
    ("Saharien (>21N)", 21.0, 90.0),
]


def grid_axes(step=GRID_STEP):
    lons = np.arange(BBOX["west"] + step / 2, BBOX["east"], step)
    lats = np.arange(BBOX["south"] + step / 2, BBOX["north"], step)
    return lons, lats


def inside_mali(lons, lats):
    path = MPath(np.array(MALI_POLYGON))
    return path.contains_points(np.column_stack([lons, lats]))


def make_cells(step=GRID_STEP):
    """Retourne les centres de cellules situes dans le Mali : tableaux cell_id, lat, lon."""
    lons, lats = grid_axes(step)
    LON, LAT = np.meshgrid(lons, lats)
    lon_f, lat_f = LON.ravel(), LAT.ravel()
    keep = inside_mali(lon_f, lat_f)
    lon_k, lat_k = lon_f[keep], lat_f[keep]
    ids = np.arange(len(lon_k))
    return ids, np.round(lat_k, 4), np.round(lon_k, 4)


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi = p2 - p1
    dl = np.radians(lon2) - np.radians(lon1)
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * r * np.arcsin(np.sqrt(a))


def nearest_city(lat, lon):
    best, dmin = None, 1e9
    for name, (clat, clon) in CITIES.items():
        d = float(haversine_km(lat, lon, clat, clon))
        if d < dmin:
            best, dmin = name, d
    return best, dmin


def lat_band_label(lat):
    for name, lo, hi in LAT_BANDS:
        if lo <= lat < hi:
            return name
    return LAT_BANDS[-1][0]
