"""Q&A「ボートレースは人気どおりに決まる?」用:直近1年(boat_stats.py と同じ期間)の
券種別の1番人気決着率と人気順の分布、1番人気決着時の配当、場別・風速別・決まり手別・レース種別の3連単1番人気決着率"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races = load("races")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = [r for r in races if r["date"] >= since]
print("期間", since, "〜", last, "レース", len(rs))


def ival(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


print("\n=== 券種別 1番人気決着率・人気中央値・配当中央値")
for bt, name in (("qn", "2連複"), ("ex", "2連単"), ("trio", "3連複"), ("tri", "3連単")):
    pops = [ival(r[f"{bt}_pop"]) for r in rs if ival(r[f"{bt}_pop"])]
    pays = [ival(r[f"{bt}_pay"]) for r in rs if ival(r[f"{bt}_pay"])]
    p1pay = [ival(r[f"{bt}_pay"]) for r in rs if ival(r[f"{bt}_pop"]) == 1 and ival(r[f"{bt}_pay"])]
    top3 = sum(1 for p in pops if p <= 3)
    print(f"  {name}: n={len(pops)} 1番人気 {pops.count(1)} {pct(pops.count(1), len(pops))}% "
          f"3番人気以内 {pct(top3, len(pops))}% 人気中央値 {statistics.median(pops)} "
          f"配当中央値 {round(statistics.median(pays))} 1番人気決着時の配当中央値 {round(statistics.median(p1pay))} "
          f"(n={len(p1pay)}) 最小{min(p1pay)} 最大{max(p1pay)}")

print("\n=== 3連単 人気順の分布")
pops = [ival(r["tri_pop"]) for r in rs if ival(r["tri_pop"])]
n = len(pops)
bins = [(1, 1), (2, 3), (4, 10), (11, 20), (21, 50), (51, 100), (101, 120)]
for a, b in bins:
    c = sum(1 for p in pops if a <= p <= b)
    pays = [ival(r["tri_pay"]) for r in rs if ival(r["tri_pop"]) and a <= ival(r["tri_pop"]) <= b and ival(r["tri_pay"])]
    med = round(statistics.median(pays)) if pays else "-"
    print(f"  {a}〜{b}番人気: {c} {pct(c, n)}% 配当中央値 {med}")
print("  最大人気順", max(pops), "120超", sum(1 for p in pops if p > 120))
cum = 0
for k in (1, 3, 5, 10, 20):
    c = sum(1 for p in pops if p <= k)
    print(f"  {k}番人気以内 累計 {pct(c, n)}%")

print("\n=== 場別 3連単1番人気決着率")
by = defaultdict(list)
for r in rs:
    p = ival(r["tri_pop"])
    if p:
        by[r["venue"]].append(p)
rows = sorted(((pct(v.count(1), len(v)), k, len(v), v.count(1), statistics.median(v)) for k, v in by.items()), reverse=True)
for i, (p, k, m, c, med) in enumerate(rows, 1):
    print(f"  {i}. {k}: {p}% ({c}/{m}) 人気中央値{med}")

print("\n=== 風速別 3連単1番人気決着率")
for lab, f in (("0〜2m", lambda w: w <= 2), ("3〜4m", lambda w: 3 <= w <= 4), ("5m以上", lambda w: w >= 5)):
    v = [ival(r["tri_pop"]) for r in rs if ival(r["tri_pop"]) and ival(r["wind_m"]) is not None and f(ival(r["wind_m"]))]
    print(f"  {lab}: n={len(v)} {pct(v.count(1), len(v))}% 人気中央値{statistics.median(v)}")

print("\n=== 決まり手別 3連単1番人気決着率")
km = defaultdict(list)
for r in rs:
    p = ival(r["tri_pop"])
    if p and r["kimarite"]:
        km[r["kimarite"]].append(p)
for k, v in sorted(km.items(), key=lambda x: -len(x[1])):
    print(f"  {k}: n={len(v)} {pct(v.count(1), len(v))}% 人気中央値{statistics.median(v)}")

print("\n=== レース種別 3連単1番人気決着率(上位8種別)")
rt = defaultdict(list)
for r in rs:
    p = ival(r["tri_pop"])
    if p and r["race_type"]:
        rt[r["race_type"]].append(p)
for k, v in sorted(rt.items(), key=lambda x: -len(x[1]))[:8]:
    print(f"  {k}: n={len(v)} {pct(v.count(1), len(v))}% 人気中央値{statistics.median(v)}")
