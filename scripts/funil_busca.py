# Funnel stage 1. GitHub search, split by star ranges because the API returns at most 1,000 per query. Resumable.
# Run as python funil_busca.py [seconds_budget] [out_dir]. It writes out_dir/busca.jsonl.
# The API is used without authentication, so rate limits are handled with sleeps.
import json, os, sys, time, urllib.request, urllib.parse
BASE = "language:Python fork:false archived:false created:<=2024-09-16 pushed:>=2024-09-17"
D = sys.argv[2] if len(sys.argv) > 2 else "funnel"; os.makedirs(D, exist_ok=True); estado = os.path.join(D, "estado.json"); saida = os.path.join(D, "busca.jsonl")
st = json.load(open(estado)) if os.path.exists(estado) else {"fila": [[1000, 1000000]], "feitas": [], "paginas": {}}
fim = time.time() + float(sys.argv[1] if len(sys.argv) > 1 else 160)
def get(q, page, per=100):
    url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
        {"q": q, "sort": "stars", "order": "desc", "per_page": per, "page": page})
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "smells-bugs-funnel"})
    with urllib.request.urlopen(req, timeout=30) as r:
        rem = int(r.headers.get("X-RateLimit-Remaining", "1")); reset = int(r.headers.get("X-RateLimit-Reset", "0"))
        d = json.load(r)
    if rem == 0: time.sleep(max(0, reset - time.time()) + 1)
    else: time.sleep(6.5)
    return d
while st["fila"] and time.time() < fim:
    lo, hi = st["fila"][0]; q = f"{BASE} stars:{lo}..{hi}"; key = f"{lo}..{hi}"
    if key not in st["paginas"]:
        d = get(q, 1, 1); tot = d["total_count"]
        if tot > 1000 and hi > lo:
            m = (lo + hi) // 2 if hi < 1000000 else lo * 2
            st["fila"] = [[lo, m], [m + 1, hi]] + st["fila"][1:]
            json.dump(st, open(estado, "w")); continue
        st["paginas"][key] = {"total": tot, "prox": 1}
    p = st["paginas"][key]
    while p["prox"] <= min(10, (p["total"] + 99) // 100) and time.time() < fim:
        d = get(q, p["prox"])
        with open(saida, "a") as f:
            for it in d["items"]:
                f.write(json.dumps({k: it.get(k) for k in ["full_name","stargazers_count","description","topics","created_at","pushed_at","size","fork","archived","language","default_branch","open_issues_count","homepage","is_template"]}) + "\n")
        p["prox"] += 1; json.dump(st, open(estado, "w"))
    if p["prox"] > min(10, (p["total"] + 99) // 100):
        st["feitas"].append([lo, hi, p["total"]]); st["fila"].pop(0); json.dump(st, open(estado, "w"))
print("queue:", st["fila"][:5], "done:", len(st["feitas"]), "rows:", sum(1 for _ in open(saida)) if os.path.exists(saida) else 0)
