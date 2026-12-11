# Apply criteria (f), (b), (c), the tutorial filter, the package check and the cap of 1,000 files, and print the funnel.
# Run as python funil_filtros.py busca.jsonl medidas.jsonl [out_dir]. It writes out_dir/funil.json.
import json, re, csv, sys
B = {json.loads(l)["full_name"]: json.loads(l) for l in open(sys.argv[1])}
M = {json.loads(l)["repo"]: json.loads(l) for l in open(sys.argv[2])}
W = sys.argv[3] if len(sys.argv) > 3 else "."
EDU = re.compile(r"\b(tutorials?|courses?|homework|cheat ?sheets?|interview|curriculum|leetcode|exercises|lecture notes)\b|^awesome", re.I)
funil = [("search: Python, >=1000 stars, not a fork, not archived, created by T, pushed after T", len(B))]
vivos = []
motivo = {}
for n, b in B.items():
    m = M.get(n, {})
    txt = n.split("/")[1].replace("-", " ").replace("_", " ") + " | " + (b.get("description") or "")
    if "erro" in m or not m: motivo[n] = "no history at T"; continue
    if m["commits_24m_antes_T"] < 1: motivo[n] = "(f) inactive in the 24 months before T"; continue
    if m["commits_ate_T"] < 500: motivo[n] = "(b) < 500 commits up to T"; continue
    if m["autores_ate_T"] < 5: motivo[n] = "(c) < 5 authors up to T"; continue
    if b.get("is_template") or EDU.search(txt): motivo[n] = "tutorial/template (terms)"; continue
    if not m["pacotes"] or m["py_producao_em_T"] == 0: motivo[n] = "no detectable Python package"; continue
    if m["py_producao_em_T"] > 1000: motivo[n] = "above the cap (1,000 files)"; continue
    vivos.append(n)
from collections import Counter
c = Counter(motivo.values())
for k in ["no history at T", "(f) inactive in the 24 months before T", "(b) < 500 commits up to T", "(c) < 5 authors up to T",
          "tutorial/template (terms)", "no detectable Python package", "above the cap (1,000 files)"]:
    print(f"{k:45s} -{c[k]}")
print("remaining", len(vivos))
s = sorted((M[n]["py_producao_em_T"] for n in vivos), reverse=True)
for k in [50, 100, 200, 300, 400, 600, 800]: print(k, s[k] if k < len(s) else None)
json.dump({"vivos": vivos, "motivo": motivo}, open(f"{W}/funil.json", "w"))
