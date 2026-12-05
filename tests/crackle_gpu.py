"""Run the current paired GPU physical-radius and debris-bank regression checks."""
import subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1]
for label in ('before','after'):
    subprocess.run([str(root/'fireworks_gpu.exe'),'--script','tests/detail_micro_probe.py',label],cwd=root,check=True)
