from pathlib import Path

ROOT = Path.home() / "Desktop" / "naturecities论文发表"
DATA_FINAL = ROOT / "data_final"
DATA_RAW = ROOT / "data_raw"
GEE_EXPORTS = ROOT / "gee_exports"
OUTPUT = ROOT / "output"

MAIN_PANEL = DATA_FINAL / "china_adm2_year_panel_enhanced_era5heat_2013_2024.csv"
ADM2_BOUNDARY = DATA_RAW / "boundaries" / "china_adm2_geoboundaries.gpkg"
URBAN_GRID_PANEL = DATA_FINAL / "china_urban_grid2km_adm2_year_panel_2016_2024.csv"
URBAN_GRID_RESULTS = OUTPUT / "tables" / "urban_grid2km_adm2year_analysis" / "urban_grid2km_adm2year_model_results_with_weights.csv"

FIG_DIR = OUTPUT / "figures" / "main_figures_final"
TABLE_DIR = OUTPUT / "tables"
SOURCE_DIR = FIG_DIR / "source_data"
START_YEAR = 2016
MAP_YEAR = 2024

CHINA_ALBERS = "+proj=aea +lat_1=25 +lat_2=47 +lat_0=0 +lon_0=105 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs"
