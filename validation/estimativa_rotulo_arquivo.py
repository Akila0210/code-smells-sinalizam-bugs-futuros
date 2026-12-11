#!/usr/bin/env python3
"""Carry the precision of the fix heuristic over to the file labels (Section VI of the paper).

For each buggy file in the base of RQ1 and RQ3, count the distinct fixes that produced bug introducing commits in it.
If each fix is not a real fix independently with probability 1 minus precision, a file label is wrong only when none
of its fixes is real, so P is (1 minus precision) raised to the power k.

Run from this folder.
    python estimativa_rotulo_arquivo.py ../data 0.75
"""
import csv, glob, os, sys, collections

DD = sys.argv[1]; p = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75
base = {}
for r in csv.DictReader(open(os.path.join(DD, "dataset_arquivos.csv"), encoding="utf-8")):
    if r["incluido"] == "1" and r["dpy_erro"] == "nenhum":
        base[(r["repo"].replace("/", "_"), r["arquivo"])] = r["smelly_gt10"] == "1"
fixes = collections.defaultdict(set)
for f in glob.glob(os.path.join(DD, "szz", "*_pares.csv")):
    pasta = os.path.basename(f)[:-len("_pares.csv")]
    for r in csv.DictReader(open(f, encoding="utf-8")):
        k = (pasta, r["arquivo_T"])
        if k in base: fixes[k].add(r["fix"])
for nome, grupo in [("all", None), ("clean", False), ("smelly", True)]:
    ks = [len(v) for k, v in fixes.items() if grupo is None or base[k] == grupo]
    um = sum(1 for k in ks if k == 1) / len(ks); err = sum((1 - p) ** k for k in ks) / len(ks)
    print(f"{nome:7s} buggy={len(ks):5d}  single fix={um:.3f}  labels resting only on non-fixes (expected)={err:.3f}")
