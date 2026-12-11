#!/usr/bin/env python3
r"""
Build the analysis dataset, with one row per production .py file alive at T.

    python consolidar_dataset.py [data_dir]      (default ../data)

Inputs in data_dir are szz/*_arquivos.csv (universe, buggy, LOC, churn), szz/szz_resumo_projetos.csv,
dpy/raw/<project>/ (DPy CSVs and log), sample/manifesto_amostra_final.csv and sample/amostra_final.csv.
The output is data_dir/dataset_arquivos.csv. A NoneType error leaves the design smells empty, and a
syntax error leaves all smells empty. See docs/analysis_plan.md, section 1.
"""
import csv, glob, os, re, sys, collections

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from contar_smells import relativo, DESIGN, IMPL

EXCLUIDOS = {"Hub-like modularization", "Broken hierarchy"}       # not analyzed
ANALISADOS = [s for s in DESIGN + IMPL if s not in EXCLUIDOS]     # 17
CORTES = [0, 5, 10, 20]
POUCAS_CORRECOES = 10

# Correction of the production filter, made before any analysis of smells and bugs. Files that
# preparar_repos.py missed stay in the dataset with incluido = 0.
CORRECAO_RECORTE = [
    # (reason, regex on the relative path)
    ("teste_nome_plural", re.compile(r"(^|/)(tests_[^/]*|[^/]*_tests)\.py$")),
    ("benchmark_no_pacote", re.compile(r"(^|/)(benchmarks?)/")),
    ("dados_de_teste", re.compile(r"(^|/)(test-data|testdata)/")),
]
# Matches of the rules above that are shipped production code
EXCECOES_CORRECAO = {
    "slither/utils/tests_pattern.py",            # used by slither detectors
    "flexget/plugins/cli/perf_tests.py",         # Flexget CLI command
    "pylint/testutils/reporter_for_tests.py",    # public pylint.testutils
    "pylint/testutils/functional/find_functional_tests.py",
    "PyInstaller/utils/run_tests.py",            # public PyInstaller.utils
    "dojo/benchmark/__init__.py",                # a DefectDojo feature
}


def correcao_recorte(arquivo):
    if arquivo in EXCECOES_CORRECAO or arquivo.startswith("dojo/benchmark/"):
        return ""
    for motivo, rx in CORRECAO_RECORTE:
        if rx.search(arquivo):
            return motivo
    return ""


def col(smell):
    return re.sub(r"[^a-z0-9]+", "_", smell.lower()).strip("_")


def ler(caminho, enc="utf-8"):
    with open(caminho, encoding=enc, errors="replace", newline="") as f:
        return list(csv.DictReader(f))


def tipo_erro(msg):
    if "NoneType" in msg:
        return "nonetype"
    if "<unknown>" in msg:
        return "sintaxe"
    if "charmap" in msg:
        return "charmap"
    if "recursion" in msg.lower():
        return "recursao"
    return "outro"


def main():
    os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "..", "data"))
    manifesto = {r["repo"]: r for r in ler(os.path.join("sample", "manifesto_amostra_final.csv"), "utf-8-sig")}
    amostra = {r["repo"]: r for r in ler(os.path.join("sample", "amostra_final.csv"), "utf-8-sig")}
    resumo = {r["repo"]: r for r in ler(os.path.join("szz", "szz_resumo_projetos.csv"))}
    assert set(manifesto) == set(amostra) == set(resumo) and len(manifesto) == 76, "project lists differ"

    linhas, conferencia, problemas = [], {}, []
    for repo in sorted(manifesto, key=str.lower):
        m = manifesto[repo]; pasta = repo.replace("/", "_")
        universo = ler(os.path.join("szz", pasta + "_arquivos.csv"))
        chaves = {r["arquivo"] for r in universo}
        dpy = os.path.join("dpy", "raw", pasta)

        # Raw detections per file and smell.
        cont = collections.defaultdict(collections.Counter)
        nao_mapeadas = 0
        for tipo in ("design", "implementation"):
            arqs = glob.glob(os.path.join(dpy, f"*_{tipo}_smells.csv"))
            assert len(arqs) == 1, f"{repo}: expected 1 {tipo} CSV, found {len(arqs)}"
            for l in ler(arqs[0]):
                rel = relativo(l.get("File", ""), m["caminho"], pasta)
                if rel is None:
                    nao_mapeadas += 1
                    continue
                if rel in chaves:
                    cont[rel][l["Smell"].strip()] += 1
        if nao_mapeadas:
            problemas.append(f"{repo}: {nao_mapeadas} DPy rows with an unmapped path")

        # Module errors from the last DPy log.
        erro = {}
        logs = sorted(glob.glob(os.path.join(dpy, "log_*.log")))
        assert logs, f"{repo}: no DPy log"
        with open(logs[-1], encoding="utf-8", errors="replace") as f:
            for linha in f:
                mm = re.search(r"Error processing file (.+?\.py): (.*)", linha)
                if mm:
                    rel = relativo(mm.group(1), m["caminho"], pasta)
                    if rel in chaves:
                        erro[rel] = tipo_erro(mm.group(2))

        # For the check against contagem_smells_final.csv.
        conferencia[repo] = {s: sum(1 for a in cont if cont[a][s] > 0) for s in DESIGN + IMPL}
        conferencia[repo]["_erros"] = len(erro)

        n_fix = int(resumo[repo]["fix_commits"])
        for r in sorted(universo, key=lambda x: x["arquivo"]):
            a = r["arquivo"]; c = cont.get(a, collections.Counter())
            e = erro.get(a, "nenhum")
            loc = int(r["loc_T"]); nint = int(r["n_introdutores"])
            o = {
                "repo": repo, "dominio": amostra[repo]["dominio"], "origem": amostra[repo]["origem"],
                "amostra_funil": int(amostra[repo]["origem"] not in ("original", "v2-1", "v2-2", "v2-3")),
                "poucas_correcoes": int(n_fix < POUCAS_CORRECOES),
                "arquivo": a, "loc_T": loc, "churn_24m_antes_T": int(r["churn_24m_antes_T"]),
                "n_fix_commits": int(r["n_fix_commits"]), "n_introdutores": nint,
                "n_introdutores_ate_T": int(r["n_introdutores_ate_T"]),
                "buggy": int(r["buggy"]), "buggy_ate_T": int(int(r["n_introdutores_ate_T"]) > 0),
                "densidade_kloc": round(nint / (loc / 1000), 6) if loc > 0 else "",
                "dpy_erro": e,
                "fora_recorte": correcao_recorte(a),
                "incluido": int(loc > 0 and e != "sintaxe" and not correcao_recorte(a)),
            }
            design_ausente = e in ("nonetype", "sintaxe", "charmap", "recursao", "outro")
            impl_ausente = e in ("sintaxe", "charmap", "recursao", "outro")
            for s in DESIGN + IMPL:
                aus = design_ausente if s in DESIGN else impl_ausente
                o["n_" + col(s)] = "" if aus else c[s]
            if design_ausente or impl_ausente:
                o["n_det"] = ""
                for k in CORTES: o[f"smelly_gt{k}"] = ""
            else:
                n_det = sum(c[s] for s in ANALISADOS)
                o["n_det"] = n_det
                for k in CORTES: o[f"smelly_gt{k}"] = int(n_det > k)
            for s in ANALISADOS:
                v = o["n_" + col(s)]
                o["s_" + col(s)] = "" if v == "" else int(v > 0)
            linhas.append(o)

    with open("dataset_arquivos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]))
        w.writeheader(); w.writerows(linhas)

    # ========== checks ==========
    print(f"Rows: {len(linhas)}   projects: {len({l['repo'] for l in linhas})}")
    print(f"buggy: {sum(l['buggy'] for l in linhas)}   buggy_ate_T: {sum(l['buggy_ate_T'] for l in linhas)}")
    print("dpy_erro:", dict(collections.Counter(l["dpy_erro"] for l in linhas)))
    print(f"LOC = 0: {sum(1 for l in linhas if l['loc_T'] == 0)}   included: {sum(l['incluido'] for l in linhas)}")
    print("production-filter correction:", dict(collections.Counter(l["fora_recorte"] for l in linhas if l["fora_recorte"])),
          "per project:", dict(collections.Counter(l["repo"] for l in linhas if l["fora_recorte"])))
    ref = {r["repo"]: r for r in ler(os.path.join("dpy", "contagem_smells_final.csv"))}
    dif = []
    for repo, d in conferencia.items():
        if int(ref[repo]["erros_modulo"]) != d["_erros"]:
            dif.append(f"{repo} errors: dataset {d['_erros']} vs counts {ref[repo]['erros_modulo']}")
        for s in DESIGN + IMPL:
            if int(ref[repo][s]) != d[s]:
                dif.append(f"{repo} {s}: dataset {d[s]} vs counts {ref[repo][s]}")
    print("Check against contagem_smells_final.csv:", "OK, identical" if not dif else f"{len(dif)} differences")
    for x in dif[:30]: print("   ", x)
    for p in problemas: print("  !!", p)


if __name__ == "__main__":
    main()
