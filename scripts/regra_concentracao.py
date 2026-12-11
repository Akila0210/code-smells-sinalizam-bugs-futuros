#!/usr/bin/env python3
r"""
Stopping rule of the sample expansion (fixed before running DPy on new batches, using smell data only).

    python regra_concentracao.py --contagem contagem_smells.csv --ordem ordem_ampliacao_v3.csv --ate-lote 9

The rule is met when each target smell affects at least 30 files and its top 2 projects hold at most 50% of them.
The last possible batch is 16.
"""
import argparse, csv, sys

ALVOS = ["Deep hierarchy", "Rebellious hierarchy", "Long Lambda Function"]
MINIMO, TETO_TOP2, ULTIMO_LOTE = 30, 0.50, 16

ap = argparse.ArgumentParser()
ap.add_argument("--contagem", default="contagem_smells.csv")
ap.add_argument("--ordem", default="ordem_ampliacao_v3.csv")
ap.add_argument("--ate-lote", type=int, required=True)
a = ap.parse_args()

ordem = list(csv.DictReader(open(a.ordem, encoding="utf-8-sig")))
lote_de = {r["repo"].lower(): int(r["lote"]) for r in ordem if r.get("lote", "").isdigit()}
linhas = list(csv.DictReader(open(a.contagem, encoding="utf-8-sig")))
dentro = [r for r in linhas if lote_de.get(r["repo"].lower(), 0) <= a.ate_lote]
faltam = [r["repo"] for r in ordem if r.get("lote", "").isdigit() and int(r["lote"]) <= a.ate_lote
          and r.get("situacao", "") == "in" and r["repo"].lower() not in {x["repo"].lower() for x in linhas}]
if faltam:
    sys.exit("Projects of the requested batches without counts (run DPy and contar_smells.py first): " + ", ".join(faltam))

print(f"Projects considered: {len(dentro)}   N = {sum(int(r['n_producao']) for r in dentro)}   up to batch {a.ate_lote}\n")
ok_geral = True
for s in ALVOS:
    v = sorted(((int(r[s] or 0), r["repo"]) for r in dentro), reverse=True)
    tot = sum(x for x, _ in v); top2 = v[0][0] + v[1][0]
    share = top2 / tot if tot else 1.0
    c1, c2 = tot >= MINIMO, share <= TETO_TOP2
    ok_geral &= c1 and c2
    print(f"{s:22s} total={tot:4d} ({'ok' if c1 else 'MISSING'})  top-2={top2:3d} = {share:5.1%} "
          f"({'ok' if c2 else 'ABOVE 50%'})  projects with >=1: {sum(1 for x, _ in v if x)}  "
          f"largest: " + ", ".join(p.split("/")[1] + " " + str(x) for x, p in v[:3]))
print()
if ok_geral:
    print(f">>> RULE MET at batch {a.ate_lote}. Close the sample here; later batches are discarded.")
elif a.ate_lote >= ULTIMO_LOTE:
    print(f">>> CAP REACHED (batch {ULTIMO_LOTE}). Close the sample and report the concentration as a limitation.")
else:
    print(">>> Rule not met yet: go on to the next batch.")
