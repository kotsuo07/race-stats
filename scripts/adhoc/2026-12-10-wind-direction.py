"""風向き(記録上の方位)別の1コース1着率(直近1年)
全国の方位別、場別に風速3m以上のレースを方位で分けた1コース1着率、方位による差(件数300以上の方位のみ)の大きい場"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
races = [r for r in races if r["date"] >= since]
c1 = {}
for e in entries:
    if e["date"] >= since and e["course"] == "1":
        c1[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"
races = [r for r in races if (r["date"], r["jcd"], r["rno"]) in c1 and r["wind_m"] != ""]
DIRS = ["北", "北東", "東", "南東", "南", "南西", "西", "北西"]


def wind(r):
    return int(float(r["wind_m"]))


def st(rs):
    n = len(rs)
    w = sum(c1[(r["date"], r["jcd"], r["rno"])] for r in rs)
    tri = [int(float(r["tri_pay"])) for r in rs if r["tri_pay"]]
    return {"n": n, "c1": pct(w, n), "manshu": pct(sum(x >= 10000 for x in tri), len(tri)),
            "med": round(statistics.median(tri)) if tri else None}


print(f"期間 {since}〜{last} 対象 {len(races)}レース(1コース艇と風速の記録があるもの)")
print("[全国 全体]", st(races))
print("[全国 風速0〜2m]", st([r for r in races if wind(r) <= 2]))
strong = [r for r in races if wind(r) >= 3]
print("[全国 風速3m以上]", st(strong))
print("[全国 方位別 全風速]")
for d in DIRS + ["無風"]:
    print(" ", d, st([r for r in races if r["wind_dir"] == d]))
print("[全国 方位別 風速3m以上]")
for d in DIRS:
    print(" ", d, st([r for r in strong if r["wind_dir"] == d]))
print("[無風で風速>0の件数]", sum(1 for r in races if r["wind_dir"] == "無風" and wind(r) > 0))

print("[場別 風速3m以上 方位別1コース1着率] 件数300以上の方位で 最高-最低")
rows = []
venues = sorted({(r["jcd"], r["venue"]) for r in races})
for jcd, v in venues:
    vr = [r for r in races if r["jcd"] == jcd]
    calm = st([r for r in vr if wind(r) <= 2])
    vs = [r for r in vr if wind(r) >= 3]
    ds = {d: st([r for r in vs if r["wind_dir"] == d]) for d in DIRS}
    big = {d: s for d, s in ds.items() if s["n"] >= 300}
    top = Counter({d: s["n"] for d, s in ds.items()}).most_common(2)
    share = pct(top[0][1] + top[1][1], len(vs)) if vs else None
    line = f"{jcd} {v} 全{len(vr)} 0-2m:{calm['n']}/{calm['c1']} 3m+:{len(vs)}/{st(vs)['c1']} 上位2方位 {top} 占有{share}% | " + \
        " ".join(f"{d}:{s['n']}/{s['c1']}" for d, s in ds.items() if s["n"] >= 50)
    print(line)
    if len(big) >= 2:
        hi = max(big, key=lambda d: big[d]["c1"]); lo = min(big, key=lambda d: big[d]["c1"])
        rows.append((round(big[hi]["c1"] - big[lo]["c1"], 1), v, jcd, hi, big[hi], lo, big[lo]))
print("[方位差ランキング(件数300以上の方位が2つ以上ある場)]")
for x in sorted(rows, reverse=True):
    print(x)

print("[差の大きい3場 方位別 風速帯別(3〜4m / 5m以上)と平均風速]")
for jcd, dirs in [("04", ["北", "南"]), ("03", ["北", "南"]), ("23", ["北", "南西"])]:
    for d in dirs:
        vs = [r for r in strong if r["jcd"] == jcd and r["wind_dir"] == d]
        a = st([r for r in vs if wind(r) <= 4]); b = st([r for r in vs if wind(r) >= 5])
        print(jcd, d, "平均風速", round(statistics.mean(wind(r) for r in vs), 2),
              "3-4m", a["n"], a["c1"], "5m+", b["n"], b["c1"])
