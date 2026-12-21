"""解説記事「選手ごとの成績の見方」用:直近1年(boat_stats.py と同じ期間)に出走した選手(racer_id で区別)の数、
1人あたりの出走回数、1着回数の分布と偏り、1日あたりの出走回数、
1コースで30回以上出走した選手の1コース1着率の分布、100走以上の選手の平均STの分布、
選手を1着率で5グループに分けたときの1コース1着率。個人名は出さない。"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rkeys = {(r["date"], r["jcd"], r["rno"]) for r in races if r["date"] >= since}
es = [e for e in entries if (e["date"], e["jcd"], e["rno"]) in rkeys and e["racer_id"]]
print("期間", since, "〜", last, "レース", len(rkeys), "出走(延べ)", len(es))

def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]

# 出走 = 実際にレースに出た(欠場Kを除く)
run = [e for e in es if not e["finish"].startswith("K")]
starts = Counter(e["racer_id"] for e in run)
wins = Counter(e["racer_id"] for e in run if e["finish"] == "1")
R = len(starts)
print(f"\n出走した選手 {R}人 / 延べ出走 {len(run)}")
sv = list(starts.values())
print("1人あたり出走回数 平均", round(statistics.mean(sv), 1), "中央値", statistics.median(sv),
      "下位25%点", q(sv, .25), "上位25%点", q(sv, .75), "最大", max(sv))
for lo, hi in [(1, 49), (50, 99), (100, 199), (200, 299), (300, 10**6)]:
    n = sum(1 for v in sv if lo <= v <= hi)
    print(f"  出走{lo}〜{hi}回: {n}人 ({pct(n, R)}%)")

print("\n=== 1着の偏り")
W = sum(wins.values())
print("1着の総数", W)
zero = [r for r in starts if wins[r] == 0]
print("1着0回の選手", len(zero), f"({pct(len(zero), R)}%)")
z100 = [r for r in starts if starts[r] >= 100]
print("100走以上の選手", len(z100), "うち1着0回", sum(1 for r in z100 if wins[r] == 0))
wsorted = sorted((wins[r] for r in starts), reverse=True)
for share in (0.1, 0.2, 0.5):
    k = round(R * share)
    print(f" 1着数上位{int(share*100)}%({k}人)の1着が全体に占める割合 {pct(sum(wsorted[:k]), W)}%")

print("\n=== 1日あたりの出走回数(選手×開催日)")
day = Counter((e["racer_id"], e["date"]) for e in run)
dc = Counter(day.values())
D = len(day)
for k in sorted(dc):
    print(f" {k}回: {dc[k]} ({pct(dc[k], D)}%)")

print("\n=== 選手の1着率(100走以上)の分布")
wr = {r: wins[r] / starts[r] for r in z100}
v = list(wr.values())
print(" 人数", len(v), "中央値", round(100 * statistics.median(v), 1), "上位10%点", round(100 * q(v, .9), 1),
      "下位10%点", round(100 * q(v, .1), 1), "最高", round(100 * max(v), 1), "最低", round(100 * min(v), 1))

print("\n=== 1コースで30回以上出走した選手の1コース1着率")
c1n = Counter(e["racer_id"] for e in run if e["course"] and int(float(e["course"])) == 1)
c1w = Counter(e["racer_id"] for e in run if e["course"] and int(float(e["course"])) == 1 and e["finish"] == "1")
sel = [r for r in c1n if c1n[r] >= 30]
v1 = [c1w[r] / c1n[r] for r in sel]
print(" 人数", len(sel), "1人あたり1コース出走 中央値", statistics.median(c1n[r] for r in sel),
      "最大", max(c1n[r] for r in sel))
print(" 1コース1着率 中央値", round(100 * statistics.median(v1), 1), "上位10%点", round(100 * q(v1, .9), 1),
      "上位25%点", round(100 * q(v1, .75), 1), "下位25%点", round(100 * q(v1, .25), 1),
      "下位10%点", round(100 * q(v1, .1), 1))
for lo, hi in [(0, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, 1.01)]:
    n = sum(1 for x in v1 if lo <= x < hi)
    print(f"  {int(lo*100)}%以上{min(100,int(hi*100))}%未満: {n}人 ({pct(n, len(sel))}%)")

print("\n=== 全体の1着率で選手を5グループ(100走以上・人数で5等分)に分けた1コース1着率")
grp = sorted(z100, key=lambda r: wr[r], reverse=True)
G = len(grp)
for i in range(5):
    g = grp[i * G // 5:(i + 1) * G // 5]
    n1 = sum(c1n[r] for r in g)
    w1 = sum(c1w[r] for r in g)
    nall = sum(starts[r] for r in g)
    wall = sum(wins[r] for r in g)
    # 6コース
    print(f" 第{i+1}グループ {len(g)}人 全体1着率 {pct(wall, nall)}% (出走{nall}) 1コース1着率 {pct(w1, n1)}% (1コース出走{n1})"
          f" 1着率の範囲 {round(100*wr[g[-1]],1)}〜{round(100*wr[g[0]],1)}%")
c6n = Counter(e["racer_id"] for e in run if e["course"] and int(float(e["course"])) == 6)
c6w = Counter(e["racer_id"] for e in run if e["course"] and int(float(e["course"])) == 6 and e["finish"] == "1")
for i in range(5):
    g = grp[i * G // 5:(i + 1) * G // 5]
    print(f" 第{i+1}グループ 6コース1着率 {pct(sum(c6w[r] for r in g), sum(c6n[r] for r in g))}% (6コース出走{sum(c6n[r] for r in g)})")

print("\n=== 100走以上の選手の平均ST(フライングを除く)")
stv = defaultdict(list)
for e in run:
    if e["flying"] == "1" or not e["st"]:
        continue
    try:
        stv[e["racer_id"]].append(float(e["st"]))
    except ValueError:
        pass
ms = [statistics.mean(stv[r]) for r in z100 if len(stv[r]) >= 100]
print(" 人数", len(ms), "中央値", round(statistics.median(ms), 3), "速い10%点", round(q(ms, .1), 3),
      "遅い10%点", round(q(ms, .9), 3), "最速", round(min(ms), 3), "最遅", round(max(ms), 3))
