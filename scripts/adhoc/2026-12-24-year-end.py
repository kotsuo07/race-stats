"""条件別の傾向:年末年始(12月24日〜1月5日)の1コース1着率・万舟率・3連単配当。
対象は2024-12-24〜2025-01-05 と 2025-12-24〜2026-01-05 の2回(データは2024-01-01から。
2024年の1月1〜5日は前年末とつながらないため参考として別に出す)。
比較対象は同じ冬(12〜2月)のそれ以外の日と、全期間。"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
print("データ期間", min(r["date"] for r in races), "〜", max(r["date"] for r in races))
key = lambda r: (r["date"], r["jcd"], r["rno"])
c1, c1st = {}, {}
for e in entries:
    if e["course"] == "1":
        c1[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"

FINAL = {"優勝戦", "GP優勝戦", "S戦優勝戦", "MD優勝戦", "団体・優勝戦"}
def kind(t):
    base = t.replace("☆", "").replace("進入固定", "")
    if base in FINAL: return "優勝戦"
    if "準優勝戦" in base or "準優戦" in base: return "準優勝戦"
    if "ドリーム" in base: return "ドリーム戦"
    if "予選" in base: return "予選"
    if "一般" in base: return "一般"
    return "その他"

def agg(rr):
    w = [c1[key(r)] for r in rr if key(r) in c1]
    tri = [int(r["tri_pay"]) for r in rr if r["tri_pay"]]
    km = Counter(r["kimarite"] for r in rr if r["kimarite"])
    nk = sum(km.values())
    return dict(races=len(rr), venue_days=len({(r["date"], r["jcd"]) for r in rr}),
                c1n=len(w), c1=pct(sum(w), len(w)),
                tri_n=len(tri), tri_med=statistics.median(tri) if tri else None,
                manshu=pct(sum(x >= 10000 for x in tri), len(tri)),
                nige=pct(km["逃げ"], nk),
                wind5=pct(sum(int(r["wind_m"] or 0) >= 5 for r in rr), len(rr)))

W = {"2024-25年末年始": ("2024-12-24", "2025-01-05"),
     "2025-26年末年始": ("2025-12-24", "2026-01-05"),
     "参考:2024年1/1〜1/5": ("2024-01-01", "2024-01-05")}
def in_ye(d):  # 年末年始(2回分)
    return any(a <= d <= b for n, (a, b) in W.items() if not n.startswith("参考"))
def winter(d): return d[5:7] in ("12", "01", "02")
groups = {n: [r for r in races if a <= r["date"] <= b] for n, (a, b) in W.items()}
ye = [r for r in races if in_ye(r["date"])]
groups["年末年始 計"] = ye
# 冬の他の日:年末年始2回と、それとつながる冬季(2024-12〜2025-02, 2025-12〜2026-02)の残り
WINTERS = {"2024-25冬": ("2024-12-01", "2025-02-28"), "2025-26冬": ("2025-12-01", "2026-02-28")}
def in_w(d): return any(a <= d <= b for a, b in WINTERS.values())
wo = [r for r in races if in_w(r["date"]) and not in_ye(r["date"])]
groups["同じ冬の他の日"] = wo
groups["全期間"] = races
for n, rr in groups.items(): print(n, agg(rr))
print("\n[冬ごと] 年末年始 vs 同じ冬の他の日")
for wn, (a, b) in WINTERS.items():
    y = [r for r in ye if a <= r["date"] <= b]; o = [r for r in wo if a <= r["date"] <= b]
    print(wn, "年末年始", agg(y)["c1"], len(y), "他の日", agg(o)["c1"], len(o), "他の日の期間", min(r["date"] for r in o), max(r["date"] for r in o))
import math
p1 = agg(ye)["c1"] / 100; p2 = agg(wo)["c1"] / 100
se = math.sqrt(p1 * (1 - p1) / len(ye) + p2 * (1 - p2) / len(wo))
print("差の標準誤差(ポイント)", round(se * 100, 2), "差/SE", round((p2 - p1) / se, 1))

print("\n[日付別] 年末年始2回の合算(月日ごと)")
md = defaultdict(list)
for r in ye: md[r["date"][5:]].append(r)
order = sorted(md, key=lambda x: (x[:2] != "12", x))
for m in order:
    a = agg(md[m]); print(m, a["races"], "場", len({r['jcd'] for r in md[m]}), "c1", a["c1"], "万舟", a["manshu"], "中央値", a["tri_med"])

print("\n[期間区分] 年内(12/24〜12/31) と 年明け(1/1〜1/5)")
print("年内", agg([r for r in ye if r["date"][5:7] == "12"]))
print("年明け", agg([r for r in ye if r["date"][5:7] == "01"]))

print("\n[種別構成%]")
for n in ["年末年始 計", "同じ冬の他の日"]:
    k = Counter(kind(r["race_type"]) for r in groups[n]); t = len(groups[n])
    print(n, {x: (pct(k[x], t), k[x]) for x in ["予選", "一般", "準優勝戦", "優勝戦", "ドリーム戦", "その他"]})
print("\n[種別そろえ 1コース1着率 (c1, n, 万舟)]")
for n in ["年末年始 計", "同じ冬の他の日"]:
    out = {}
    for x in ["予選", "一般", "準優勝戦", "優勝戦"]:
        a = agg([r for r in groups[n] if kind(r["race_type"]) == x]); out[x] = (a["c1"], a["c1n"], a["manshu"])
    print(n, out)

print("\n[年末年始 開催場] レース数")
print(len({r['jcd'] for r in ye}), "場", Counter(r["venue"] for r in ye).most_common())

print("\n[場の構成で見込む1コース1着率] 各場の『同じ冬の他の日』の1着率を年末年始のレース数で加重")
vw = defaultdict(list)
for r in wo:
    if key(r) in c1: vw[r["jcd"]].append(c1[key(r)])
vr = {j: sum(v) / len(v) for j, v in vw.items()}
yy = [r for r in ye if key(r) in c1 and r["jcd"] in vr]
exp = sum(vr[r["jcd"]] for r in yy) / len(yy)
act = sum(c1[key(r)] for r in yy) / len(yy)
print("見込み", round(exp * 100, 1), "実績", round(act * 100, 1), "n", len(yy))

print("\n[場別] 年末年始(2回計)の1コース1着率 vs 同じ冬の他の日 (c1n>=100のみ)")
vy = defaultdict(list)
vname = {}
for r in ye:
    vname[r["jcd"]] = r["venue"]
    if key(r) in c1: vy[r["jcd"]].append(c1[key(r)])
rows = []
for j, v in vy.items():
    if len(v) >= 100 and j in vw:
        rows.append((vname[j], len(v), pct(sum(v), len(v)), len(vw[j]), pct(sum(vw[j]), len(vw[j]))))
for x in sorted(rows, key=lambda x: x[2] - x[4]): print(x, "差", round(x[2] - x[4], 1))

print("\n[1/1・1/2 と 12/31] 種別・開催日目の構成")
for m in ["12-31", "01-01", "01-02"]:
    rr = md[m]; t = len(rr)
    k = Counter(kind(r["race_type"]) for r in rr); d = Counter(r["day"] for r in rr)
    print(m, {x: pct(k[x], t) for x in ["予選", "一般", "準優勝戦", "優勝戦", "ドリーム戦", "その他"]}, "開催日目", {x: pct(d[x], t) for x in sorted(d)})
    print("  風5m以上", agg(rr)["wind5"])
print("\n[年末年始 3連単高配当 上位5]")
for r in sorted([r for r in ye if r["tri_pay"]], key=lambda r: -int(r["tri_pay"]))[:5]:
    print(r["date"], r["venue"], r["rno"], r["race_type"], r["tri_combo"], r["tri_pay"], r["tri_pop"])
