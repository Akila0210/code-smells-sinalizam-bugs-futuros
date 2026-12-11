#!/usr/bin/env python3
"""Precision of the bug fix heuristic on the labeled sample of 399 fixes (Sections III D and VI of the paper).

Run from this folder.
    python analise_validacao.py amostra_399_fix_commits.csv rotulos.csv .

Inputs
  amostra_399_fix_commits.csv  random sample of fixes, stratified by project (seed 2027), whose column peso is the
                               stratum weight used for the weighted precision
  rotulos.csv                  one label per fix (fix, not_fix or undecidable), a category and a low confidence flag
Outputs (in the output folder)
  amostra_399_rotulada.csv     the sample joined with its labels
  resultados_validacao.txt     every number reported in the paper about the sample
"""
import csv, sys, re, math, random, collections, os

base, rot, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
rows = list(csv.DictReader(open(base, encoding="utf-8-sig")))
lab = {r["id"]: r for r in csv.DictReader(open(rot, encoding="utf-8"))}
assert len(lab) == len(rows) == 399

for r in rows:
    l = lab[r["id"]]
    r["rotulo"], r["categoria"] = l["rotulo"], l["categoria"]
    r["baixa_confianca"], r["verificado_web"] = l["baixa_confianca"], l["verificado_web"]
with open(os.path.join(out, "amostra_399_rotulada.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

# Stricter fix filter of sensitivity analysis S8, with the same expressions as analise_posthoc.R (applied to the subject).
bot = re.compile(r"pre-commit\.ci|\[bot\]|dependabot|renovate", re.I)
t1 = re.compile(r"^\s*(feat|refactor|docs?|chore|tests?|ci|perf|build|style)(\([^)]*\))?!?:", re.I)
t2 = re.compile(r"^\s*\[?(ENH|DOC|DOCS|MNT|MAINT|TST|BLD|PERF|STY|TYP|DEP|CI)\]?(:|\]|\s)")
forte = re.compile(r"\b(fix(e[sd]|ing)?|bugs?|bugfix(es)?)\b", re.I)
for r in rows:
    s = r["assunto"]
    r["_bot"] = bool(bot.search(s)); r["_tipo"] = bool(t1.search(s) or t2.search(s))
    r["_massa"] = int(r["arquivos_producao"]) > 10; r["_forte"] = bool(forte.search(s))
    r["_s8"] = not (r["_bot"] or r["_tipo"] or r["_massa"])
    r["_baixa"] = r["baixa_confianca"] == "1"


def wilson(k, n, z=1.96):
    """Wilson score interval for a proportion."""
    p = k / n
    c = (p + z * z / (2 * n)); d = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); e = 1 + z * z / n
    return (c - d) / e, (c + d) / e


def prec_w(rs):
    """Precision weighted by the stratum weight (undecidable fixes left out)."""
    v = [r for r in rs if r["rotulo"] != "undecidable"]
    W = sum(float(r["peso"]) for r in v)
    return sum(float(r["peso"]) for r in v if r["rotulo"] == "fix") / W


def boot(rs, reps=2000, seed=2027):
    """95% interval of the weighted precision by a bootstrap stratified by project."""
    estr = collections.defaultdict(list)
    for r in rs: estr[r["repo"]].append(r)
    g = random.Random(seed); bs = []
    for _ in range(reps):
        a = [g.choice(v) for v in estr.values() for _ in v]
        try: bs.append(prec_w(a))
        except ZeroDivisionError: pass
    bs.sort(); return bs[int(0.025 * len(bs))], bs[int(0.975 * len(bs)) - 1]


L = []
def say(*a): L.append(" ".join(str(x) for x in a))


def grupo(nome, rs):
    v = [r for r in rs if r["rotulo"] != "undecidable"]
    k = sum(r["rotulo"] == "fix" for r in v); n = len(v)
    lo, hi = wilson(k, n); pw = prec_w(rs); blo, bhi = boot(rs)
    say(f"{nome:40s} n={n:3d} fixes={k:3d}  precision={k/n:.3f} [Wilson {lo:.3f}, {hi:.3f}]  "
        f"weighted={pw:.3f} [bootstrap {blo:.3f}, {bhi:.3f}]")


c = collections.Counter(r["rotulo"] for r in rows)
say("labels:", dict(c), " low confidence:", sum(r["_baixa"] for r in rows), " projects:", len({r['repo'] for r in rows}))
say("undecidable ids:", [r["id"] for r in rows if r["rotulo"] == "undecidable"])
say("checked against the linked pull request, issue or ticket:", sum(r["verificado_web"] == "1" for r in rows))
say("")
grupo("all", rows)
grupo("kept by the S8 filter", [r for r in rows if r["_s8"]])
grupo("removed by the S8 filter", [r for r in rows if not r["_s8"]])
grupo("strong term (fix/bug) in subject", [r for r in rows if r["_forte"]])
grupo("no strong term", [r for r in rows if not r["_forte"]])
grupo("S8 + strong term", [r for r in rows if r["_s8"] and r["_forte"]])
say("")
say("S8 components in the sample: bot", sum(r["_bot"] for r in rows), " type", sum(r["_tipo"] for r in rows),
    " mass", sum(r["_massa"] for r in rows), " removed (union)", sum(not r["_s8"] for r in rows))
for nome, f in [("bot", "_bot"), ("type", "_tipo"), ("mass", "_massa")]:
    v = [r for r in rows if r[f] and r["rotulo"] != "undecidable"]
    say(f"  {nome}: n={len(v)} fixes={sum(r['rotulo'] == 'fix' for r in v)}")
say("")
v = [r for r in rows if r["rotulo"] != "undecidable"]
fp = [r for r in v if r["rotulo"] == "not_fix"]
say("false positives:", len(fp), " of which kept by S8:", sum(r["_s8"] for r in fp))
say("categories:", collections.Counter(r["categoria"] for r in fp).most_common())
say("categories among those kept by S8:", collections.Counter(r["categoria"] for r in fp if r["_s8"]).most_common())
say("")
lowv = [r for r in v if r["_baixa"]]
say("sensitivity: low-confidence labels among the decided ones =", len(lowv),
    "(fix", sum(r["rotulo"] == "fix" for r in lowv), ")")
worst = sum(r["rotulo"] == "fix" and not r["_baixa"] for r in v) / len(v)
best = sum(r["rotulo"] == "fix" or r["_baixa"] for r in v) / len(v)
say(f"  worst case (every low-confidence label becomes not_fix): {worst:.3f}")
say(f"  best case (every low-confidence label becomes fix): {best:.3f}")
say(f"  undecidable counted as not_fix: {sum(r['rotulo'] == 'fix' for r in rows) / len(rows):.3f}")
open(os.path.join(out, "resultados_validacao.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
