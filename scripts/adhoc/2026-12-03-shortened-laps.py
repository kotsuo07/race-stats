"""周回短縮(記録上の距離1200m)と通常(1800m)のレースの比較(直近1年、全国)
コース別1着率・決まり手・万舟率・3連単中央値・風速/波高、風速を揃えた比較、場別・月別の件数"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
races = [r for r in races if r["date"] >= since]
by_race = defaultdict(list)
for e in entries:
    if e["date"] >= since:
        by_race[(e["date"], e["jcd"], e["rno"])].append(e)


def wind(r):
    return int(float(r["wind_m"])) if r["wind_m"] != "" else None


def wave(r):
    return int(float(r["wave_cm"])) if r["wave_cm"] != "" else None


def stats(rs):
    n, w = Counter(), Counter()
    for r in rs:
        for e in by_race.get((r["date"], r["jcd"], r["rno"]), []):
            if e["course"] in ("1", "2", "3", "4", "5", "6"):
                c = int(e["course"])
                n[c] += 1
                w[c] += e["finish"] == "1"
    tri = [int(float(r["tri_pay"])) for r in rs if r["tri_pay"]]
    k = [r["kimarite"] for r in rs if r["kimarite"]]
    kc = Counter(k)
    ws = [wind(r) for r in rs if wind(r) is not None]
    wv = [wave(r) for r in rs if wave(r) is not None]
    return {
        "races": len(rs),
        "win": {c: pct(w[c], n[c]) for c in range(1, 7)},
        "kimarite": {x: pct(kc[x], len(k)) for x in ["逃げ", "差し", "まくり", "まくり差し", "抜き", "恵まれ"]},
        "k_n": len(k),
        "manshu": pct(sum(x >= 10000 for x in tri), len(tri)), "tri_n": len(tri),
        "tri_median": round(statistics.median(tri)) if tri else None,
        "tri_pop1": pct(sum(1 for r in rs if r["tri_pop"] == "1"), len(tri)),
        "wind_mean": round(statistics.mean(ws), 2) if ws else None,
        "wind5_pct": pct(sum(x >= 5 for x in ws), len(ws)),
        "wave_mean": round(statistics.mean(wv), 2) if wv else None,
        "wave5_pct": pct(sum(x >= 5 for x in wv), len(wv)),
    }


short = [r for r in races if r["distance"] == "1200"]
normal = [r for r in races if r["distance"] == "1800"]
print(f"期間 {since}〜{last} 全{len(races)}レース 距離内訳 {Counter(r['distance'] for r in races)}")
print("短縮の割合", pct(len(short), len(races), 2))
print("[1200m]", stats(short))
print("[1800m]", stats(normal))
print("[風速別 1200m / 1800m]")
for label, lo, hi in [("0〜2m", 0, 2), ("3〜4m", 3, 4), ("5〜6m", 5, 6), ("7m以上", 7, 99)]:
    a = [r for r in short if wind(r) is not None and lo <= wind(r) <= hi]
    b = [r for r in normal if wind(r) is not None and lo <= wind(r) <= hi]
    sa, sb = stats(a), stats(b)
    print(label, "1200:", sa["races"], sa["win"][1], sa["manshu"], sa["tri_median"],
          "| 1800:", sb["races"], sb["win"][1], sb["manshu"], sb["tri_median"])
print("[場別 短縮レース数・割合]")
vt, vs = Counter(r["venue"] for r in races), Counter(r["venue"] for r in short)
for v in sorted(vt, key=lambda v: -vs[v]):
    print(v, vs[v], vt[v], pct(vs[v], vt[v]))
print("[月別 短縮レース数]")
for m, c in sorted(Counter(r["date"][:7] for r in short).items()):
    print(m, c)
print("[短縮が出た開催日数(場×日)]", len({(r["date"], r["jcd"]) for r in short}))
print("[短縮の日に1Rから12Rまで全レース短縮だった場×日]")
days = defaultdict(list)
for r in races:
    days[(r["date"], r["jcd"])].append(r["distance"])
sd = [k for k, v in days.items() if "1200" in v]
print("全短縮", sum(1 for k in sd if all(x == "1200" for x in days[k])), "/", len(sd))
print("[1200m の天候]", Counter(r["weather"] for r in short).most_common())
