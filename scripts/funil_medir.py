# Funnel stage 2. Measure criteria (b), (c), (f) and the production files at T for one repo.
# Run as python funil_medir.py owner/name <work_dir>. It prints one JSON line.
import sys, os, json, subprocess, shutil, time, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar_repos import detectar_pacotes, classificar
T = "2024-09-16 23:59:59 -0300"; T24 = "2022-09-16 23:59:59 -0300"
W = sys.argv[2]
def g(d, *a, inp=None):
    r = subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, errors="replace", timeout=600, input=inp,
                       env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_NO_LAZY_FETCH": "0"})
    if r.returncode: raise RuntimeError(r.stderr[:200])
    return r.stdout
def medir(full):
    d = os.path.join(W, full.replace("/", "__") + ".git"); t0 = time.time()
    try:
        subprocess.run(["git", "clone", "-q", "--bare", "--filter=tree:0", "-c", "gc.auto=0", f"https://github.com/{full}.git", d],
                       check=True, capture_output=True, timeout=900, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        sha = g(d, "rev-list", "-1", f"--before={T}", "HEAD").strip()
        if not sha: return {"repo": full, "erro": "no commit before T"}
        r = {"repo": full, "sha_T": sha,
             "data_T": g(d, "show", "-s", "--format=%cI", sha).strip(),
             "commits_ate_T": int(g(d, "rev-list", "--count", sha)),
             "commits_24m_antes_T": int(g(d, "rev-list", "--count", f"--since={T24}", sha)),
             "commits_apos_T": int(g(d, "rev-list", "--count", f"{sha}..HEAD")),
             "autores_ate_T": len({l.strip().lower() for l in g(d, "log", "--format=%ae", sha).splitlines() if l.strip()})}
        paths = [p for p in g(d, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", sha).split("\n") if p]
        pk, desc = detectar_pacotes(paths)
        prod = [p for p in paths if classificar(p, pk) == "producao"]
        r.update({"py_total_em_T": sum(p.endswith(".py") for p in paths), "pacotes": "|".join(pk),
                  "descartados": "|".join(desc), "py_producao_em_T": len(prod), "seg": round(time.time() - t0, 1)})
        return r
    except Exception as e:
        return {"repo": full, "erro": str(e)[:200]}
    finally:
        shutil.rmtree(d, ignore_errors=True)
if __name__ == "__main__":
    print(json.dumps(medir(sys.argv[1])), flush=True)
