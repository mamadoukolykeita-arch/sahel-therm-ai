"""Modele de prediction : TENDANCE LINEAIRE par cellule + ML (HistGradientBoosting) sur les ANOMALIES.

Pourquoi ce choix ? Les arbres de decision ne savent pas extrapoler une tendance au-dela de la
periode d'apprentissage. On confie donc la tendance climatique (rechauffement) a une regression
lineaire par cellule, et au ML la variabilite d'une annee a l'autre (memoire de l'anomalie
precedente, vegetation et pluie de l'annee precedente, position, altitude).

Physique : la saison chaude (mars-mai) de l'annee Y suit la saison des pluies de l'annee Y-1
-> on utilise NDVI(Y-1) et pluie(Y-1) pour predire LST(Y) : aucune fuite d'information.
"""
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

FEATURES = ["lat", "lon", "elevation", "anom_prev", "ndvi_prev", "rain_prev", "ndvi_anom_prev", "rain_anom_prev"]
FEATURE_LABELS = {
    "lat": "Latitude", "lon": "Longitude", "elevation": "Altitude",
    "anom_prev": "Anomalie de LST (annee prec.)", "ndvi_prev": "NDVI (annee prec.)",
    "rain_prev": "Pluie (annee prec.)", "ndvi_anom_prev": "Anomalie NDVI (annee prec.)",
    "rain_anom_prev": "Anomalie pluie (annee prec.)",
}


def _fit_trends(d, y_end):
    """Regression lineaire lst ~ annee par cellule, sur les annees <= y_end. Retourne a, b par cell_id."""
    tr = d[d.year <= y_end]
    ym = tr.groupby("cell_id")["year"].mean()
    lm = tr.groupby("cell_id")["lst"].mean()
    x = tr["year"] - tr["cell_id"].map(ym)
    y = tr["lst"] - tr["cell_id"].map(lm)
    b = (x * y).groupby(tr["cell_id"]).sum() / (x ** 2).groupby(tr["cell_id"]).sum()
    a = lm - b * ym
    return pd.DataFrame({"a": a, "b": b})


def _supervised(df, y_end_train):
    d = df.sort_values(["cell_id", "year"]).copy()
    tr = _fit_trends(d, y_end_train)
    d = d.join(tr, on="cell_id")
    d["trend"] = d["a"] + d["b"] * d["year"]
    d["anom"] = d["lst"] - d["trend"]
    clim = d[d.year <= y_end_train].groupby("cell_id")[["ndvi", "rain"]].mean().rename(
        columns={"ndvi": "ndvi_c", "rain": "rain_c"})
    d = d.join(clim, on="cell_id")
    g = d.groupby("cell_id")
    d["anom_prev"] = g["anom"].shift(1)
    d["ndvi_prev"] = g["ndvi"].shift(1)
    d["rain_prev"] = g["rain"].shift(1)
    d["ndvi_anom_prev"] = d["ndvi_prev"] - d["ndvi_c"]
    d["rain_anom_prev"] = d["rain_prev"] - d["rain_c"]
    return d.dropna(subset=FEATURES + ["anom"])


def _new_model():
    return HistGradientBoostingRegressor(max_iter=250, learning_rate=0.06, max_depth=6,
                                         l2_regularization=1.0, random_state=0)


def train_and_evaluate(df, test_start=2021):
    """Validation TEMPORELLE : apprentissage < test_start, test sur les annees suivantes (1 an d'avance)."""
    d = _supervised(df, test_start - 1)
    train, test = d[d.year < test_start], d[d.year >= test_start].copy()
    model = _new_model().fit(train[FEATURES], train["anom"])
    test["pred"] = test["trend"] + model.predict(test[FEATURES])
    test["pred_trend"] = test["trend"]
    # persistance : LST de l'annee precedente
    prev = df.sort_values(["cell_id", "year"]).copy()
    prev["lst_prev"] = prev.groupby("cell_id")["lst"].shift(1)
    test = test.merge(prev[["cell_id", "year", "lst_prev"]], on=["cell_id", "year"], how="left")
    test["pred_persist"] = test["lst_prev"]

    def m(col):
        return {"RMSE": float(np.sqrt(mean_squared_error(test["lst"], test[col]))),
                "MAE": float(mean_absolute_error(test["lst"], test[col])),
                "R2": float(r2_score(test["lst"], test[col]))}

    metrics = {"Modele ML (tendance + anomalies)": m("pred"),
               "Tendance seule": m("pred_trend"),
               "Persistance (annee N-1)": m("pred_persist")}
    # importance par permutation (sur un sous-echantillon pour rester rapide)
    sub = test.sample(min(4000, len(test)), random_state=0)
    pi = permutation_importance(model, sub[FEATURES], sub["anom"], n_repeats=5, random_state=0)
    imp = pd.Series(pi.importances_mean, index=[FEATURE_LABELS[f] for f in FEATURES]).sort_values()
    return model, metrics, imp, test


def fit_final(df):
    """Reajuste tendance + modele sur toutes les annees disponibles (pour la prevision)."""
    y_end = int(df.year.max())
    d = _supervised(df, y_end)
    model = _new_model().fit(d[FEATURES], d["anom"])
    return model, d


def forecast(df, model, d_sup, horizon=5, rain_delta=0.0, ndvi_delta=0.0, rmse=0.8):
    """Prevision recursive de LST pour y_end+1 ... y_end+horizon.

    Scenario : rain_delta et ndvi_delta (ex. -0.2 = -20 %) appliques a la pluie / au NDVI climatologiques.
    Incertitude (heuristique) : sigma_h = rmse * (1 + 0.15 * (h-1)).
    """
    y_end = int(df.year.max())
    last = d_sup[d_sup.year == y_end].set_index("cell_id")
    cells = last.index
    a, b = last["a"], last["b"]
    # anomalie de depart = celle de la derniere annee observee
    anom_prev = last["anom"].copy()
    ndvi_c, rain_c = last["ndvi_c"], last["rain_c"]
    ndvi_lvl = ndvi_c * (1 + ndvi_delta)
    rain_lvl = rain_c * (1 + rain_delta)
    out = []
    for h in range(1, horizon + 1):
        year = y_end + h
        X = pd.DataFrame({
            "lat": last["lat"], "lon": last["lon"], "elevation": last["elevation"],
            "anom_prev": anom_prev, "ndvi_prev": ndvi_lvl, "rain_prev": rain_lvl,
            "ndvi_anom_prev": ndvi_lvl - ndvi_c, "rain_anom_prev": rain_lvl - rain_c,
        }, index=cells)[FEATURES]
        an = pd.Series(model.predict(X), index=cells)
        pred = a + b * year + an
        out.append(pd.DataFrame({"year": year, "cell_id": cells, "lat": last["lat"].values,
                                 "lon": last["lon"].values, "lst_pred": pred.values,
                                 "sigma": rmse * (1 + 0.15 * (h - 1))}))
        anom_prev = an
    return pd.concat(out, ignore_index=True)


def exceed_probability(pred, sigma, threshold):
    """P(LST > seuil) sous hypothese d'erreur gaussienne."""
    return 1 - stats.norm.cdf((threshold - pred) / sigma)


def local_p90(df):
    """Seuil relatif : percentile 90 historique de chaque cellule."""
    return df.groupby("cell_id")["lst"].quantile(0.90)
