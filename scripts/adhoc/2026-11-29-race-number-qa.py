"""Q&A「1Rと12Rで何が違う?」用:直近1年(boat_stats.py と同じ期間)の
レース番号別の1コース1着率・逃げ率・3連単中央値・万舟率・1番人気決着率・レース種別、
レース番号ごとのコース別1着率、12Rのレース種別内訳"""
import os, sys, statistics
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = [r for r in races if r["date"] >= since]
print("期間", since, "〜", last, "レース", len(rs))

win_course = {}   # race key -> course of winner
c1 = {}
for e in entries:
    if e["date"] < since:
        continue
    k = (e["date"], e["jcd"], e["rno"])
    if e["course"] == "1":
        c1[k] = e["finish"] == "1"
    if e["finish"] == "1" and e["course"]:
        win_course[k] = int(e["course"])
nboats = Counter()
for e in entries:
    if e["date"] >= since and e["course"]:
        nboats[(e["date"], e["jcd"], e["rno"], int(e["course"]))] += 1


def summ(sub, label):
    n = len(sub)
    keys = [(r["date"], r["jcd"], r["rno"]) for r in sub]
    w = [c1[k] for k in keys if k in c1]
    tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
    pops = [int(r["tri_pop"]) for r in sub if r["tri_pop"]]
    qn = [int(r["qn_pop"]) for r in sub if r.get("qn_pop")]
    km = [r["kimarite"] for r in sub if r["kimarite"]]
    out = sum(1 for k in keys if win_course.get(k, 0) >= 4)
    wc = sum(1 for k in keys if k in win_course)
    print(f" {label}: レース{n} 1コース艇{len(w)} 1C1着{pct(sum(w), len(w))}% 逃げ{pct(km.count('逃げ'), len(km))}% "
          f"まくり{pct(km.count('まくり'), len(km))}% 4-6C1着{pct(out, wc)}% 3連単n{len(tri)} 中央値{statistics.median(tri) if tri else None} "
          f"平均{round(statistics.mean(tri)) if tri else None} 万舟{pct(sum(1 for x in tri if x >= 10000), len(tri))}% "
          f"3連単1番人気{pct(pops.count(1), len(pops))}% 2連複1番人気{pct(qn.count(1), len(qn))}%")
    return pct(sum(w), len(w))


print("\n=== レース番号別")
res = {}
for rno in range(1, 13):
    res[rno] = summ([r for r in rs if int(r["rno"]) == rno], f"{rno}R")
summ(rs, "全体")
print("最高", max(res, key=res.get), max(res.values()), "最低", min(res, key=res.get), min(res.values()))

print("\n=== 区分別")
for lab, lo, hi in [("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)]:
    summ([r for r in rs if lo <= int(r["rno"]) <= hi], lab)

print("\n=== レース番号別のレース種別(上位)")
for rno in (1, 2, 6, 11, 12):
    print(f" {rno}R", Counter(r["race_type"] for r in rs if int(r["rno"]) == rno).most_common(6))

print("\n=== 12R:種別名に'予選'を含む/含まない")
r12 = [r for r in rs if int(r["rno"]) == 12]
summ([r for r in r12 if "予選" in r["race_type"]], "12R予選系")
summ([r for r in r12 if "予選" not in r["race_type"]], "12R予選以外")
print("\n=== 種別名がちょうど「予選」のレースのみ、レース番号別")
for rno in range(1, 13):
    summ([r for r in rs if int(r["rno"]) == rno and r["race_type"] == "予選"], f"{rno}R予選")
summ([r for r in rs if r["race_type"] == "予選"], "予選全体")

print("\n=== 1Rの種別グループ別")
GEN = {"予選", "一般", "一般戦"}
r1 = [r for r in rs if int(r["rno"]) == 1]
summ([r for r in r1 if r["race_type"] in GEN], "1R 予選・一般・一般戦")
summ([r for r in r1 if r["race_type"] not in GEN], "1R それ以外(独自名称のレース)")
print(" 1R それ以外の種別数", len({r["race_type"] for r in r1 if r["race_type"] not in GEN}))
print(" 1R それ以外 上位", Counter(r["race_type"] for r in r1 if r["race_type"] not in GEN).most_common(10))
for rno in (2, 3, 4):
    sub = [r for r in rs if int(r["rno"]) == rno]
    summ([r for r in sub if r["race_type"] not in GEN], f"{rno}R それ以外")

print("\n=== 1Rと12Rの勝ったコース分布")
for rno in (1, 12):
    keys = [(r["date"], r["jcd"], r["rno"]) for r in rs if int(r["rno"]) == rno]
    cc = Counter(win_course[k] for k in keys if k in win_course)
    t = sum(cc.values())
    print(f" {rno}R n={t}", [(c, pct(cc[c], t)) for c in range(1, 7)])

print("\n=== 場ごとのレース数(12Rがない日)")
days = Counter((r["date"], r["jcd"]) for r in rs)
print(" 開催日数", len(days), "12レースの日", sum(1 for v in days.values() if v == 12),
      "分布", sorted(Counter(days.values()).items()))
