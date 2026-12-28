"""解説記事「選手の登録番号の見方」用:登録番号(racer_id)の帯ごとに、直近1年(boat_stats.py と同じ期間)の
選手数・出走数・1着率・1コース出走割合・1コース1着率・6コース出走割合・平均ST・フライング率を集計する。
あわせて、データ期間(2024-01-01〜)の途中で初めて出走した選手について、初出走からの経過月数ごとの1着率・
1コース出走割合を集計する。個人名は出さない。"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
first_data = min(r["date"] for r in races)
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
allkeys = {(r["date"], r["jcd"], r["rno"]) for r in races}
rkeys = {(r["date"], r["jcd"], r["rno"]) for r in races if r["date"] >= since}
print("データ期間", first_data, "〜", last, "/ 直近1年", since, "〜", last, "レース", len(rkeys))


def cint(e):
    try:
        return int(float(e["course"]))
    except (ValueError, TypeError):
        return None


def stf(e):
    try:
        return float(e["st"])
    except (ValueError, TypeError):
        return None


run_all = [e for e in entries if (e["date"], e["jcd"], e["rno"]) in allkeys and e["racer_id"]
           and not e["finish"].startswith("K")]
run = [e for e in run_all if e["date"] >= since]
ids = sorted({int(float(e["racer_id"])) for e in run})
print("直近1年に出走した選手", len(ids), "人 / 延べ出走", len(run), "/ 登録番号 最小", ids[0], "最大", ids[-1],
      "中央値", statistics.median(ids))

BANDS = [(0, 3999), (4000, 4499), (4500, 4999), (5000, 5299), (5300, 99999)]


def band(i):
    for lo, hi in BANDS:
        if lo <= i <= hi:
            return (lo, hi)


print("\n=== 登録番号帯別(直近1年)")
print("帯 | 選手数 | 延べ出走 | 1着率 | 1コース出走割合 | 1コース出走 | 1コース1着率 | 6コース出走割合 | 平均ST(n) | F(1000走あたり)")
g = defaultdict(list)
for e in run:
    g[band(int(float(e["racer_id"])))].append(e)
tot_n = 0
for b in BANDS:
    es = g[b]
    n = len(es)
    tot_n += n
    racers = len({e["racer_id"] for e in es})
    w = sum(1 for e in es if e["finish"] == "1")
    c1 = [e for e in es if cint(e) == 1]
    c1w = sum(1 for e in c1 if e["finish"] == "1")
    c6 = sum(1 for e in es if cint(e) == 6)
    sts = [s for s in (stf(e) for e in es) if s is not None and 0 <= s < 1]
    f = sum(1 for e in es if e["finish"] == "F")
    print(f"{b[0]}〜{b[1]} | {racers} | {n} | {pct(w, n)}% | {pct(len(c1), n)}% | {len(c1)} | {pct(c1w, len(c1))}% | "
          f"{pct(c6, n)}% | {round(statistics.mean(sts), 3)}({len(sts)}) | {round(1000 * f / n, 2)}")
print("合計出走", tot_n)

print("\n=== 登録番号帯ごとの1コース1着率(1コース出走が分母)と全体")
c1all = [e for e in run if cint(e) == 1]
print("全体 1コース1着率", pct(sum(1 for e in c1all if e["finish"] == "1"), len(c1all)), "n", len(c1all))

print("\n=== 初出走日(データ期間内の最初の出走)")
firstd = {}
for e in run_all:
    r = e["racer_id"]
    if r not in firstd or e["date"] < firstd[r]:
        firstd[r] = e["date"]
# 2024年1月中に出走のある選手はデータ開始前から走っていたとみなし除外。2024-02-01以降に初出走した選手を「新人」とする
new = {r: d for r, d in firstd.items() if d >= "2024-02-01"}
print("2024-02-01以降に初めて出走した選手", len(new), "人")
nid = sorted(int(float(r)) for r in new)
print(" その登録番号 最小", nid[0], "最大", nid[-1], "中央値", statistics.median(nid))
print(" 5,000未満の番号の人数", sum(1 for i in nid if i < 5000), "(復帰などの可能性)")
newcomers = {r: d for r, d in new.items() if int(float(r)) >= 5300}
print(" うち登録番号5300以上", len(newcomers), "人")
byq = Counter(d[:7] for d in newcomers.values())
print(" 初出走の月(5300以上):", sorted(byq.items()))

print("\n=== 登録番号5300以上・2024-02-01以降初出走の選手:初出走からの経過月数別")
print("経過 | 延べ出走 | 選手数 | 1着率 | 1コース出走割合 | 1コース出走 | 1コース1着率 | 平均ST")
MB = [(0, 5), (6, 11), (12, 17), (18, 23), (24, 35)]
gg = defaultdict(list)
for e in run_all:
    d0 = newcomers.get(e["racer_id"])
    if not d0:
        continue
    a, b2 = date.fromisoformat(d0), date.fromisoformat(e["date"])
    m = (b2.year - a.year) * 12 + (b2.month - a.month) - (1 if b2.day < a.day else 0)
    for lo, hi in MB:
        if lo <= m <= hi:
            gg[(lo, hi)].append(e)
for k in MB:
    es = gg[k]
    if not es:
        continue
    n = len(es)
    w = sum(1 for e in es if e["finish"] == "1")
    c1 = [e for e in es if cint(e) == 1]
    c1w = sum(1 for e in c1 if e["finish"] == "1")
    sts = [s for s in (stf(e) for e in es) if s is not None and 0 <= s < 1]
    print(f"{k[0]}〜{k[1]}か月 | {n} | {len({e['racer_id'] for e in es})} | {pct(w, n)}% | {pct(len(c1), n)}% | "
          f"{len(c1)} | {pct(c1w, len(c1))}% | {round(statistics.mean(sts), 3)}")

print("\n=== 全選手の比較用(直近1年)")
w = sum(1 for e in run if e["finish"] == "1")
c6 = sum(1 for e in run if cint(e) == 6)
sts = [s for s in (stf(e) for e in run) if s is not None and 0 <= s < 1]
print("1着率", pct(w, len(run)), "1コース出走割合", pct(len(c1all), len(run)), "6コース出走割合", pct(c6, len(run)),
      "平均ST", round(statistics.mean(sts), 3), "F/1000走", round(1000 * sum(1 for e in run if e['finish'] == 'F') / len(run), 2))
