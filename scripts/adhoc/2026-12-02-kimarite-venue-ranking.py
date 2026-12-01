"""全国ランキング:場別の決まり手(まくり・差し・まくり差し・抜き・逃げ)の割合。
直近1年(boat_stats.py と同じ期間)と前年同期間を比較する。
分母は決まり手が記録されたレース。
「まくり系」=まくり+まくり差し、「差し系」=差し+まくり差し ではなく、
ここでは まくり / 差し / まくり差し をそれぞれ単独で数え、
「差し・まくり差し合計」を参考に出す。"""
import os, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct, KIMARITE
from boat_parse import JCD

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
prev_since = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
prev_last = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
print("直近1年", since, "〜", last, " 前年同期間", prev_since, "〜", prev_last)

cur = [r for r in races if since <= r["date"] <= last and r["kimarite"]]
prv = [r for r in races if prev_since <= r["date"] <= prev_last and r["kimarite"]]
print("決まり手のあるレース 直近", len(cur), " 前年", len(prv),
      " 直近の全レース", sum(1 for r in races if since <= r["date"] <= last))

# 1着艇の進入コース
win_course = {}
for e in entries:
    if since <= e["date"] <= last and e["finish"] == "1" and e["course"]:
        win_course[(e["date"], e["jcd"], e["rno"])] = int(float(e["course"]))


def share(sub):
    k = Counter(r["kimarite"] for r in sub)
    n = sum(k.values())
    d = {name: pct(k[name], n) for name in KIMARITE}
    d["n"] = n
    d["sashi_total"] = pct(k["差し"] + k["まくり差し"], n)
    d["cnt"] = k
    return d


nat_c, nat_p = share(cur), share(prv)
print("全国 直近", {k: v for k, v in nat_c.items() if k != "cnt"})
print("全国 前年", {k: v for k, v in nat_p.items() if k != "cnt"})

byc, byp = defaultdict(list), defaultdict(list)
for r in cur:
    byc[r["jcd"]].append(r)
for r in prv:
    byp[r["jcd"]].append(r)

rows = []
for j in sorted(JCD):
    if j not in byc:
        continue
    a, b = share(byc[j]), share(byp[j])
    rows.append(dict(jcd=j, name=JCD[j], a=a, b=b))


def ranks(key, which):
    # 表示値(小数第1位)が同じ場は同順位(競技順位方式)
    return {r["jcd"]: 1 + sum(1 for o in rows if o[which][key] > r[which][key]) for r in rows}


for key in ("まくり", "差し", "まくり差し", "抜き", "逃げ", "sashi_total"):
    rc, rp = ranks(key, "a"), ranks(key, "b")
    print(f"\n=== {key} 順位(直近) | 前年値 前年順位 | 差")
    for r in sorted(rows, key=lambda r: (rc[r["jcd"]], r["jcd"])):
        a, b = r["a"], r["b"]
        print(f"{rc[r['jcd']]:2d} {r['jcd']} {r['name']}: {a[key]}% (n={a['n']}) | 前年 {b[key]}% {rp[r['jcd']]}位 (n={b['n']}) | {a[key]-b[key]:+.1f}")

print("\n=== まくり と 差し+まくり差し の比較(直近)")
for r in sorted(rows, key=lambda r: -(r["a"]["まくり"] - r["a"]["sashi_total"])):
    a = r["a"]
    print(f" {r['name']}: まくり{a['まくり']} 差し{a['差し']} まくり差し{a['まくり差し']} 差し計{a['sashi_total']} まくり-差し計={a['まくり']-a['sashi_total']:+.1f}")
print(" まくり>差し計 の場数:", sum(1 for r in rows if r["a"]["まくり"] > r["a"]["sashi_total"]))
print(" まくり>差し(単独) の場数:", sum(1 for r in rows if r["a"]["まくり"] > r["a"]["差し"]))

print("\n=== まくりで勝った艇の進入コース(直近、場別上位/下位と全国)")
def mk_course(sub):
    c = Counter(win_course.get((r["date"], r["jcd"], r["rno"])) for r in sub if r["kimarite"] == "まくり")
    n = sum(v for k, v in c.items() if k)
    return {k: pct(c[k], n) for k in range(2, 7)}, n
print(" 全国", mk_course(cur))
for r in rows:
    print(" ", r["name"], mk_course(byc[r["jcd"]]))

print("\n=== 差しで勝った艇の進入コース")
def ss_course(sub):
    c = Counter(win_course.get((r["date"], r["jcd"], r["rno"])) for r in sub if r["kimarite"] == "差し")
    n = sum(v for k, v in c.items() if k)
    return {k: pct(c[k], n) for k in range(2, 7)}, n
print(" 全国", ss_course(cur))
for r in rows:
    print(" ", r["name"], ss_course(byc[r["jcd"]]))

# 相関:逃げ と まくり / 差し
import statistics
def corr(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5
nige = [r["a"]["逃げ"] for r in rows]
for key in ("まくり", "差し", "まくり差し", "抜き"):
    print(f"相関 逃げ vs {key}: r={corr(nige, [r['a'][key] for r in rows]):.2f}")
