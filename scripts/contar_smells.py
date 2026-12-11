#!/usr/bin/env python3
r"""
Count production files affected by each smell (stopping rule of the sample expansion).
Uses smell data only, so the sample can be closed before SZZ runs.

    python contar_smells.py --manifesto manifest.csv --resultados dpy_out

It prints a report and writes contagem_smells.csv (project x smell).
"""
import argparse, csv, glob, os, re, sys, collections

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar_repos import eh_producao, _lista  # same production filter

EXCLUIDOS_QP2 = {"hub-like modularization", "broken hierarchy"}
ALVOS_PADRAO = ["Rebellious hierarchy", "Long Lambda Function", "Deep hierarchy"]
INVIAVEIS = {"missing default": "match-case needs Python 3.10; rare at T"}
DESIGN = ["Broken hierarchy", "Broken modularization", "Deep hierarchy",
          "Hub-like modularization", "Insufficient modularization", "Multifaceted abstraction",
          "Rebellious hierarchy", "Wide hierarchy"]
IMPL = ["Complex conditional", "Complex method", "Empty catch block", "Long Lambda Function",
        "Long identifier", "Long message chain", "Long method", "Long parameter list",
        "Long statement", "Magic number", "Missing default"]
CORTES_QP1 = [0, 5, 10, 20]


def relativo(arquivo, caminho, pasta):
    a = str(arquivo).replace("\\", "/")
    base = str(caminho).replace("\\", "/").rstrip("/") + "/"
    if a.lower().startswith(base.lower()):
        return a[len(base):]
    marca = "/" + pasta + "/"
    i = a.find(marca)
    return a[i + len(marca):] if i >= 0 else None


def ler_csv(caminho):
    with open(caminho, encoding="utf-8", errors="replace", newline="") as f:
        yield from csv.DictReader(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifesto", default="manifesto.csv")
    ap.add_argument("--resultados", default="resultados-v1")
    ap.add_argument("--minimo", type=int, default=30)
    ap.add_argument("--alvos", default=",".join(ALVOS_PADRAO),
                    help="comma-separated target smells")
    ap.add_argument("--todos", action="store_true", help="include projects without CONFERIDO=ok")
    ap.add_argument("--saida", default="contagem_smells.csv")
    args = ap.parse_args()

    with open(args.manifesto, encoding="utf-8-sig") as f:
        manifesto = list(csv.DictReader(f))
    if not args.todos:
        manifesto = [r for r in manifesto if r.get("CONFERIDO", "").strip().lower() == "ok"]
    if "excl_migracoes" not in (manifesto[0].keys() if manifesto else {}):
        print("  !! manifest in an old format: run the inventory phase of preparar_repos.py again to "
              "update the file counts (migrations and vendored code)\n")

    alvos = [a.strip() for a in args.alvos.split(",") if a.strip()]
    por_proj = {}                               # for each repo and smell, the set of files
    deteccoes = {}                              # for each repo and file, the number of detections (excluded smells left out)
    erros, sem_saida, n_prod = {}, [], {}
    for r in manifesto:
        repo = r["repo"]; pasta = repo.replace("/", "_")
        pkgs, extra = _lista(r["pacotes_detectados"]), _lista(r.get("excluir_extra"))
        dirr = os.path.join(args.resultados, pasta)
        csvs = glob.glob(os.path.join(dirr, "*_design_smells.csv")) + \
            glob.glob(os.path.join(dirr, "*_implementation_smells.csv"))
        if len(csvs) < 2:
            sem_saida.append(repo)
            continue
        n_prod[repo] = int(r.get("py_producao_em_T") or 0)
        s = collections.defaultdict(set); d = collections.Counter()
        for c in csvs:
            for linha in ler_csv(c):
                rel = relativo(linha.get("File", ""), r["caminho"], pasta)
                if not rel or not eh_producao(rel, pkgs, extra):
                    continue
                smell = linha.get("Smell", "").strip()
                s[smell].add(rel)
                if smell.lower() not in EXCLUIDOS_QP2:
                    d[rel] += 1
        por_proj[repo], deteccoes[repo] = s, d
        # files with a DPy module error (design smells unreliable)
        logs = sorted(glob.glob(os.path.join(dirr, "log_*.log")))
        e = set()
        if logs:
            txt = open(logs[-1], encoding="utf-8", errors="replace").read()
            for m in re.findall(r"Error processing file (.+?\.py):", txt):
                rel = relativo(m, r["caminho"], pasta)
                if rel and eh_producao(rel, pkgs, extra):
                    e.add(rel)
        erros[repo] = e

    if sem_saida:
        print("  no DPy results (not run yet): " + ", ".join(sem_saida) + "\n")
    projetos = list(por_proj)
    if not projetos:
        sys.exit("No project with results to count.")

    def total(smell):
        return sum(len(por_proj[p].get(smell, ())) for p in projetos)

    N = sum(n_prod.values())
    maior = max(projetos, key=lambda p: n_prod[p])
    print(f"Projects counted: {len(projetos)}   production files (manifest): {N}   "
          f"largest: {maior} ({100 * n_prod[maior] / max(N, 1):.0f}% of the total)\n")

    print(f"{'smell':30s} {'affected files':>18s}   status")
    for smell in DESIGN + IMPL:
        t = total(smell)
        if smell.lower() in EXCLUIDOS_QP2:
            sit = "excluded from RQ2"
        elif smell in alvos:
            sit = "TARGET ok" if t >= args.minimo else f"TARGET: {args.minimo - t} missing"
        elif smell.lower() in INVIAVEIS:
            sit = f"{'ok' if t >= args.minimo else 'below'}; not analyzed: {INVIAVEIS[smell.lower()]}"
        else:
            sit = "ok" if t >= args.minimo else f"below {args.minimo}"
        print(f"{smell:30s} {t:18d}   {sit}")

    faltando = [a for a in alvos if total(a) < args.minimo]
    print()
    if faltando:
        print(f">>> STOPPING RULE NOT MET. Missing: " +
              "; ".join(f"{a} ({args.minimo - total(a)} files)" for a in faltando))
        print("    Add the next batch of projects and run again.")
    else:
        print(f">>> STOPPING RULE MET: every target smell affects >= {args.minimo} files.")
        print("    Close the sample here, before running SZZ.")

    # DPy errors
    ne = sum(len(v) for v in erros.values())
    print(f"\nProduction files with a DPy module error: {ne} of {N} "
          f"({100 * ne / max(N, 1):.1f}%); their design smells are unreliable")

    # share of smelly files per cut off (RQ1 label)
    print("\nRQ1: % of smelly files per detection cut-off (the 2 excluded smells left out):")
    print(f"{'project':34s}" + "".join(f"{'>' + str(c):>7s}" for c in CORTES_QP1))
    for p in projetos + ["AGREGADO"]:
        if p == "AGREGADO":
            n = N; cont = collections.Counter()
            for q in projetos: cont.update(deteccoes[q])
        else:
            n = n_prod[p]; cont = deteccoes[p]
        print(f"{p[:33]:34s}" + "".join(
            f"{100 * sum(1 for v in cont.values() if v > c) / max(n, 1):6.0f}%" for c in CORTES_QP1))

    with open(args.saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["repo", "n_producao", "erros_modulo"] + DESIGN + IMPL)
        for p in projetos:
            w.writerow([p, n_prod[p], len(erros[p])] +
                       [len(por_proj[p].get(s, ())) for s in DESIGN + IMPL])
    print(f"\nPer-project table written to {args.saida}")


if __name__ == "__main__":
    main()
