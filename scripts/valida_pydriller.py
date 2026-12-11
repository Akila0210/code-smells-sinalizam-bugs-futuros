#!/usr/bin/env python3
"""Compare szz.py with PyDriller's get_commits_last_modified_lines (B-SZZ) on a random sample of fixes.
For each sampled fix, both sides are restricted to production files alive at T (paths mapped to T by
szz.py's own rename map), and compared as sets of (introducer, file at T) pairs.
Run as python3 valida_pydriller.py <scripts_dir> <data_dir> <out_csv> <tmp_dir> repo:N [repo:N ...]   (N=all for every fix)
"""
import csv, os, random, subprocess, sys, shutil, collections
SCRIPTS, DD, OUT, TMP = sys.argv[1:5]; SPECS = sys.argv[5:]
sys.path.insert(0, SCRIPTS)
from szz import mapa_renomeacoes, git, FIM_DATA
from pydriller import Git
man = {r["repo"]: r for r in csv.DictReader(open(f"{DD}/sample/manifesto_amostra_final.csv", encoding="utf-8-sig"))}
prod = collections.defaultdict(set)
for r in csv.DictReader(open(f"{DD}/dataset_arquivos.csv", encoding="utf-8")): prod[r["repo"]].add(r["arquivo"])
rows = []
for spec in SPECS:
    repo, n = spec.split(":"); nome = repo.replace("/", "_"); d = f"{TMP}/{nome}"
    if not os.path.isdir(d):
        subprocess.run(["git", "clone", "-q", "--filter=blob:limit=1m", "--no-checkout", f"https://github.com/{repo}.git", d], check=True)
    fixes = [r["fix"] for r in csv.DictReader(open(f"{DD}/szz/{nome}_fix_commits.csv", encoding="utf-8"))]
    rnd = random.Random(2027)
    amostra = fixes if n == "all" else sorted(rnd.sample(fixes, min(int(n), len(fixes))))
    mine = collections.defaultdict(set)
    for r in csv.DictReader(open(f"{DD}/szz/{nome}_pares.csv", encoding="utf-8")): mine[r["fix"]].add((r["introdutor"], r["arquivo_T"]))
    sha_t = man[repo]["sha_T"]
    fim = git(d, "rev-list", "-1", "--first-parent", f"--before={FIM_DATA}", "HEAD").strip()
    arquivos_t = [p for p in git(d, "ls-tree", "-r", "--name-only", sha_t).splitlines() if p]
    alias = mapa_renomeacoes(d, sha_t, fim, arquivos_t)
    g = Git(d)
    for h in amostra:
        c = g.get_commit(h)
        mods = [m for m in c.modified_files if (m.old_path and alias.get(m.old_path) in prod[repo]) or
                (m.new_path and alias.get(m.new_path) in prod[repo])]
        res = g._calculate_last_commits(c, mods) if mods else {}
        pyd = set()
        for m in mods:
            key = m.old_path if m.change_type.name in ("RENAME", "DELETE") else m.new_path
            key2 = m.new_path if m.change_type.name == "RENAME" else key
            tp = alias.get(m.old_path) if m.old_path else alias.get(m.new_path)
            if tp not in prod[repo]: tp = alias.get(m.new_path)
            for ic in res.get(key2, set()) | res.get(key, set()): pyd.add((ic, tp))
        ours = mine.get(h, set())
        rows.append({"repo": repo, "fix": h, "pares_szz": len(ours), "pares_pydriller": len(pyd), "identico": int(ours == pyd),
                     "so_szz": len(ours - pyd), "so_pydriller": len(pyd - ours), "sem_introdutor": int(not ours and not pyd)})
    print(repo, len(amostra), "identical:", sum(r["identico"] for r in rows if r["repo"] == repo), flush=True)
    shutil.rmtree(d, ignore_errors=True)
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
tot = len(rows); ide = sum(r["identico"] for r in rows); com = [r for r in rows if not r["sem_introdutor"]]
print(f"fixes: {tot}  identical: {ide}  fixes with >=1 introducer: {len(com)}  identical among those: {sum(r['identico'] for r in com)}")
