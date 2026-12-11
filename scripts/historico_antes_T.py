#!/usr/bin/env python3
"""History of each production file in the 24 months before T, with the same walk as the churn of szz.py.
For each file it writes the reproduced churn (must equal churn_24m_antes_T), the prior fixes (same KW and
COSM rules as the window), the prior fixes with strong terms only, the distinct authors and the share of the top author.
Run as python3 historico_antes_T.py <manifesto.csv> <dataset_arquivos.csv> <out_dir> <tmp_dir> [repo ...]
"""
import csv, os, re, subprocess, sys, time, collections, shutil, json
INICIO_CHURN = "2022-09-16 23:59:59 -0300"
KW = re.compile(r"\b(fix(e[sd]|ing)?|bugs?|bugfix(es)?|errors?|defects?|patch(e[sd]|ing)?|issues?|faults?|resolve[sd]?|resolving)\b", re.I)
COSM = re.compile(r"\b(lint(ing|er)?|ruff|black|flake8|mypy|typing|typos?|format(ting|ted)?|isort|docstrings?|changelog|whitespace|release|bump(ed|s)?)\b|^\s*revert", re.I)
FORTE = re.compile(r"\b(fix(e[sd]|ing)?|bugs?|bugfix(es)?)\b", re.I)

def git(d, *a):
    r = subprocess.run(["git", "-C", d, "-c", "core.quotepath=off", *a], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace")[:300])
    return r.stdout.decode("utf-8", "replace")

def main():
    man, ds, out, tmp = sys.argv[1:5]; only = set(sys.argv[5:])
    os.makedirs(out, exist_ok=True); os.makedirs(tmp, exist_ok=True)
    m = {r["repo"]: r for r in csv.DictReader(open(man, encoding="utf-8-sig"))}
    files = collections.defaultdict(list)
    for r in csv.DictReader(open(ds, encoding="utf-8")):
        files[r["repo"]].append((r["arquivo"], r["churn_24m_antes_T"]))
    for repo in sorted(m):
        if only and repo not in only: continue
        nome = repo.replace("/", "_"); dest = f"{out}/{nome}_hist.csv"
        if os.path.exists(dest): continue
        t0 = time.time(); d = f"{tmp}/{nome}"
        for t in range(3):
            shutil.rmtree(d, ignore_errors=True)
            r = subprocess.run(["git", "clone", "-q", "--filter=blob:limit=1m", "--no-checkout",
                                f"https://github.com/{repo}.git", d], capture_output=True)
            if r.returncode == 0: break
            time.sleep(20)
        sha_t = m[repo]["sha_T"]
        prod_t = {p for p, _ in files[repo]}
        ren_back = {p: p for p in prod_t}
        churn = collections.Counter(); fix = collections.Counter(); forte = collections.Counter()
        autores = collections.defaultdict(collections.Counter)
        log = git(d, "log", "--no-merges", "-M", "--name-status", f"--since={INICIO_CHURN}",
                  "--format=@@%H%x1f%ae%x1f%s", sha_t)
        subj = ""; ae = ""
        for l in log.splitlines():
            if not l: continue
            if l.startswith("@@"):
                _, ae, subj = l[2:].split("\x1f", 2); continue
            p = l.split("\t"); tp = None
            if p[0].startswith("R") and len(p) == 3:
                if p[2] in ren_back:
                    tp = ren_back[p[2]]; ren_back[p[1]] = ren_back[p[2]]
                elif p[1] in ren_back: tp = ren_back[p[1]]
            elif len(p) > 1 and p[1] in ren_back:
                tp = ren_back[p[1]]
            if tp is None: continue
            churn[tp] += 1; autores[tp][ae.lower()] += 1
            if KW.search(subj) and not COSM.search(subj):
                fix[tp] += 1
                if FORTE.search(subj): forte[tp] += 1
        bad = 0
        with open(dest + ".tmp", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["repo", "arquivo", "churn_rep", "churn_dataset", "fix_antes_T", "fix_forte_antes_T",
                        "autores_24m", "top_autor_share"])
            for p, cd in sorted(files[repo]):
                a = autores.get(p, {})
                n = sum(a.values()) if a else 0
                if str(churn[p]) != cd: bad += 1
                w.writerow([repo, p, churn[p], cd, fix[p], forte[p], len(a), round(max(a.values()) / n, 4) if n else ""])
        os.replace(dest + ".tmp", dest)
        shutil.rmtree(d, ignore_errors=True)
        print(json.dumps({"repo": repo, "files": len(prod_t), "churn_mismatch": bad,
                          "segundos": round(time.time() - t0, 1)}), flush=True)

if __name__ == "__main__":
    main()
