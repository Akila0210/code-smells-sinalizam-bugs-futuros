# Generated code check, a header test on a random sample of 40 production files at T.
# Run as python funil_gerado.py owner/name <work_dir>. It prints one JSON line.
import sys, os, json, subprocess, shutil, random, re, urllib.request, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preparar_repos import detectar_pacotes, classificar, PADRAO_GERADO
T = "2024-09-16 23:59:59 -0300"
full, W = sys.argv[1], sys.argv[2]
d = os.path.join(W, full.replace("/", "__") + ".git")
try:
    subprocess.run(["git", "clone", "-q", "--bare", "--filter=tree:0", f"https://github.com/{full}.git", d], check=True, capture_output=True, timeout=900)
    g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, errors="replace").stdout
    sha = g("rev-list", "-1", f"--before={T}", "HEAD").strip()
    paths = [p for p in g("-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", sha).split("\n") if p]
    pk, _ = detectar_pacotes(paths)
    prod = [p for p in paths if classificar(p, pk) == "producao"]
    random.seed(7); amostra = random.sample(prod, min(40, len(prod)))
    hits = []
    for p in amostra:
        url = f"https://raw.githubusercontent.com/{full}/{sha}/" + urllib.parse.quote(p)
        try:
            req = urllib.request.Request(url, headers={"Range": "bytes=0-599"})
            txt = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
            if PADRAO_GERADO.search(txt): hits.append(p)
        except Exception as e:
            pass
    print(json.dumps({"repo": full, "n": len(prod), "amostra": len(amostra), "gerados": len(hits), "ex": hits[:3]}), flush=True)
except Exception as e:
    print(json.dumps({"repo": full, "erro": str(e)[:150]}), flush=True)
finally:
    shutil.rmtree(d, ignore_errors=True)
