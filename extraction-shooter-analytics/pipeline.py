"""Rebuild this category from its original project directory."""
from pathlib import Path
import subprocess
import sys

project = Path(__file__).resolve().parent
root = project.parent
if __name__ == "__main__":
    for args in [["engine.py", project.name, *sys.argv[1:]], ["reports.py"]]:
        subprocess.run([sys.executable, *args], cwd=root, check=True)
