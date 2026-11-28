"""Analyse : zones exposees, evolution temporelle, facteurs."""
import numpy as np
import pandas as pd
from scipy import stats

from .config import REAL_FILE, DEMO_FILE
from .geo import LAT_BANDS, lat_band_label


def load_dataset():
    """Charge les donnees reelles si presentes, sinon la demo (generee a la volee).
    Retourne (DataFrame, is_demo)."""
    if REAL_FILE.exists():
        return pd.read_csv(REAL_FILE), False
    if not DEMO_FILE.exists():
        from .data_demo import generate
        return generate(), True
    return pd.read_csv(DEMO_FILE), True


def cube(df, col="lst"):
    """Matrice (annees x cellules) + listes d'annees et de cell_id."""
    p = df.pivot(index="year", columns="cell_id", values=col).sort_index()
    return p.values, p.index.values, p.columns.values


def trend_table(df, col="lst"):
    """Tendance par cellule : pente de Theil-Sen (deg C / decennie) + test de Mann-Kendall (tau de Kendall)."""
    M, years, ids = cube(df, col)
    slopes, pvals = np.full(len(ids), np.nan), np.full(len(ids), np.nan)
    for j in range(len(ids)):
        y = M[:, j]
        ok = ~np.isnan(y)
        if ok.sum() >= 8:
            slopes[j] = stats.theilslopes(y[ok], years[ok])[0] * 10
            pvals[j] = stats.kendalltau(years[ok], y[ok])[1]
    out = pd.DataFrame({"cell_id": ids, "trend_decade": slopes, "p_value": pvals})
    out["significant"] = out["p_value"] < 0.05
    return out


def cell_info(df):
    return df.drop_duplicates("cell_id")[["cell_id", "lat", "lon", "elevation"]].reset_index(drop=True)


def exposure_table(df, recent=5):
    """Indice d'exposition a la chaleur = 60 % niveau recent de LST + 40 % tendance (rangs en percentile)."""
    y_max = df.year.max()
    rec = (df[df.year > y_max - recent].groupby("cell_id")
           .agg(lst_recent=("lst", "mean")).reset_index())
    first = (df[df.year < df.year.min() + recent].groupby("cell_id")
             .agg(lst_first=("lst", "mean")).reset_index())
    tr = trend_table(df)
    t = cell_info(df).merge(rec, on="cell_id").merge(first, on="cell_id").merge(tr, on="cell_id")
    t["delta"] = t["lst_recent"] - t["lst_first"]
    t["score"] = 100 * (0.6 * t["lst_recent"].rank(pct=True) + 0.4 * t["trend_decade"].rank(pct=True))
    bins = [-1, 50, 75, 90, 101]
    labels = ["Moderee", "Elevee", "Tres elevee", "Extreme"]
    t["classe"] = pd.cut(t["score"], bins=bins, labels=labels)
    t["bande"] = t["lat"].apply(lat_band_label)
    return t


def regional_series(df):
    g = df.groupby("year")["lst"]
    s = pd.DataFrame({"mean": g.mean(), "p10": g.quantile(0.10), "p90": g.quantile(0.90)}).reset_index()
    sl, ic, *_ = stats.linregress(s["year"], s["mean"])
    s["fit"] = ic + sl * s["year"]
    ts = stats.theilslopes(s["mean"], s["year"])[0]
    return s, ts * 10  # pente Theil-Sen en deg C / decennie


def band_series(df):
    d = df.copy()
    d["bande"] = d["lat"].apply(lat_band_label)
    return d.groupby(["year", "bande"])["lst"].mean().reset_index()


def cell_series(df, lat, lon):
    c = cell_info(df)
    d2 = (c.lat - lat) ** 2 + (c.lon - lon) ** 2
    cid = int(c.loc[d2.idxmin(), "cell_id"])
    return cid, df[df.cell_id == cid].sort_values("year")


def _detrend(d, col):
    """Residu de la regression lineaire col ~ annee, cellule par cellule."""
    g = d.groupby("cell_id")
    x = d["year"] - g["year"].transform("mean")
    y = d[col] - g[col].transform("mean")
    b = (x * y).groupby(d["cell_id"]).transform("sum") / (x ** 2).groupby(d["cell_id"]).transform("sum")
    return y - b * x


def factor_correlations(df):
    """Correlations de Spearman entre la LST et les facteurs :
    - spatiale : entre cellules (moyennes de la periode) -> ce qui explique OU il fait chaud
    - temporelle : residus de tendance de la LST vs anomalies N-1 de NDVI / pluie
      -> ce qui explique QUAND il fait plus chaud (la saison chaude suit la saison des pluies precedente)
    NB : les facteurs sont fortement lies entre eux (la latitude gouverne pluie et vegetation) :
    une correlation n'est pas une causalite."""
    factors = {"ndvi": "Vegetation (NDVI)", "rain": "Pluie annuelle", "elevation": "Altitude", "lat": "Latitude"}
    m = df.groupby("cell_id")[["lst", "ndvi", "rain", "elevation", "lat"]].mean()
    spatial = {lab: stats.spearmanr(m["lst"], m[k])[0] for k, lab in factors.items()}

    d = df.sort_values(["cell_id", "year"]).copy()
    d["lst_res"] = _detrend(d, "lst")
    g = d.groupby("cell_id")
    for c in ["ndvi", "rain"]:
        d[c + "_a_prev"] = (d[c] - g[c].transform("mean")).groupby(d["cell_id"]).shift(1)
    d = d.dropna(subset=["ndvi_a_prev", "rain_a_prev"])
    temporal = {
        "Vegetation (NDVI) N-1": stats.spearmanr(d["lst_res"], d["ndvi_a_prev"])[0],
        "Pluie annuelle N-1": stats.spearmanr(d["lst_res"], d["rain_a_prev"])[0],
    }
    return pd.Series(spatial, name="spatiale").sort_values(), pd.Series(temporal, name="temporelle").sort_values()


def top_zones(table, n=10, col="score"):
    from .geo import nearest_city
    t = table.sort_values(col, ascending=False).head(n).copy()
    near = t.apply(lambda r: nearest_city(r.lat, r.lon), axis=1)
    t["ville_proche"] = [a for a, _ in near]
    t["distance_km"] = [round(b) for _, b in near]
    return t
