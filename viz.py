"""Visualisation : palette, raster RGBA et carte interactive Folium (fond satellite)."""
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize

from .config import BBOX, GRID_STEP
from .geo import CITIES, MALI_POLYGON

# Palette "chaleur" : bleu -> jaune pale -> orange -> rouge fonce
HEAT_CMAP = LinearSegmentedColormap.from_list(
    "sahel_heat", ["#313695", "#74add1", "#ffffbf", "#fdae61", "#d73027", "#7f0000"])
# Palette divergente pour tendances / ecarts
DIV_CMAP = LinearSegmentedColormap.from_list("sahel_div", ["#2A6F97", "#f7f7f7", "#E4572E", "#7f0000"])
GREEN_CMAP = LinearSegmentedColormap.from_list("sahel_green", ["#F6E7C8", "#C9D78B", "#3C8D40", "#0B3D0B"])
CLASS_COLORS = {"Moderee": "#E9A23B", "Elevee": "#E4572E", "Tres elevee": "#B5172F", "Extreme": "#4A0A14"}


def grid_to_rgba(df, value_col, vmin, vmax, cmap=HEAT_CMAP, step=GRID_STEP):
    """Convertit un tableau (lat, lon, valeur) en image RGBA (float 0-1) alignee sur la grille.
    Les cellules hors Mali restent transparentes. Retourne (rgba, bounds[[s,w],[n,e]])."""
    lon0 = BBOX["west"] + step / 2
    lat0 = BBOX["south"] + step / 2          # centre de la rangee la plus au sud (comme geo.grid_axes)
    n_lon = int(np.ceil((BBOX["east"] - BBOX["west"]) / step))
    n_lat = int(np.ceil((BBOX["north"] - BBOX["south"]) / step))
    ix = np.round((df["lon"].values - lon0) / step).astype(int)
    iy = (n_lat - 1) - np.round((df["lat"].values - lat0) / step).astype(int)   # rangee 0 = nord
    Z = np.full((n_lat, n_lon), np.nan)
    ok = (ix >= 0) & (ix < n_lon) & (iy >= 0) & (iy < n_lat)
    Z[iy[ok], ix[ok]] = df[value_col].values[ok]
    rgba = cmap(Normalize(vmin=vmin, vmax=vmax, clip=True)(Z))
    rgba[np.isnan(Z), 3] = 0.0
    bounds = [[BBOX["south"], BBOX["west"]],
              [BBOX["south"] + n_lat * step, BBOX["west"] + n_lon * step]]
    return rgba, bounds


def build_map(df, value_col, vmin, vmax, label, cmap=HEAT_CMAP, opacity=0.75, satellite=True,
              highlight=None):
    """Carte Folium interactive : fond satellite Esri + couche de valeurs + villes + contour."""
    import folium
    import branca.colormap as bcm

    m = folium.Map(location=[17.5, -3.5], zoom_start=5, tiles=None, control_scale=True,
                   prefer_canvas=True, min_zoom=4, max_zoom=10)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Imagerie : Esri, Maxar, Earthstar Geographics", name="Satellite", show=satellite).add_to(m)
    folium.TileLayer("OpenStreetMap", name="Carte routiere", show=not satellite).add_to(m)
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Shaded_Relief/MapServer/tile/{z}/{y}/{x}",
        attr="Imagerie : Esri", name="Relief (Esri)", show=False).add_to(m)

    rgba, bounds = grid_to_rgba(df, value_col, vmin, vmax, cmap)
    folium.raster_layers.ImageOverlay(image=rgba, bounds=bounds, opacity=opacity, mercator_project=True,
                                      name=label, interactive=False, cross_origin=False).add_to(m)

    folium.PolyLine([(lat, lon) for lon, lat in MALI_POLYGON], color="#ffffff", weight=2, opacity=0.8,
                    name="Contour (approx.)").add_to(m)
    fg = folium.FeatureGroup(name="Villes")
    for name, (lat, lon) in CITIES.items():
        folium.CircleMarker((lat, lon), radius=4, color="#2B1B17", weight=1, fill=True,
                            fill_color="#F6E7C8", fill_opacity=1, tooltip=name).add_to(fg)
    fg.add_to(m)
    if highlight is not None:
        folium.Marker(highlight, icon=folium.Icon(color="red", icon="info-sign"),
                      tooltip="Zone selectionnee").add_to(m)

    colors = [cmap(x) for x in np.linspace(0, 1, 7)]
    cb = bcm.LinearColormap(colors, vmin=vmin, vmax=vmax, caption=label)
    cb.add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    m.fit_bounds([[BBOX["south"], BBOX["west"]], [BBOX["north"], BBOX["east"]]])
    return m
