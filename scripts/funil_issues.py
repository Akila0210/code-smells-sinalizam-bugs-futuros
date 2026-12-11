# Criterion (d), the number of closed GitHub issues created up to T. Resumable.
# Run as python funil_issues.py repos.txt. It writes issues.jsonl.
import json, os, sys, time, urllib.request, urllib.parse
lst = [l.strip() for l in open(sys.argv[1]) if l.strip()]
out = "issues.jsonl"; feitos = {l.split("\"")[3] for l in open(out) if l.startswith("{")} if os.path.exists(out) else set()
fim = time.time() + 165
for r in lst:
    if r in feitos: continue
    if time.time() > fim: break
    q = f"repo:{r} type:issue state:closed created:<=2024-09-16"
    url = "https://api.github.com/search/issues?" + urllib.parse.urlencode({"q": q, "per_page": 1})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "smells-bugs-funnel"}), timeout=30) as resp:
            rem = int(resp.headers.get("X-RateLimit-Remaining", "1")); reset = int(resp.headers.get("X-RateLimit-Reset", "0"))
            n = json.load(resp)["total_count"]
    except urllib.error.HTTPError as e:
        if e.code == 403:
            time.sleep(max(0, int(e.headers.get("X-RateLimit-Reset", time.time() + 60)) - time.time()) + 1); continue
        n = f"error {e.code}"; rem = 1; reset = 0
    except Exception:
        time.sleep(5); continue
    open(out, "a").write(json.dumps({"repo": r, "issues_fechadas_ate_T": n}) + "\n")
    time.sleep(max(0, reset - time.time()) + 1 if rem == 0 else 6.2)
print(sum(1 for _ in open(out)) if os.path.exists(out) else 0, "of", len(lst), "projects counted. Run again until all are counted.")
