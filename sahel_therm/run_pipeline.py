"""Pipeline complet en ligne de commande.

  python run_pipeline.py --demo                      # donnees simulees (sans internet)
  python run_pipeline.py --gee --project MON_PROJET  # vraies donnees satellitaires (Earth Engine)
"""
import argparse

from sahel_therm import model as M
from sahel_therm.analysis import exposure_table, factor_correlations, load_dataset, regional_series, top_zones


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--demo", action="store_true", help="generer des donnees simulees")
    ap.add_argument("--gee", action="store_true", help="telecharger les vraies donnees via Earth Engine")
    ap.add_argument("--project", default=None, help="identifiant du projet Google Cloud (Earth Engine)")
    ap.add_argument("--step", type=float, default=0.25, help="pas de grille en degres (0.25 par defaut)")
    a = ap.parse_args()

    if a.gee:
        from sahel_therm.data_gee import download
        download(project=a.project, step=a.step)
    elif a.demo:
        from sahel_therm.data_demo import generate
        generate()

    df, is_demo = load_dataset()
    print(f"\nDonnees : {df.shape[0]} lignes, {df.cell_id.nunique()} cellules, "
          f"{df.year.min()}-{df.year.max()} ({'DEMO simulee' if is_demo else 'REELLES'})")

    s, trend = regional_series(df)
    print(f"Tendance regionale (Theil-Sen) : {trend:+.2f} degC / decennie")
    ex = exposure_table(df)
    print("\nTop 5 zones les plus exposees :")
    print(top_zones(ex, 5)[["lat", "lon", "lst_recent", "trend_decade", "score", "ville_proche"]].round(2))
    sp, tp = factor_correlations(df)
    print("\nCorrelations spatiales :", sp.round(2).to_dict())
    print("Correlations temporelles (N-1) :", tp.round(2).to_dict())

    _, metrics, imp, _ = M.train_and_evaluate(df)
    print("\nEvaluation (test 2021+) :")
    for k, v in metrics.items():
        print(f"  {k:36s} RMSE={v['RMSE']:.2f}  MAE={v['MAE']:.2f}  R2={v['R2']:.3f}")


if __name__ == "__main__":
    main()
