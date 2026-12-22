"""全国ランキング:1コース1着率の場別ランキング(全24場)と前年からの変化。
直近1年(boat_stats.py と同じ期間)、前年同期間、前回ランキング記事(2026-11-04)の期間を比較。
1コースの2連対率・3連対率、半期別(直近半年/その前の半年)の1着率も出す。"""
import os, sys
from collections import defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct
from boat_parse import JCD

entries = load("entries")
races = load("races")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
prev_since = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
prev_last = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
half = (date.fromisoformat(last) - timedelta(days=181)).isoformat()  # 直近半年の開始
art_since, art_last = "2025-11-04", "2026-11-03"
print("直近1年", since, "〜", last, "/ 前年", prev_since, "〜", prev_last,
      "/ 前回記事期間", art_since, "〜", art_last, "/ 直近半年", half, "〜", last)

c1 = [e for e in entries if e["course"] == "1"]


def stat(ee):
    n = len(ee)
    fin = [e["finish"] for e in ee]
    w = sum(f == "1" for f in fin)
    t2 = sum(f in ("1", "2") for f in fin)
    t3 = sum(f in ("1", "2", "3") for f in fin)
    return dict(n=n, win=pct(w, n), top2=pct(t2, n), top3=pct(t3, n), w=w)


def period(lo, hi):
    by = defaultdict(list)
    for e in c1:
        if lo <= e["date"] <= hi:
            by[e["jcd"]].append(e)
    allp = [e for v in by.values() for e in v]
    res = {j: stat(v) for j, v in by.items()}
    rank = {j: i + 1 for i, j in enumerate(sorted(res, key=lambda j: -res[j]["w"] / res[j]["n"]))}  # 表示は小数1桁、順位は丸める前の値で
    return res, rank, stat(allp)


cur, cur_rank, cur_nat = period(since, last)
prv, prv_rank, prv_nat = period(prev_since, prev_last)
art, art_rank, art_nat = period(art_since, art_last)
h2, _, h2_nat = period(half, last)
h1, _, h1_nat = period(since, (date.fromisoformat(half) - timedelta(days=1)).isoformat())
print("前半半年", since, "〜", (date.fromisoformat(half) - timedelta(days=1)).isoformat())
print("全国 直近1年", cur_nat, "\n全国 前年", prv_nat, "\n全国 前回記事", art_nat,
      "\n全国 前半半年", h1_nat, "\n全国 直近半年", h2_nat)
print("順位 場 jcd | 1着率 2連対 3連対 n | 前年1着率(順位) 前年差 | 前回記事1着率(順位) | 前半半年 直近半年 半年差")
for j in sorted(cur, key=lambda j: cur_rank[j]):
    c, p, a = cur[j], prv[j], art[j]
    d = round(c["win"] - p["win"], 1)
    print(f"{cur_rank[j]:>2} {JCD[j]} {j} | {c['win']} {c['top2']} {c['top3']} {c['n']} | "
          f"{p['win']}({prv_rank[j]}) {d:+.1f} n={p['n']} | {a['win']}({art_rank[j]}) | "
          f"{h1[j]['win']} n={h1[j]['n']} {h2[j]['win']} n={h2[j]['n']} {round(h2[j]['win']-h1[j]['win'],1):+.1f}")
diffs = sorted(((round(cur[j]["win"] - prv[j]["win"], 1), JCD[j]) for j in cur))
print("前年差 昇順", diffs)
print("上昇場数", sum(d > 0 for d, _ in diffs), "下降", sum(d < 0 for d, _ in diffs), "同", sum(d == 0 for d, _ in diffs))
ws = [cur[j]["win"] for j in cur]; wp = [prv[j]["win"] for j in prv]
print("直近 最大-最小", max(ws), min(ws), round(max(ws) - min(ws), 1), " 前年", max(wp), min(wp), round(max(wp) - min(wp), 1))
print("50%未満の場数 直近", sum(w < 50 for w in ws), "前年", sum(w < 50 for w in wp))
print("60%以上の場数 直近", sum(w >= 60 for w in ws), "前年", sum(w >= 60 for w in wp))
