import pandas as pd
from config import ROOT

IN_DIR = ROOT / "gee_exports" / "urban_grid2km"
OUT_PATH = IN_DIR / "china_urban_grid2km_panel_slim.csv"
CHUNK_SIZE = 300_000
PATTERN = "china_adm2_urban_grid2km_*.csv"
KEEP = ["shapeGroup", "shapeID", "shapeISO", "shapeName", "shapeType", "year", "tile_id", "source_file", "grid_lon", "grid_lat", "summer_LST_mean", "summer_LST_p95", "dw_tree_share", "dw_grass_share", "dw_water_share", "dw_built_share", "dw_blue_green_share", "modis_summer_evi_mean", "era5_summer_t2m_mean", "era5_summer_dewpoint_mean", "summer_rain_mm", "viirs_avg_rad_mean", "srtm_elevation_mean", "srtm_slope_mean"]


def main():
    if OUT_PATH.exists():
        OUT_PATH.unlink()
    total = 0
    first = True
    for f in sorted(IN_DIR.glob(PATTERN)):
        header = pd.read_csv(f, nrows=0)
        usecols = [c for c in KEEP if c in header.columns]
        for chunk in pd.read_csv(f, usecols=usecols, chunksize=CHUNK_SIZE, low_memory=False):
            chunk["source_file"] = f.name
            chunk.to_csv(OUT_PATH, mode="w" if first else "a", header=first, index=False, encoding="utf-8-sig")
            first = False
            total += len(chunk)
            print("Rows", total)
    print("Saved", OUT_PATH)

if __name__ == "__main__":
    main()
