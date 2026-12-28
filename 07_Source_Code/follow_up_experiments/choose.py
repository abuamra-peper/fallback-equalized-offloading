"""Choose the best configuration of one follow-up batch by the rule of select_tuned.py. For wider ranges the first 30 runs compete too.   choose.py BATCH RUNS OUT.json"""
import glob, json, os, pathlib, subprocess, sys, tempfile
sys.path.insert(0, os.getcwd()); b, runs, out = sys.argv[1:4]; old = json.load(open("/mnt/project-files/10_Tuning/tuned.json")); d = tempfile.mkdtemp()
for f in glob.glob(runs + "/*_MIX_*"): os.symlink(os.path.abspath(f), f"{d}/{os.path.basename(f)}")
if b in "bd":
    from policies import POLICIES
    from extra_policies import WIDER
    for ds in (("wisdm", "speech") if b == "b" else ("ucihar",)):
        for p in WIDER[ds]:
            F = glob.glob(f"/root/w/tune/{ds}/{ds}_MIX_{p}.c*"); assert len({os.path.basename(f).split(".c")[1][:2] for f in F}) == 30, (ds, p, len(F))
            for f in F: os.symlink(f, f"{d}/{os.path.basename(f)}")
subprocess.run([sys.executable, "select_tuned.py", "/root/w/fdata", d, out.replace(".json", "_choice.json")], check=True); new = json.load(open(out.replace(".json", "_choice.json")))
json.dump({ds: {**old[ds], "B6E": old[ds]["B6"], **new.get(ds, {})} for ds in old}, open(out, "w"), indent=1)
