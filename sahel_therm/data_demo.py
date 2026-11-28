"""Generateur de donnees SIMULEES (mode demonstration, sans internet).

Ces donnees imitent la structure des vraies donnees satellitaires (MODIS / CHIRPS / SRTM)
pour que toute l'application fonctionne avant de telecharger les donnees reelles.
Elles NE SONT PAS des mesures : ne jamais les presenter comme des resultats scientifiques.
"""
import numpy as np
import pandas as pd

from .config import DEMO_FILE, YEAR_START, YEAR_END
from .geo import make_cells


def _bump(lat, lon, clat, clon, height, radius):
    d2 = (lat - clat) ** 2 + (lon - clon) ** 2
    return height * np.exp(-d2 / (2 * radius ** 2))


def generate(seed=42, save=True):
    rng = np.random.default_rng(seed)
    ids, lat, lon = make_cells()
    n = len(ids)

    # Altitude (m) : socle + reliefs (Manding, Hombori, Adrar des Ifoghas)
    elev = (260 + _bump(lat, lon, 12.5, -8.3, 250, 1.0) + _bump(lat, lon, 15.3, -1.7, 550, 0.5)
            + _bump(lat, lon, 19.5, 1.5, 450, 1.2) + rng.normal(0, 15, n))

    rain_clim = np.clip(1400 * np.exp(-(lat - 10.0) / 4.2), 5, 1400)  # mm/an
    urban = _bump(lat, lon, 12.639, -8.003, 1.6, 0.18)                  # ilot de chaleur Bamako

    years = list(range(YEAR_START - 1, YEAR_END + 1))  # 1999 sert d'amorce (annee precedente)
    reg_rain = 0.0
    reg_temp = 0.0
    rows = []
    ndvi_prev = np.clip(0.05 + 0.6 * (1 - np.exp(-rain_clim / 500)), 0.02, 0.85)
    rain_prev = rain_clim.copy()

    for y in years:
        reg_rain = 0.5 * reg_rain + rng.normal(0, 0.12)   # indice regional de pluie (AR1)
        reg_temp = 0.4 * reg_temp + rng.normal(0, 0.55)   # anomalie regionale de chaleur
        rain = np.clip(rain_clim * (1 + reg_rain + rng.normal(0, 0.08, n)), 2, None)
        greening = 0.0006 * (y - YEAR_START) * (lat < 16)
        ndvi = np.clip(0.05 + 0.6 * (1 - np.exp(-rain / 500)) + greening + rng.normal(0, 0.02, n), 0.02, 0.85)

        trend = (0.030 + 0.0015 * (lat - 12)) * (y - YEAR_START)
        base = 38.0 + 0.9 * (lat - 11.0) - 0.006 * (elev - 260)
        lst = (base + trend + urban - 6.0 * ndvi_prev - 0.0025 * np.minimum(rain_prev, 800)
               + reg_temp + rng.normal(0, 0.4, n))
        if y >= YEAR_START:
            rows.append(pd.DataFrame({
                "year": y, "cell_id": ids, "lat": lat, "lon": lon,
                "lst": np.round(lst, 2), "ndvi": np.round(ndvi, 3),
                "rain": np.round(rain, 1), "elevation": np.round(elev, 0),
            }))
        ndvi_prev, rain_prev = ndvi, rain

    df = pd.concat(rows, ignore_index=True)
    if save:
        df.to_csv(DEMO_FILE, index=False)
    return df


if __name__ == "__main__":
    d = generate()
    print(d.shape, d.lst.describe())
