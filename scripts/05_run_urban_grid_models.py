import numpy as np
import pandas as pd
from config import URBAN_GRID_PANEL, OUTPUT
from utils import resolve_col, to_numeric, fit_twfe, coef_table

OUT_DIR = OUTPUT / "tables" / "urban_grid2km_adm2year_analysis"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    df = pd.read_csv(URBAN_GRID_PANEL, low_memory=False)
    id_col = resolve_col(df, ["shapeID"])
    year_col = resolve_col(df, ["year"])
    y = resolve_col(df, ["summer_LST_p95"])
    tree = resolve_col(df, ["dw_tree_share"])
    grass = resolve_col(df, ["dw_grass_share"])
    water = resolve_col(df, ["dw_water_share"])
    built = resolve_col(df, ["dw_built_share"])
    rain = resolve_col(df, ["summer_rain_mm"], required=False)
    heat = resolve_col(df, ["era5_summer_t2m_mean", "background_heat_pressure_index"], required=False)
    dew = resolve_col(df, ["era5_summer_dewpoint_mean"], required=False)
    ntl = resolve_col(df, ["viirs_avg_rad_mean", "log1p_viirs_avg_rad_mean"], required=False)
    ngrid = resolve_col(df, ["n_grid_points"], required=False)
    xvars = [tree, grass, water, built]
    controls = [c for c in [rain, heat, dew, ntl] if c is not None]
    df[id_col] = df[id_col].astype(str).str.strip()
    to_numeric(df, [year_col, y] + xvars + controls + ([ngrid] if ngrid else []))
    if ngrid:
        df["w_sqrt_n_grid"] = np.sqrt(df[ngrid].clip(lower=1))
        df["w_cap99_n_grid"] = df[ngrid].clip(lower=1, upper=df[ngrid].quantile(0.99))
    rows = []
    def run(label, data, w=None):
        res, used = fit_twfe(data, y, xvars, controls, id_col, year_col, id_col, weight_col=w)
        rows.append(coef_table(res, xvars, ["Tree", "Grass", "Water", "Built-up"], label, len(used), used[id_col].nunique()))
    run("A_unweighted", df)
    if ngrid:
        run("B_unweighted_min20", df[df[ngrid] >= 20].copy())
    if ntl:
        run("C_unweighted_high_NTL", df[df[ntl] >= df[ntl].quantile(0.50)].copy())
    if ngrid:
        run("D_weight_sqrt_n_grid", df, "w_sqrt_n_grid")
        run("E_weight_cap99_n_grid", df, "w_cap99_n_grid")
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(OUT_DIR / "urban_grid2km_adm2year_model_results_with_weights.csv", index=False, encoding="utf-8-sig")
    print("Saved", OUT_DIR / "urban_grid2km_adm2year_model_results_with_weights.csv")

if __name__ == "__main__":
    main()
