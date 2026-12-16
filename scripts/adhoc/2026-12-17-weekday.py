"""条件別の傾向:曜日別(月〜日)の1コース1着率・決まり手・3連単配当・万舟率。
直近1年(boat_stats.py と同じ期間)。祝日は区別せず、その日の曜日に含める。
曜日ごとにレース種別の構成が違うため、種別をそろえた比較も出す。"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
print("直近1年", since, "〜", last)
WD = "月火水木金土日"
cur = [r for r in races if since <= r["date"] <= last]
key = lambda r: (r["date"], r["jcd"], r["rno"])
c1 = {}
for e in entries:
    if e["date"] >= since and e["course"] == "1":
        c1[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"
wd = lambda r: WD[date.fromisoformat(r["date"]).weekday()]


FINAL = {"優勝戦", "GP優勝戦", "S戦優勝戦", "MD優勝戦", "団体・優勝戦"}


def kind(t):
    """2026-11-12-race-type.py と同じ分類"""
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
    days = len({(r["date"], r["jcd"]) for r in rr})
    return dict(races=len(rr), venue_days=days, c1n=len(w), c1=pct(sum(w), len(w)),
                tri_n=len(tri), tri_med=statistics.median(tri) if tri else None,
                manshu=pct(sum(x >= 10000 for x in tri), len(tri)),
                nige=pct(km["逃げ"], nk), wind5=pct(sum(int(r["wind_m"] or 0) >= 5 for r in rr), len(rr)))

print("\n[全体]", agg(cur))
g = defaultdict(list)
for r in cur: g[wd(r)].append(r)
print("\n[曜日別] 全レース")
for d in WD: print(d, agg(g[d]))
print("\n[平日/土日]")
print("平日", agg([r for r in cur if wd(r) in "月火水木金"]))
print("土日", agg([r for r in cur if wd(r) in "土日"]))
print("\n[曜日別] レース種別の構成(%)")
for d in WD:
    k = Counter(kind(r["race_type"]) for r in g[d]); n = len(g[d])
    print(d, {x: pct(k[x], n) for x in ["予選", "一般", "準優勝戦", "優勝戦", "ドリーム戦", "その他"]}, "優勝戦数", k["優勝戦"])
print("\n[曜日別] 種別そろえ 1コース1着率")
for d in WD:
    out = {}
    for x in ["予選", "一般", "準優勝戦", "優勝戦"]:
        a = agg([r for r in g[d] if kind(r["race_type"]) == x]); out[x] = (a["c1"], a["c1n"], a["manshu"])
    print(d, out)
print("\n[曜日別] 開催日目の構成(%)")
for d in WD:
    rr = g[d]
    k = Counter(r["day"] for r in rr); n = len(rr)
    print(d, {x: pct(k[x], n) for x in sorted(k)})
print("\n[曜日別] 場別レース数 上位3")
for d in WD:
    print(d, len({r["jcd"] for r in g[d]}), "場", Counter(r["venue"] for r in g[d]).most_common(3))

print("\n[曜日別] 場の構成から見込まれる1コース1着率(各場の年間1着率をその曜日のレース数で加重平均)と実績の差")
vw = defaultdict(list)
for r in cur:
    if key(r) in c1: vw[r["jcd"]].append(c1[key(r)])
vrate = {j: sum(v) / len(v) for j, v in vw.items()}
for d in WD:
    rr = [r for r in g[d] if key(r) in c1]
    exp = round(100 * sum(vrate[r["jcd"]] for r in rr) / len(rr), 1)
    act = round(100 * sum(c1[key(r)] for r in rr) / len(rr), 1)
    print(d, "見込み", exp, "実績", act, "差(四捨五入後の値で計算)", round(act - exp, 1))

# 前年同期間でも同じ並びか(1コース1着率・万舟率)
ps = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
pl = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
print("\n[前年同期間]", ps, "〜", pl)
pc1 = {}
for e in entries:
    if ps <= e["date"] <= pl and e["course"] == "1":
        pc1[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"
prv = [r for r in races if ps <= r["date"] <= pl]
pg = defaultdict(list)
for r in prv: pg[wd(r)].append(r)
for d in WD:
    w = [pc1[key(r)] for r in pg[d] if key(r) in pc1]
    tri = [int(r["tri_pay"]) for r in pg[d] if r["tri_pay"]]
    print(d, "races", len(pg[d]), "c1", pct(sum(w), len(w)), "n", len(w), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
