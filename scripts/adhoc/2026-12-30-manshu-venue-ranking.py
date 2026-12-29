"""全国ランキング:万舟率(3連単の払戻金が1万円以上のレースの割合)の場別ランキング。
直近1年(boat_stats.py と同じ期間)、前年同期間、前回の配当ランキング記事(2026-11-11)の期間を比較。
あわせて、場別の10万円以上の件数、レース番号帯別(1〜4R/5〜8R/9〜12R)の万舟率、1コース1着率との相関を出す。"""
import os, sys, statistics
from collections import defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct
from boat_parse import JCD

races = load("races")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
prev_since = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
prev_last = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
art_since, art_last = "2025-11-11", "2026-11-10"
print("直近1年", since, "〜", last, "/ 前年", prev_since, "〜", prev_last, "/ 前回記事期間", art_since, "〜", art_last)


def pays(sub):
    return [int(float(r["tri_pay"])) for r in sub if r["tri_pay"]]


def agg(sub):
    p = pays(sub)
    m = sum(x >= 10000 for x in p)
    return dict(n=len(p), man_n=m, man=pct(m, len(p)), man_raw=m / len(p) if p else 0,
                over100k=sum(x >= 100000 for x in p), over50k=sum(x >= 50000 for x in p))


def period(lo, hi):
    by = defaultdict(list)
    for r in races:
        if lo <= r["date"] <= hi:
            by[r["jcd"]].append(r)
    res = {j: agg(v) for j, v in by.items()}
    rank = {j: i + 1 for i, j in enumerate(sorted(res, key=lambda j: -res[j]["man_raw"]))}
    return by, res, rank, agg([r for v in by.values() for r in v])


cby, cur, crank, cnat = period(since, last)
_, prv, prank, pnat = period(prev_since, prev_last)
_, art, arank, anat = period(art_since, art_last)
print("全国 直近", cnat)
print("全国 前年", pnat)
print("全国 前回記事期間", anat)

# 1コース1着率(直近1年):boat_stats.py が出力する summary.json の値を使う
import json
with open(os.path.join(os.path.dirname(__file__), "..", "..", "data/boat/summary.json"), encoding="utf-8") as f:
    summ = json.load(f)
c1w = {j: v["year"]["courses"][0]["win"] for j, v in summ["venues"].items()}

print("順位 場 jcd | 万舟率 万舟件数/分母 | 前年 万舟率(順位) 差 | 前回記事期間 万舟率(順位) | 5万以上 10万以上 | 1コース1着率")
for j in sorted(cur, key=lambda j: crank[j]):
    c, p, a = cur[j], prv[j], art[j]
    print(f"{crank[j]:>2} {JCD[j]} {j} | {c['man']} {c['man_n']}/{c['n']} | {p['man']}({prank[j]}) "
          f"{round(c['man']-p['man'],1):+.1f} n={p['n']} | {a['man']}({arank[j]}) | {c['over50k']} {c['over100k']} | {c1w[j]}")

diffs = sorted((round(cur[j]["man"] - prv[j]["man"], 1), JCD[j]) for j in cur)
print("前年差 昇順", diffs)
print("上昇", sum(d > 0 for d, _ in diffs), "下降", sum(d < 0 for d, _ in diffs), "同", sum(d == 0 for d, _ in diffs))
ms = [cur[j]["man"] for j in cur]
print("最大-最小", max(ms), min(ms), round(max(ms) - min(ms), 1))
rankmove = sorted(((prank[j] - crank[j]), JCD[j], prank[j], crank[j]) for j in cur)
print("順位変動(前年→直近, +は上昇)", rankmove)

# 相関
js = sorted(cur)
x = [c1w[j] for j in js]; y = [cur[j]["man"] for j in js]
print("1コース1着率と万舟率の相関係数", round(statistics.correlation(x, y), 2))

# レース番号帯別(全国・直近1年)
band = defaultdict(list)
for v in cby.values():
    for r in v:
        n = int(r["rno"])
        band["1〜4R" if n <= 4 else "5〜8R" if n <= 8 else "9〜12R"].append(r)
for k in ("1〜4R", "5〜8R", "9〜12R"):
    a = agg(band[k]); print("全国", k, a["man"], a["man_n"], "/", a["n"])

# 直近1年の最高配当トップ5
top = sorted(((int(float(r["tri_pay"])), r["date"], JCD[r["jcd"]], r["rno"], r["tri_combo"], r["tri_pop"])
              for v in cby.values() for r in v if r["tri_pay"]), reverse=True)[:5]
print("最高配当トップ5", top)
