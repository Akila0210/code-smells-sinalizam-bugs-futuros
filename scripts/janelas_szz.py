"""Post hoc analysis S11, buggy labels for observation windows of 6 and 12 months.

The SZZ run of the study uses a window of 24 months after T. This script reuses its pairs of a fix and an introducer
and keeps only the fixes committed up to the end of a shorter window. A file alive at T is buggy in a window when at
least one of those fixes traces back to an introducer that modified it, the same rule as the 24 month label.

Usage, from scripts/
    python janelas_szz.py ../data/szz ../data

It writes data/buggy_janelas.csv (one row per file alive at T, with buggy_6m, buggy_12m and buggy_24m) and
data/fixes_por_janela.csv (number of fixes of each project in each window). It also checks that the 24 month label
rebuilt here is identical to the column buggy of the SZZ output, and stops if it is not. Standard library only.
"""
import csv
import glob
import os
import sys
from datetime import datetime, timedelta, timezone

SZZ = sys.argv[1] if len(sys.argv) > 1 else os.path.join("..", "data", "szz")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join("..", "data")

# End of each window, at 23:59:59 in UTC minus 3 hours, as in szz.py. The fix date is the committer date (%ct).
TZ = timezone(timedelta(hours=-3))
FINS = {
    "6m": datetime(2025, 3, 16, 23, 59, 59, tzinfo=TZ),
    "12m": datetime(2025, 9, 16, 23, 59, 59, tzinfo=TZ),
    "24m": datetime(2026, 9, 16, 23, 59, 59, tzinfo=TZ),
}
FINS = {k: int(v.timestamp()) for k, v in FINS.items()}


def ler(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


linhas, projetos, diferentes = [], [], 0
for caminho in sorted(glob.glob(os.path.join(SZZ, "*_arquivos.csv"))):
    pref = caminho[: -len("_arquivos.csv")]
    arquivos = ler(caminho)
    repo = arquivos[0]["repo"]
    data_fix = {r["fix"]: int(r["data"]) for r in ler(pref + "_fix_commits.csv")}
    pares = ler(pref + "_pares.csv")
    if any(p["fix"] not in data_fix for p in pares):
        sys.exit(f"{repo} has pairs whose fix is missing from the fix list")
    tocados = {k: {p["arquivo_T"] for p in pares if data_fix[p["fix"]] <= fim} for k, fim in FINS.items()}
    for a in arquivos:
        linha = {"repo": a["repo"], "arquivo": a["arquivo"]}
        for k in FINS:
            linha["buggy_" + k] = int(a["arquivo"] in tocados[k])
        diferentes += linha["buggy_24m"] != int(a["buggy"])
        linhas.append(linha)
    proj = {"repo": repo}
    for k, fim in FINS.items():
        proj["fixes_" + k] = sum(d <= fim for d in data_fix.values())
    projetos.append(proj)

if diferentes:
    sys.exit(f"the 24 month label differs from the SZZ output in {diferentes} files")


def grava(nome, registros):
    with open(os.path.join(OUT, nome), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(registros[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(registros)


grava("buggy_janelas.csv", linhas)
grava("fixes_por_janela.csv", projetos)

print(f"{len(linhas)} files alive at T in {len(projetos)} projects, the 24 month label matches the SZZ output")
for k in FINS:
    pct = 100 * sum(l["buggy_" + k] for l in linhas) / len(linhas)
    fixes = sum(p["fixes_" + k] for p in projetos)
    poucos = sum(p["fixes_" + k] < 10 for p in projetos)
    print(f"{k:>3}  buggy files {pct:5.1f}%  fixes {fixes:6d}  projects with fewer than 10 fixes {poucos}")
