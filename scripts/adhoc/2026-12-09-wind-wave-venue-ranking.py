"""全国ランキング:場別の風速・波高(水面の荒れやすさ)。
直近1年(boat_stats.py と同じ期間)と前年同期間を比較する。
分母は風速(または波高)が記録されたレース。
あわせて、場別に風速5m以上/4m以下での1コース1着率を出す。"""
import os, sys, statistics
from collections import defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct
from boat_parse import JCD

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
prev_since = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
prev_last = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
print("直近1年", since, "〜", last, " 前年同期間", prev_since, "〜", prev_last)

c1win = {}
for e in entries:
    if e["course"] in ("1", "1.0"):
        c1win[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"

def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None

def stat(sub):
    w = [num(r["wind_m"]) for r in sub if num(r["wind_m"]) is not None]
    v = [num(r["wave_cm"]) for r in sub if num(r["wave_cm"]) is not None]
    rain = sum(1 for r in sub if r["weather"] in ("雨", "雪"))
    return dict(n=len(sub), wn=len(w), wind_mean=round(statistics.mean(w), 2) if w else None,
                w5=pct(sum(x >= 5 for x in w), len(w)), w7=pct(sum(x >= 7 for x in w), len(w)),
                w5cnt=sum(x >= 5 for x in w),
                vn=len(v), wave_mean=round(statistics.mean(v), 2) if v else None,
                v5=pct(sum(x >= 5 for x in v), len(v)), v5cnt=sum(x >= 5 for x in v),
                rain=pct(rain, len(sub)))

def c1(sub):
    ks = [(r["date"], r["jcd"], r["rno"]) for r in sub]
    ks = [k for k in ks if k in c1win]
    return len(ks), pct(sum(c1win[k] for k in ks), len(ks))

cur = [r for r in races if since <= r["date"] <= last]
prv = [r for r in races if prev_since <= r["date"] <= prev_last]
print("全国 直近", stat(cur))
print("全国 前年", stat(prv))
calm = [r for r in cur if num(r["wind_m"]) is not None and num(r["wind_m"]) <= 4]
strong = [r for r in cur if num(r["wind_m"]) is not None and num(r["wind_m"]) >= 5]
print("全国 1コース1着率 風4m以下", c1(calm), " 5m以上", c1(strong))

byc, byp = defaultdict(list), defaultdict(list)
for r in cur: byc[r["jcd"]].append(r)
for r in prv: byp[r["jcd"]].append(r)
rows = []
for j in sorted(JCD):
    if j not in byc: continue
    a, b = stat(byc[j]), stat(byp[j])
    cl = [r for r in byc[j] if num(r["wind_m"]) is not None and num(r["wind_m"]) <= 4]
    st = [r for r in byc[j] if num(r["wind_m"]) is not None and num(r["wind_m"]) >= 5]
    rows.append(dict(jcd=j, name=JCD[j], a=a, b=b, c1all=c1(byc[j]), c1calm=c1(cl), c1strong=c1(st)))

def ranks(key, which):
    return {r["jcd"]: 1 + sum(1 for o in rows if o[which][key] > r[which][key]) for r in rows}

for key in ("w5", "wind_mean", "v5", "wave_mean", "w7", "rain"):
    rc, rp = ranks(key, "a"), ranks(key, "b")
    print(f"\n=== {key} 順位(直近) | 前年値 前年順位 | 差")
    for r in sorted(rows, key=lambda r: (rc[r["jcd"]], r["jcd"])):
        a, b = r["a"], r["b"]
        print(f"{rc[r['jcd']]:2d} {r['jcd']} {r['name']}: {a[key]} (wn={a['wn']} vn={a['vn']} cnt5={a['w5cnt']}/{a['v5cnt']}) | 前年 {b[key]} {rp[r['jcd']]}位 (wn={b['wn']}) | {a[key]-b[key]:+.2f}")

print("\n=== 場別 1コース1着率: 全体 / 風4m以下 / 風5m以上 (件数) 差")
for r in sorted(rows, key=lambda r: -r["a"]["w5"]):
    (na, ra), (nc, rcl), (ns, rs) = r["c1all"], r["c1calm"], r["c1strong"]
    d = round(rs - rcl, 1) if rs is not None and rcl is not None else None
    print(f" {r['name']}: 全体{ra}%({na}) 4m以下{rcl}%({nc}) 5m以上{rs}%({ns}) 差{d}")

def corr(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5
c1s = [r["c1all"][1] for r in rows]
for key in ("w5", "wind_mean", "v5", "wave_mean"):
    print(f"相関 1コース1着率 vs {key}: r={corr(c1s, [r['a'][key] for r in rows]):.2f}")
print(f"相関 w5 vs v5: r={corr([r['a']['w5'] for r in rows], [r['a']['v5'] for r in rows]):.2f}")
