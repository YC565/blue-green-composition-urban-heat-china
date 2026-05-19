from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXTENDED = HERE / "extended"


def main():
    scripts = sorted(EXTENDED.glob("*.py"))
    if not scripts:
        print("No Extended Data figure scripts found in", EXTENDED)
        return
    for script in scripts:
        print("Running", script.name)
        subprocess.run([sys.executable, str(script)], check=True)

if __name__ == "__main__":
    main()
