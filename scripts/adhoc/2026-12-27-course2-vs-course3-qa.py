"""Q&A「2コースと3コース、どちらが勝ちやすい?」用:直近1年(boat_stats.py と同じ期間)の
2・3コースの着順分布、勝ったときの決まり手、1コースが1着/負けのときの2・3コース、
2・3コースが勝ったときの3連単配当、風速帯別の1着率、平均ST、場別の1着率差"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct, JCD

races = load("races")
entries = load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = [r for r in races if r["date"] >= since]
es = [e for e in entries if e["date"] >= since]
key = lambda x: (x["date"], x["jcd"], x["rno"])
rmap = {key(r): r for r in rs}
by_race = defaultdict(dict)
for e in es:
    if e["course"]:
        by_race[key(e)][int(e["course"])] = e
print("期間", since, "〜", last, "レース", len(rs))

# Q1 着順分布
print("\n=== コース別 着順分布(1〜6着の割合、分母=そのコースの出走数)")
for c in (1, 2, 3):
    n = 0
    fc = Counter()
    for k, d in by_race.items():
        if c in d:
            n += 1
            f = d[c]["finish"]
            fc[f if f.isdigit() else "他"] += 1
    print(f"  {c}コース n={n} " + " ".join(f"{p}着{pct(fc[p], n)}%" for p in "123456") +
          f" 失格等{pct(fc['他'], n)}% / 1着{fc['1']} 2着{fc['2']} 3着{fc['3']}")


def winner_course(k):
    for c, e in by_race[k].items():
        if e["finish"] == "1":
            return c
    return None


# Q2 決まり手
print("\n=== 勝ったときの決まり手")
for c in (2, 3):
    ks = Counter()
    for k in by_race:
        if k in rmap and winner_course(k) == c and rmap[k]["kimarite"]:
            ks[rmap[k]["kimarite"]] += 1
    t = sum(ks.values())
    print(f"  {c}コース1着 n={t}: " + " ".join(f"{m}{ks[m]}({pct(ks[m], t)}%)" for m, _ in ks.most_common()))

# Q3 1コースが勝つとき2着、負けるとき1着
print("\n=== 1コース1着のときの2着コース / 1コース1着以外のときの1着コース")
win1 = [k for k in by_race if 1 in by_race[k] and by_race[k][1]["finish"] == "1"]
sec = Counter()
for k in win1:
    for c, e in by_race[k].items():
        if e["finish"] == "2":
            sec[c] += 1
print(f"  1コース1着 n={len(win1)}: " + " ".join(f"{c}コース{sec[c]}({pct(sec[c], len(win1))}%)" for c in range(2, 7)))
lose1 = [k for k in by_race if 1 in by_race[k] and by_race[k][1]["finish"] != "1"]
wc = Counter(winner_course(k) for k in lose1)
print(f"  1コース1着以外 n={len(lose1)}: " + " ".join(f"{c}コース{wc[c]}({pct(wc[c], len(lose1))}%)" for c in range(2, 7)) +
      f" 不明{wc[None]}")

# Q4 配当
print("\n=== 1着コース別 3連単配当")
for c in (1, 2, 3):
    pays = [int(rmap[k]["tri_pay"]) for k in by_race if k in rmap and rmap[k]["tri_pay"] and winner_course(k) == c]
    print(f"  {c}コース1着 n={len(pays)} 中央値{round(statistics.median(pays))} 平均{round(statistics.mean(pays))} "
          f"万舟率{pct(sum(p >= 10000 for p in pays), len(pays))}%")

# Q5 風速
print("\n=== 風速帯別 1着率")
for label, lo, hi in [("0〜2m", 0, 2), ("3〜4m", 3, 4), ("5m以上", 5, 99)]:
    ks = [k for k in by_race if k in rmap and rmap[k]["wind_m"] and lo <= int(rmap[k]["wind_m"]) <= hi]
    row = []
    for c in (1, 2, 3):
        n = sum(1 for k in ks if c in by_race[k])
        w = sum(1 for k in ks if c in by_race[k] and by_race[k][c]["finish"] == "1")
        row.append(f"{c}コース{pct(w, n)}%(n={n})")
    print(f"  {label} レース{len(ks)}: " + " ".join(row))

# 平均ST
print("\n=== 平均ST(数値のあるもの、F含む値はそのまま)")
for c in (1, 2, 3):
    sts = []
    for d in by_race.values():
        if c in d:
            try:
                sts.append(float(d[c]["st"]))
            except (TypeError, ValueError):
                pass
    print(f"  {c}コース n={len(sts)} 平均{statistics.mean(sts):.3f}")

# 場別
print("\n=== 場別 2コース1着率 - 3コース1着率")
rows = []
for j in sorted({k[1] for k in by_race}):
    ks = [k for k in by_race if k[1] == j]
    v = {}
    for c in (2, 3):
        n = sum(1 for k in ks if c in by_race[k])
        w = sum(1 for k in ks if c in by_race[k] and by_race[k][c]["finish"] == "1")
        v[c] = (w, n)
    d2, d3 = pct(*v[2]), pct(*v[3])
    rows.append((round(d2 - d3, 1), j, JCD.get(j, j), d2, d3, v[2], v[3], len(ks)))
rows.sort(reverse=True)
for r in rows:
    print(f"  {r[2]}({r[1]}) 差{r[0]:+.1f} 2コース{r[3]}% {r[5]} 3コース{r[4]}% {r[6]} レース{r[7]}")
print("  2コースが上の場", sum(1 for r in rows if r[0] > 0), "3コースが上の場", sum(1 for r in rows if r[0] < 0),
      "同じ", sum(1 for r in rows if r[0] == 0))
