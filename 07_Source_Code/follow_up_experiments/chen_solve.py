"""Solve the Chen adaptation for all calibrations and grid sizes before any run (about 3 s each).   chen_solve.py CAL_DIR"""
import json, pathlib, sys
from policies import POLICIES
for f in sorted(pathlib.Path(sys.argv[1]).glob("*_cal_seed*.json")):
    if "ucihar" in f.name: continue
    for b in (5, 10):
        for n in (5, 10, 20): print(f.name, b, n, POLICIES["CHEN"](json.load(open(f)), bins=b, window=10, n_max=n).gap)
