#!/usr/bin/env python3
"""Join the per project SZZ summaries into one table, the input that consolidar_dataset.py reads.

Run from this folder after run_szz.sh.
    python resumo_szz.py <szz_dir> <amostra_final.csv>
It writes <szz_dir>/szz_resumo_projetos.csv, one row per project sorted by name, with the domain and origin
of the project followed by the fields of <project>_resumo.json.
"""
import csv, json, os, sys

szz_dir, amostra = sys.argv[1:3]
info = {r["repo"]: r for r in csv.DictReader(open(amostra, encoding="utf-8-sig"))}
campos = ["sha_T", "sha_fim", "commits_na_janela", "assunto_com_termo", "excluidos_cosmeticos", "fix_commits",
          "ghost", "taxa_ghost", "pares", "arquivos_T", "buggy", "pct_buggy", "segundos"]
linhas = []
for repo in sorted(info):
    f = os.path.join(szz_dir, repo.replace("/", "_") + "_resumo.json")
    if not os.path.exists(f):
        sys.exit(f"missing {f}: run run_szz.sh for {repo} first")
    j = json.load(open(f, encoding="utf-8"))
    linhas.append([repo, info[repo]["dominio"], info[repo]["origem"]] + [j[c] for c in campos])
with open(os.path.join(szz_dir, "szz_resumo_projetos.csv"), "w", newline="", encoding="utf-8") as out:
    w = csv.writer(out)
    w.writerow(["repo", "dominio", "origem"] + campos)
    w.writerows(linhas)
print(f"{len(linhas)} projects, {sum(int(l[8]) for l in linhas)} fixes")
