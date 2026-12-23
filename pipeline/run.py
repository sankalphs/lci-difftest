"""A small pipeline runner with a content store: python pipeline/run.py repro|status"""
import fcntl, hashlib, json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STAGES = {"features": (["data/train.csv", "pipeline/features.py"], ["work/features.csv"]),
          "train": (["work/features.csv", "pipeline/train.py"], ["work/model.json"]),
          "eval": (["work/features.csv", "work/model.json", "pipeline/eval.py"], ["work/metrics.json"])}
os.chdir(ROOT)
STORE, LOCK = pathlib.Path(".store"), pathlib.Path("pipeline.lock.json")


def md5(p):
    return hashlib.md5(pathlib.Path(p).read_bytes()).hexdigest()


def main(cmd):
    STORE.mkdir(exist_ok=True); os.makedirs("work", exist_ok=True)
    lockf = open(STORE / "lock", "w"); fcntl.flock(lockf, fcntl.LOCK_EX | fcntl.LOCK_NB)
    lock = json.loads(LOCK.read_text())
    stale = 0
    for name, (deps, outs) in STAGES.items():
        if cmd == "status":
            now = {d: md5(d) for d in deps if not d.startswith("work/")}
            if any(lock[name][d] != h for d, h in now.items()):
                print("DIFF::stale_%s=yes" % name); stale += 1
            continue
        key = hashlib.md5("".join(md5(d) for d in deps).encode()).hexdigest()
        if all((STORE / key / pathlib.Path(o).name).exists() for o in outs):
            print("skip", name)
        else:
            print("run", name, flush=True)
            subprocess.run([sys.executable, deps[-1]], check=True)
            (STORE / key).mkdir(exist_ok=True)
            for o in outs:
                q = pathlib.Path(o)
                if not q.is_symlink():
                    q.replace(STORE / key / q.name)
        for o in outs:
            q = pathlib.Path(o); q.unlink(missing_ok=True); q.symlink_to(os.path.relpath(STORE / key / q.name, "work"))
    sys.exit(3 if stale else 0)


main(sys.argv[1])
