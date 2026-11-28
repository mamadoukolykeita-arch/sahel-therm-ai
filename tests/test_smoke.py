"""Tests de fumée : vérifient que le système complet est cohérent.

Lancer depuis le dossier du projet :
    .venv/bin/python -m unittest discover -s tests -v
"""
import unittest

import numpy as np

from sahel_therm import model as M
from sahel_therm.analysis import (cell_series, exposure_table, factor_correlations,
                                 load_dataset, regional_series, trend_table, top_zones)
from sahel_therm.geo import nearest_city
from sahel_therm.viz import build_map, grid_to_rgba


class TestSahelTherm(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.is_demo = load_dataset()
        cls.ex = exposure_table(cls.df)

    def test_01_dataset(self):
        self.assertEqual(list(self.df.columns),
                         ["year", "cell_id", "lat", "lon", "lst", "ndvi", "rain", "elevation"])
        self.assertGreater(len(self.df), 10000)
        self.assertGreater(self.df.cell_id.nunique(), 1000)
        self.assertEqual(self.df.year.min(), 2000)
        self.assertEqual(self.df.year.max(), 2026)
        self.assertTrue(self.df[["lst", "ndvi", "rain", "elevation"]].notna().all().all())

    def test_02_tendances(self):
        tr = trend_table(self.df)
        self.assertEqual(len(tr), self.df.cell_id.nunique())
        self.assertTrue(np.isfinite(tr["trend_decade"].dropna()).all())
        self.assertTrue(((tr["p_value"] >= 0) & (tr["p_value"] <= 1)).all())

    def test_03_exposition(self):
        self.assertEqual(len(self.ex), self.df.cell_id.nunique())
        self.assertTrue(self.ex["score"].between(0, 100).all())
        self.assertEqual(set(self.ex["classe"].dropna()),
                         {"Moderee", "Elevee", "Tres elevee", "Extreme"})
        top = top_zones(self.ex, 5)
        self.assertEqual(len(top), 5)
        self.assertTrue((top["score"].diff().dropna() <= 0).all())

    def test_04_series_et_correlations(self):
        s, ts = regional_series(self.df)
        self.assertEqual(len(s), self.df.year.nunique())
        self.assertTrue(np.isfinite(ts))
        sp, tp = factor_correlations(self.df)
        self.assertTrue(sp.between(-1, 1).all())
        self.assertTrue(tp.between(-1, 1).all())
        cid, hist = cell_series(self.df, 12.639, -8.003)  # Bamako
        self.assertIsInstance(cid, int)
        self.assertEqual(len(hist), self.df.year.nunique())

    def test_05_carte(self):
        d = self.df[self.df.year == self.df.year.max()]
        rgba, bounds = grid_to_rgba(d, "lst", 0, 60)
        self.assertEqual(rgba.ndim, 3)
        self.assertEqual(rgba.shape[2], 4)
        self.assertTrue(np.isfinite(rgba).all())
        self.assertLess(bounds[0][0], bounds[1][0])
        import folium
        m = build_map(self.ex.head(50), "score", 0, 100, "Test")
        self.assertIsInstance(m, folium.Map)
        city, dist = nearest_city(12.639, -8.003)
        self.assertEqual(city, "Bamako")
        self.assertLess(dist, 1)

    def test_06_modele_et_prevision(self):
        model, metrics, imp, _ = M.train_and_evaluate(self.df)
        ml = metrics["Modele ML (tendance + anomalies)"]["RMSE"]
        persist = metrics["Persistance (annee N-1)"]["RMSE"]
        self.assertTrue(np.isfinite(ml) and np.isfinite(persist))
        self.assertLess(ml, persist)           # le ML doit battre la persistance
        self.assertEqual(len(imp), len(M.FEATURES))
        final, d_sup = M.fit_final(self.df)
        fc = M.forecast(self.df, final, d_sup, horizon=5)
        self.assertEqual(len(fc), 5 * self.df.cell_id.nunique())
        self.assertEqual(sorted(fc.year.unique()), list(range(2027, 2032)))
        self.assertTrue((fc["sigma"].diff().fillna(0) >= 0).any())
        prob = M.exceed_probability(fc["lst_pred"], fc["sigma"], 46)
        self.assertTrue(np.all((prob >= 0) & (prob <= 1)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
