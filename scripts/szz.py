#!/usr/bin/env python3
r"""
B-SZZ for one project of the sample (same logic as PyDriller 2.x get_commits_last_modified_lines).

    python szz.py --repo owner/name --dir <clone> --manifesto manifesto_amostra_final.csv --saida szz_out

The window is (T, END], where END is the last commit of the main branch up to the end of 16 September 2026 (UTC minus 3).
A fix commit is not a merge, has a subject that matches KW and not COSM, and touches a production file alive at T.
Removed lines, apart from blank lines, comments and docstring quotes, are blamed with `git blame -w` on the parent.
Paths are mapped back to their name at T through renames.
Outputs are <proj>_fix_commits.csv, <proj>_pares.csv, <proj>_arquivos.csv and <proj>_resumo.json.
"""
import argparse, csv, json, os, re, subprocess, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar_repos import classificar, _lista

FIM_DATA = "2026-09-16 23:59:59 -0300"
INICIO_CHURN = "2022-09-16 23:59:59 -0300"
KW = re.compile(r"\b(fix(e[sd]|ing)?|bugs?|bugfix(es)?|errors?|defects?|patch(e[sd]|ing)?|issues?|faults?|resolve[sd]?|resolving)\b", re.I)
COSM = re.compile(r"\b(lint(ing|er)?|ruff|black|flake8|mypy|typing|typos?|format(ting|ted)?|isort|docstrings?|changelog|whitespace|release|bump(ed|s)?)\b|^\s*revert", re.I)

def git(d, *a, ok=(0,)):
    r = subprocess.run(["git", "-C", d, "-c", "core.quotepath=off", *a], capture_output=True)
    if r.returncode not in ok:
        raise RuntimeError(f"git {' '.join(a[:3])}: {r.stderr.decode('utf-8','replace')[:300]}")
    return r.stdout.decode("utf-8", "replace")

def inutil(l):
    l = l.strip()
    return (not l) or l.startswith(("//", "#", "/*", "'''", '"""', "*"))

def mapa_renomeacoes(d, sha_t, fim, arquivos_t):
    """Map every name a file alive at T had in (T, END] on the main history to its path at T."""
    alias = {p: p for p in arquivos_t}; atual = {p: p for p in arquivos_t}
    out = git(d, "log", "--first-parent", "-m", "-M", "--name-status", "--reverse", "--format=@@%H", f"{sha_t}..{fim}")
    for l in out.splitlines():
        if not l or l.startswith("@@"): continue
        p = l.split("\t")
        st = p[0]
        if st.startswith("R") and len(p) == 3:
            a, b = p[1], p[2]
            if a in atual:
                t = atual.pop(a); atual[b] = t; alias[b] = t
        elif st == "D" and p[1] in atual:
            atual.pop(p[1])
        elif st == "A" and p[1] in alias and p[1] not in atual:
            alias.pop(p[1])  # name reused by a new file
    return alias

def diff_removidas(d, c):
    """Removed .py lines against the first parent, as a dict from (old_path, new_path) to [(old_line_no, text)]."""
    out = git(d, "diff", "-U0", "--no-color", "-M", "--no-ext-diff", f"{c}^", c, "--", "*.py")
    res = {}; cur = None; old_ln = 0; hunk = False
    for l in out.split("\n"):
        if l.startswith("diff --git"):
            cur = None; hunk = False
        elif not hunk and l.startswith("--- "):
            old = l[4:]; old = None if old == "/dev/null" else old[2:]
            cur = [old, None]
        elif not hunk and l.startswith("+++ ") and cur is not None:
            new = l[4:]; new = None if new == "/dev/null" else new[2:]
            cur[1] = new; res.setdefault((cur[0], cur[1]), [])
        elif l.startswith("@@") and cur is not None:
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+", l); old_ln = int(m.group(1)); hunk = True
        elif hunk and cur is not None and l.startswith("-"):
            res[(cur[0], cur[1])].append((old_ln, l[1:])); old_ln += 1
    return res

def renomeados_sem_alteracao(d, c):
    out = git(d, "diff", "--name-status", "-M", f"{c}^", c, "--", "*.py")
    return [l.split("\t") for l in out.splitlines() if l]

def blame(d, c, path, linhas):
    if not linhas: return {}
    linhas = sorted(set(linhas)); rng = []
    for n in linhas:
        if rng and n == rng[-1][1] + 1: rng[-1][1] = n
        else: rng.append([n, n])
    args = ["blame", "-w", "--porcelain"]
    for a, b in rng: args += ["-L", f"{a},{b}"]
    out = git(d, *args, f"{c}^", "--", path)
    res = {}
    for l in out.splitlines():
        m = re.match(r"^([0-9a-f]{40}) \d+ (\d+)", l)
        if m: res[int(m.group(2))] = m.group(1)
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True); ap.add_argument("--dir", required=True)
    ap.add_argument("--manifesto", required=True); ap.add_argument("--saida", required=True)
    a = ap.parse_args(); t0 = time.time()
    r = {x["repo"]: x for x in csv.DictReader(open(a.manifesto, encoding="utf-8-sig"))}[a.repo]
    d, sha_t = a.dir, r["sha_T"]; pk, ex = _lista(r["pacotes_detectados"]), _lista(r["excluir_extra"])
    nome = a.repo.replace("/", "_"); os.makedirs(a.saida, exist_ok=True)
    fim = git(d, "rev-list", "-1", "--first-parent", f"--before={FIM_DATA}", "HEAD").strip()
    arquivos_t = [p for p in git(d, "ls-tree", "-r", "--name-only", sha_t).splitlines() if p]
    prod_t = {p for p in arquivos_t if classificar(p, pk, ex) == "producao"}
    assert len(prod_t) == int(r["py_producao_em_T"]), (len(prod_t), r["py_producao_em_T"])
    alias = mapa_renomeacoes(d, sha_t, fim, arquivos_t)
    tdate = int(git(d, "show", "-s", "--format=%ct", sha_t).strip())
    log = git(d, "log", "--no-merges", "--format=%H%x1f%ct%x1f%at%x1f%s", f"{sha_t}..{fim}")
    fixes, pares, nfix_kw, ncosm = [], [], 0, 0
    por_arq = collections.defaultdict(lambda: {"fix": set(), "intro": set(), "intro_ate_T": set()})
    introdutores_data = {}
    for l in log.split("\n"):
        if not l: continue
        h, ct, at, s = l.split("\x1f", 3)
        if not KW.search(s): continue
        nfix_kw += 1
        if COSM.search(s): ncosm += 1; continue
        rem = diff_removidas(d, h)
        tocados = {}
        for (old, new), dels in rem.items():
            path_pai = old if old else None
            tp = alias.get(old) if old else None
            if tp is None and new: tp = alias.get(new)
            if tp in prod_t: tocados[(old, new)] = (tp, dels)
        if not tocados: continue
        intro_fix = set(); n_linhas = 0
        for (old, new), (tp, dels) in tocados.items():
            por_arq[tp]["fix"].add(h)
            if not old: continue
            uteis = [n for n, txt in dels if not inutil(txt)]
            n_linhas += len(uteis)
            try: bl = blame(d, h, old, uteis)
            except RuntimeError: continue
            for n in uteis:
                ic = bl.get(n)
                if not ic: continue
                if ic not in introdutores_data:
                    introdutores_data[ic] = int(git(d, "show", "-s", "--format=%ct", ic).strip())
                antes = introdutores_data[ic] <= tdate
                por_arq[tp]["intro"].add(ic); intro_fix.add(ic)
                if antes: por_arq[tp]["intro_ate_T"].add(ic)
                pares.append((h, ic, tp, int(antes)))
        fixes.append({"fix": h, "data": ct, "assunto": s[:200], "arquivos_producao": len(tocados),
                      "linhas_removidas_uteis": n_linhas, "introdutores": len(intro_fix), "ghost": int(not intro_fix)})
    pares = sorted(set(pares))
    # Metrics per file, LOC at T and churn in the 24 months before T.
    churn = collections.Counter(); ren_back = {p: p for p in prod_t}
    out = git(d, "log", "--no-merges", "-M", "--name-status", f"--since={INICIO_CHURN}", "--format=@@%H", sha_t)
    for l in out.splitlines():  # newest to oldest
        if not l or l.startswith("@@"): continue
        p = l.split("\t")
        if p[0].startswith("R") and len(p) == 3:
            if p[2] in ren_back: churn[ren_back[p[2]]] += 1; ren_back[p[1]] = ren_back[p[2]]
        elif p[1] in ren_back: churn[ren_back[p[1]]] += 1
    loc = {}
    lst = sorted(prod_t); entrada = "".join(f"{sha_t}:{p}\n" for p in lst).encode()
    rr = subprocess.run(["git", "-C", d, "cat-file", "--batch"], input=entrada, capture_output=True).stdout
    i = k = 0
    while i < len(rr) and k < len(lst):
        nl = rr.index(b"\n", i); cab = rr[i:nl].split()
        if len(cab) < 3 or cab[1] == b"missing": loc[lst[k]] = None; i, k = nl + 1, k + 1; continue
        tam = int(cab[2]); txt = rr[nl+1:nl+1+tam].decode("utf-8", "replace")
        loc[lst[k]] = sum(1 for x in txt.splitlines() if x.strip() and not x.strip().startswith("#"))
        i, k = nl + 1 + tam + 1, k + 1
    with open(f"{a.saida}/{nome}_fix_commits.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fixes[0].keys()) if fixes else ["fix"]); w.writeheader(); w.writerows(fixes)
    with open(f"{a.saida}/{nome}_pares.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["fix", "introdutor", "arquivo_T", "introdutor_ate_T"]); w.writerows(pares)
    with open(f"{a.saida}/{nome}_arquivos.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["repo", "arquivo", "loc_T", "churn_24m_antes_T", "n_fix_commits", "n_introdutores", "n_introdutores_ate_T", "buggy"])
        for p in sorted(prod_t):
            x = por_arq.get(p, {"fix": set(), "intro": set(), "intro_ate_T": set()})
            w.writerow([a.repo, p, loc.get(p), churn[p], len(x["fix"]), len(x["intro"]), len(x["intro_ate_T"]), int(bool(x["intro"]))])
    nb = sum(1 for p in prod_t if por_arq.get(p, {}).get("intro"))
    resumo = {"repo": a.repo, "sha_T": sha_t, "sha_fim": fim, "commits_na_janela": len([x for x in log.split("\n") if x]),
              "assunto_com_termo": nfix_kw, "excluidos_cosmeticos": ncosm, "fix_commits": len(fixes),
              "ghost": sum(f["ghost"] for f in fixes), "taxa_ghost": round(sum(f["ghost"] for f in fixes) / max(len(fixes), 1), 4),
              "pares": len(pares), "arquivos_T": len(prod_t), "buggy": nb, "pct_buggy": round(nb / max(len(prod_t), 1), 4),
              "segundos": round(time.time() - t0, 1)}
    json.dump(resumo, open(f"{a.saida}/{nome}_resumo.json", "w"), indent=1); print(json.dumps(resumo))

if __name__ == "__main__":
    main()
