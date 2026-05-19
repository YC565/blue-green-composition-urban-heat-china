import numpy as np
import pandas as pd
from config import ROOT, URBAN_GRID_PANEL

IN_PATH = ROOT / "gee_exports" / "urban_grid2km" / "china_urban_grid2km_panel_slim.csv"
OUT_PATH = URBAN_GRID_PANEL
CHUNK_SIZE = 500_000
VARS = ["summer_LST_p95", "summer_LST_mean", "dw_tree_share", "dw_grass_share", "dw_water_share", "dw_built_share", "dw_blue_green_share", "modis_summer_evi_mean", "era5_summer_t2m_mean", "era5_summer_dewpoint_mean", "summer_rain_mm", "viirs_avg_rad_mean", "srtm_elevation_mean", "srtm_slope_mean", "grid_lon", "grid_lat"]


def main():
    header = pd.read_csv(IN_PATH, nrows=0)
    usecols = ["shapeID", "year"] + [c for c in VARS if c in header.columns]
    if "shapeName" in header.columns:
        usecols.append("shapeName")
    parts = []
    for chunk in pd.read_csv(IN_PATH, usecols=usecols, chunksize=CHUNK_SIZE, low_memory=False):
        chunk["shapeID"] = chunk["shapeID"].astype(str).str.strip()
        chunk["year"] = pd.to_numeric(chunk["year"], errors="coerce")
        for c in VARS:
            if c in chunk.columns:
                chunk[c] = pd.to_numeric(chunk[c], errors="coerce")
        agg = {f"{v}_sum": (v, "sum") for v in VARS if v in chunk.columns}
        agg.update({f"{v}_count": (v, "count") for v in VARS if v in chunk.columns})
        agg["n_grid_points"] = ("shapeID", "size")
        if "shapeName" in chunk.columns:
            agg["shapeName"] = ("shapeName", "first")
        parts.append(chunk.groupby(["shapeID", "year"], as_index=False).agg(**agg))
    p = pd.concat(parts, ignore_index=True)
    sum_cols = [c for c in p.columns if c.endswith("_sum")]
    count_cols = [c for c in p.columns if c.endswith("_count")]
    agg_final = {c: "sum" for c in sum_cols + count_cols + ["n_grid_points"]}
    if "shapeName" in p.columns:
        agg_final["shapeName"] = "first"
    out = p.groupby(["shapeID", "year"], as_index=False).agg(agg_final)
    for v in VARS:
        s, n = f"{v}_sum", f"{v}_count"
        if s in out.columns and n in out.columns:
            out[v] = out[s] / out[n].replace(0, np.nan)
    out = out.drop(columns=[c for c in out.columns if c.endswith("_sum") or c.endswith("_count")])
    out = out[out["n_grid_points"] >= 5].copy()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_PATH, index=False, encoding="utf-8-sig")
    print("Saved", OUT_PATH, out.shape)

if __name__ == "__main__":
    main()
