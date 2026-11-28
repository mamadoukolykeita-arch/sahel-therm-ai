"""SAHEL-THERM AI - application web (utilisable sur telephone).
Lancer :  streamlit run app.py
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from matplotlib import colormaps
from streamlit_folium import st_folium

from sahel_therm import model as M
from sahel_therm.analysis import (band_series, cell_series, exposure_table, factor_correlations,
                                  load_dataset, regional_series, top_zones)
from sahel_therm.geo import nearest_city
from sahel_therm.viz import CLASS_COLORS, DIV_CMAP, GREEN_CMAP, HEAT_CMAP, build_map

st.set_page_config(page_title="SAHEL-THERM AI", page_icon="🌡️", layout="wide",
                   initial_sidebar_state="collapsed")

st.markdown("""
<style>
.block-container {padding-top: 1rem; padding-left: 0.8rem; padding-right: 0.8rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg,#2B1B17 0%,#9E1B32 45%,#E4572E 75%,#E9A23B 100%);
       border-radius: 16px; padding: 18px 20px; color: #F6E7C8; margin-bottom: 10px;}
.hero h1 {margin: 0; font-size: 1.7rem; color: #fff;}
.hero p {margin: 4px 0 0 0; font-size: .95rem; opacity: .95;}
div[data-testid="stMetric"] {background:#F6E7C8; border-radius:12px; padding:8px 12px; border-left:6px solid #E4572E;}
div[data-testid="stMetric"] * {color:#2B1B17 !important;}
button[data-baseweb="tab"] {font-weight: 600;}
</style>
<link rel="manifest" href="/app/static/manifest.webmanifest">
<meta name="theme-color" content="#9E1B32">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<div class="hero"><h1>🌡️ SAHEL-THERM AI</h1>
<p>Cartographie, analyse et prédiction des températures de surface au Mali · données satellitaires 2000-2026</p></div>
""", unsafe_allow_html=True)

# Installation mobile : enregistrement du service worker (silencieux si indisponible).
st.components.v1.html("""
<script>
(function () {
  var target = (window.parent && window.parent !== window) ? window.parent : window;
  if (target.navigator && target.navigator.serviceWorker) {
    target.navigator.serviceWorker.register('/app/static/sw.js').catch(function () {});
  }
})();
</script>
""", height=0)


def show_plot(fig):
    fig.update_layout(margin=dict(l=8, r=8, t=40, b=8), legend=dict(orientation="h", y=-0.2))
    try:
        st.plotly_chart(fig, width="stretch")
    except TypeError:                      # anciennes versions de Streamlit
        st.plotly_chart(fig, use_container_width=True)


def show_map(m, key):
    try:
        return st_folium(m, height=460, use_container_width=True, returned_objects=["last_clicked"], key=key)
    except TypeError:
        return st_folium(m, height=460, returned_objects=["last_clicked"], key=key)


@st.cache_data(show_spinner="Chargement des données…")
def get_data():
    return load_dataset()


@st.cache_data(show_spinner="Analyse des zones exposées…")
def get_exposure(_df, key):
    return exposure_table(_df)


@st.cache_data(show_spinner="Calcul des corrélations…")
def get_factors(_df, key):
    return factor_correlations(_df)


@st.cache_resource(show_spinner="Entraînement du modèle de prédiction…")
def get_model(_df, key):
    model, metrics, imp, test = M.train_and_evaluate(_df)
    final, d_sup = M.fit_final(_df)
    return metrics, imp, final, d_sup


df, is_demo = get_data()
key = (is_demo, len(df))
ex = get_exposure(df, key)
y0, y1 = int(df.year.min()), int(df.year.max())

if is_demo:
    st.warning("**MODE DÉMONSTRATION** : les données affichées sont **simulées**, ce ne sont pas des mesures "
               "satellitaires. Lancez `python run_pipeline.py --gee` pour utiliser les vraies données.")

tab_map, tab_evo, tab_fac, tab_pred, tab_about = st.tabs(
    ["🗺️ Carte", "📈 Évolution", "🔍 Facteurs", "🔮 Prédiction", "ℹ️ À propos"])

# ------------------------------------------------------------------ CARTE
with tab_map:
    year = st.slider("Année", y0, y1, y1, key="year_map")
    var = st.radio("Variable", ["Température de surface", "Indice d'exposition", "Végétation (NDVI)", "Pluie annuelle"],
                   horizontal=True)
    d = df[df.year == year]
    lo, hi = float(df.lst.quantile(0.01)), float(df.lst.quantile(0.99))
    if var == "Température de surface":
        data, col, vmin, vmax, label, cmap = d, "lst", lo, hi, f"LST saison chaude {year} (°C)", HEAT_CMAP
    elif var == "Indice d'exposition":
        data, col, vmin, vmax, label, cmap = ex, "score", 0, 100, "Indice d'exposition (0-100)", HEAT_CMAP
    elif var == "Végétation (NDVI)":
        data, col, vmin, vmax, label, cmap = d, "ndvi", 0.0, 0.7, f"NDVI {year}", GREEN_CMAP
    else:
        data, col, vmin, vmax, label, cmap = d, "rain", 0, 1000, f"Pluie {year} (mm)", colormaps["YlGnBu"]

    c1, c2, c3 = st.columns(3)
    c1.metric(f"LST moyenne {year}", f"{d.lst.mean():.1f} °C")
    hot = d.loc[d.lst.idxmax()]
    c2.metric("Cellule la plus chaude", f"{hot.lst:.1f} °C", f"{nearest_city(hot.lat, hot.lon)[0]} (proche)", delta_color="off")
    c3.metric("Cellules > 45 °C", f"{100 * (d.lst > 45).mean():.0f} %")

    m = build_map(data, col, vmin, vmax, label, cmap=cmap, highlight=st.session_state.get("click"))
    out = show_map(m, "map_main")
    st.caption("Touchez la carte pour afficher l'historique de la zone. Fond satellite : Esri (connexion internet requise).")
    clk = (out or {}).get("last_clicked")
    if clk:
        st.session_state["click"] = (clk["lat"], clk["lng"])
        cid, s = cell_series(df, clk["lat"], clk["lng"])
        row = s.iloc[-1]
        city, dist = nearest_city(row.lat, row.lon)
        st.subheader(f"Zone sélectionnée : {row.lat:.2f}°N, {row.lon:.2f}° · à ~{dist:.0f} km de {city}")
        fig = px.line(s, x="year", y="lst", markers=True, labels={"year": "Année", "lst": "LST (°C)"},
                      color_discrete_sequence=["#E4572E"])
        show_plot(fig)

    st.subheader("Top 10 des zones les plus exposées")
    tz = top_zones(ex, 10)[["lat", "lon", "ville_proche", "distance_km", "lst_recent", "trend_decade", "score", "classe"]]
    tz.columns = ["Lat", "Lon", "Ville proche", "Dist. (km)", "LST récente (°C)", "Tendance (°C/déc.)", "Score", "Classe"]
    st.dataframe(tz.round(2), hide_index=True)
    cl = ex["classe"].value_counts().reindex(list(CLASS_COLORS)).reset_index()
    cl.columns = ["Classe", "Cellules"]
    show_plot(px.bar(cl, x="Classe", y="Cellules", color="Classe", color_discrete_map=CLASS_COLORS,
                     title="Répartition des classes d'exposition"))

# ------------------------------------------------------------------ EVOLUTION
with tab_evo:
    s, ts = regional_series(df)
    a, b = st.columns(2)
    a.metric("Tendance régionale (Theil-Sen)", f"{ts:+.2f} °C / décennie")
    b.metric(f"Écart {y0}-{y0 + 4} → {y1 - 4}-{y1}", f"{ex.delta.mean():+.2f} °C")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=s.year, y=s.p90, line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=s.year, y=s.p10, fill="tonexty", fillcolor="rgba(228,87,46,.20)", line=dict(width=0),
                             name="Zone P10-P90"))
    fig.add_trace(go.Scatter(x=s.year, y=s["mean"], mode="lines+markers", name="Moyenne Mali",
                             line=dict(color="#9E1B32", width=3)))
    fig.add_trace(go.Scatter(x=s.year, y=s.fit, name="Tendance linéaire", line=dict(color="#2B1B17", dash="dash")))
    fig.update_layout(title="LST moyenne de la saison chaude (mars-mai)", yaxis_title="°C", xaxis_title="Année")
    show_plot(fig)

    bs = band_series(df)
    show_plot(px.line(bs, x="year", y="lst", color="bande", title="Évolution par bande de latitude (approx.)",
                      labels={"lst": "LST (°C)", "year": "Année", "bande": ""}))

    st.subheader("Carte des tendances (°C / décennie)")
    lim = float(np.nanquantile(np.abs(ex.trend_decade), 0.98))
    show_map(build_map(ex, "trend_decade", -lim, lim, "Tendance (°C/décennie)", cmap=DIV_CMAP), "map_trend")
    st.caption(f"{100 * ex.significant.mean():.0f} % des cellules ont une tendance statistiquement significative "
               "(test de Mann-Kendall, p < 0,05).")

# ------------------------------------------------------------------ FACTEURS
with tab_fac:
    spatial, temporal = get_factors(df, key)
    metrics, imp, final, d_sup = get_model(df, key)
    st.markdown("**Où fait-il chaud ? (corrélations spatiales de Spearman, entre cellules)**")
    show_plot(px.bar(spatial.reset_index(), x="spatiale", y="index", orientation="h", color="spatiale",
                     color_continuous_scale="RdBu_r", range_color=[-1, 1], labels={"index": "", "spatiale": "ρ"}))
    st.markdown("**Quand fait-il plus chaud ? (résidus de tendance vs anomalies de l'année précédente)**")
    show_plot(px.bar(temporal.reset_index(), x="temporelle", y="index", orientation="h", color="temporelle",
                     color_continuous_scale="RdBu_r", range_color=[-1, 1], labels={"index": "", "temporelle": "ρ"}))
    st.markdown("**Importance des variables dans le modèle de prédiction (par permutation)**")
    show_plot(px.bar(imp.reset_index(), x=0, y="index", orientation="h", labels={"index": "", "0": "Importance"},
                     color_discrete_sequence=["#E4572E"]))
    st.info("⚠️ Corrélation ≠ causalité : latitude, pluie et végétation sont fortement liées entre elles. "
            "Interprétez ces graphiques avec prudence.")

# ------------------------------------------------------------------ PREDICTION
with tab_pred:
    metrics, imp, final, d_sup = get_model(df, key)
    rmse = metrics["Modele ML (tendance + anomalies)"]["RMSE"]
    target = st.select_slider("Année à prédire", options=list(range(y1 + 1, y1 + 6)), value=y1 + 1)
    c1, c2 = st.columns(2)
    rain_d = c1.slider("Scénario de pluie (%)", -40, 40, 0, step=5) / 100
    ndvi_d = c2.slider("Scénario de végétation (%)", -40, 40, 0, step=5) / 100
    mode = st.radio("Seuil de « température élevée »", ["Seuil absolu (°C)", "Record local (P90 de la zone)"], horizontal=True)
    fc = M.forecast(df, final, d_sup, horizon=5, rain_delta=rain_d, ndvi_delta=ndvi_d, rmse=rmse)
    f = fc[fc.year == target].copy()
    if mode.startswith("Seuil"):
        thr = st.slider("Seuil (°C)", 38, 52, 46)
    else:
        thr = f["cell_id"].map(M.local_p90(df))
    f["prob"] = M.exceed_probability(f["lst_pred"], f["sigma"], thr) * 100
    what = st.radio("Afficher", ["Température prévue", "Probabilité de dépasser le seuil"], horizontal=True)
    if what == "Température prévue":
        m = build_map(f, "lst_pred", float(df.lst.quantile(0.01)), float(df.lst.quantile(0.99)), f"LST prévue {target} (°C)")
    else:
        m = build_map(f, "prob", 0, 100, f"Probabilité de dépassement {target} (%)")
    show_map(m, "map_pred")
    st.caption(f"Incertitude ≈ ±{rmse:.1f} °C à 1 an (augmente avec l'horizon). Hypothèse d'erreur gaussienne.")

    top = f.sort_values(["prob", "lst_pred"], ascending=False).head(10).copy()
    top["Ville proche"] = [nearest_city(r.lat, r.lon)[0] for r in top.itertuples()]
    st.dataframe(top[["lat", "lon", "Ville proche", "lst_pred", "prob"]].rename(
        columns={"lat": "Lat", "lon": "Lon", "lst_pred": "LST prévue (°C)", "prob": "Probabilité (%)"}).round(1),
        hide_index=True)

    st.subheader("Qualité du modèle (test sur les années récentes, prévision à 1 an)")
    mt = pd.DataFrame(metrics).T.round(3)
    st.dataframe(mt)
    st.caption("Le modèle ML doit faire mieux que la « tendance seule » et la « persistance » pour être utile.")

# ------------------------------------------------------------------ A PROPOS
with tab_about:
    st.markdown("""
**SAHEL-THERM AI** analyse la température de surface (LST, *Land Surface Temperature*) du Mali à partir de données satellitaires.

**Sources (mode réel)** : MODIS MOD11A2 (LST), MODIS MOD13A2 (NDVI), CHIRPS (pluie), SRTM (altitude), via Google Earth Engine.

**Indicateur** : LST diurne moyenne de la saison chaude (mars-mai), grille de ~28 km.

**Méthode de prédiction** : tendance linéaire par cellule + modèle de gradient boosting sur les anomalies
(NDVI et pluie de l'année précédente, anomalie précédente, position, altitude). Validation temporelle.

**Limites** : la LST n'est pas la température de l'air ; les nuages et la qualité des pixels ne sont pas filtrés finement ;
les prévisions à plusieurs années sont indicatives.
""")
