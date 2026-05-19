from pathlib import Path
import subprocess
import sys
from config import ROOT

SCRIPTS = [
    ROOT / "scripts" / "27_draw_fig1_fig2_fig3_final.py",
    ROOT / "scripts" / "28_draw_fig4_fig5_final.py",
]


def main():
    for script in SCRIPTS:
        if not script.exists():
            raise FileNotFoundError(f"Missing script: {script}")
        print("Running", script)
        subprocess.run([sys.executable, str(script)], check=True)

if __name__ == "__main__":
    main()
