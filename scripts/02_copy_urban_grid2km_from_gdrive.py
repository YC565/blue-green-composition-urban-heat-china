from pathlib import Path
import shutil
import zipfile
import re
import pandas as pd
from config import ROOT

OUT_DIR = ROOT / "gee_exports" / "urban_grid2km"
OUT_DIR.mkdir(parents=True, exist_ok=True)
MANUAL_GDRIVE_FOLDER = None
PATTERN = "china_adm2_urban_grid2km_*.csv"


def find_drive_folder():
    if MANUAL_GDRIVE_FOLDER:
        p = Path(MANUAL_GDRIVE_FOLDER)
        if p.exists():
            return p
    candidates = []
    for drive in ["G:", "H:", "I:", "D:", "E:", "F:"]:
        candidates += [Path(drive) / "My Drive" / "naturecities_urban_grid2km", Path(drive) / "我的云端硬盘" / "naturecities_urban_grid2km", Path(drive) / "Google Drive" / "My Drive" / "naturecities_urban_grid2km", Path(drive) / "Google Drive" / "我的云端硬盘" / "naturecities_urban_grid2km"]
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError("Google Drive export folder not found. Set MANUAL_GDRIVE_FOLDER.")


def parse_year_tile(name):
    m = re.search(r"urban_grid2km_(\d{4})_tile_(\d+)", name)
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def main():
    src = find_drive_folder()
    files = sorted(src.glob(PATTERN))
    if not files:
        for z in sorted(src.glob("*.zip")):
            with zipfile.ZipFile(z, "r") as f:
                f.extractall(OUT_DIR)
        files = sorted(OUT_DIR.glob(PATTERN))
    for f in files:
        dst = OUT_DIR / f.name
        if not dst.exists() or dst.stat().st_size != f.stat().st_size:
            shutil.copy2(f, dst)
        print("Copied", dst.name)
    inv = []
    for f in sorted(OUT_DIR.glob(PATTERN)):
        y, t = parse_year_tile(f.name)
        inv.append({"file": f.name, "year": y, "tile": t, "size_mb": f.stat().st_size / 1024 / 1024})
    pd.DataFrame(inv).to_csv(OUT_DIR / "urban_grid2km_file_inventory.csv", index=False, encoding="utf-8-sig")

if __name__ == "__main__":
    main()
