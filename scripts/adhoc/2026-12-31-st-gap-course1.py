"""条件別の傾向:1コースと隣のコース(2コース・3コース)のスタートタイミング(ST)の差で、
1コース1着率・決まり手・配当がどう変わるか。直近1年(boat_stats.py と同じ期間)。

対象: フライング(F)が出ていないレースのうち、1〜3コースの艇がすべてSTつきで出走したレース。
ST差 = 相手のST − 1コースのST(プラスなら1コースのほうが速い)。STは0.01秒単位。"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
print("直近1年", since, "〜", last)
key = lambda r: (r["date"], r["jcd"], r["rno"])
cur = {key(r): r for r in races if since <= r["date"] <= last}

by = defaultdict(list)
for e in entries:
    k = (e["date"], e["jcd"], e["rno"])
    if k in cur:
        by[k].append(e)

rows = []  # (race, st1, st2, st3, c1win, wincourse, wind)
excl = Counter()
for k, es in by.items():
    if any(e["flying"] == "1" for e in es):
        excl["F"] += 1; continue
    c = {}
    for e in es:
        try:
            c[int(float(e["course"]))] = e
        except ValueError:
            pass
    if not all(i in c and c[i]["st"] for i in (1, 2, 3)):
        excl["ST欠損"] += 1; continue
    st = {i: round(float(c[i]["st"]) * 100) for i in (1, 2, 3)}  # 0.01秒単位の整数
    wc = next((i for i, e in c.items() if e["finish"] == "1"), None)
    allst = [round(float(e["st"]) * 100) for e in es if e["st"]]
    rows.append(dict(r=cur[k], st1=st[1], st2=st[2], st3=st[3], wc=wc,
                     c1top=st[1] <= min(allst), wind=int(cur[k]["wind_m"] or 0)))
print("全レース", len(cur), "対象", len(rows), "除外", dict(excl))


def agg(rr):
    n = len(rr)
    w = sum(x["wc"] == 1 for x in rr)
    tri = [int(x["r"]["tri_pay"]) for x in rr if x["r"]["tri_pay"]]
    km = Counter(x["r"]["kimarite"] for x in rr if x["r"]["kimarite"])
    nk = sum(km.values())
    wc = Counter(x["wc"] for x in rr)
    return dict(n=n, c1=pct(w, n), c2=pct(wc[2], n), c3=pct(wc[3], n), c4to6=pct(wc[4] + wc[5] + wc[6], n),
                nige=pct(km["逃げ"], nk), sashi=pct(km["差し"], nk), makuri=pct(km["まくり"], nk),
                makurisashi=pct(km["まくり差し"], nk),
                tri_med=statistics.median(tri) if tri else None,
                manshu=pct(sum(t >= 10000 for t in tri), len(tri)))


print("\n[全体]", agg(rows))


def bucket(d):
    if d >= 5: return "a:1コースが0.05秒以上速い"
    if d >= 1: return "b:1コースが0.01〜0.04秒速い"
    if d == 0: return "c:同じ"
    if d >= -4: return "d:1コースが0.01〜0.04秒遅い"
    return "e:1コースが0.05秒以上遅い"


for lab, f in [("2コースとのST差", lambda x: x["st2"] - x["st1"]),
               ("3コースとのST差", lambda x: x["st3"] - x["st1"])]:
    print(f"\n[{lab}]")
    g = defaultdict(list)
    for x in rows: g[bucket(f(x))].append(x)
    for b in sorted(g): print(b, agg(g[b]))

print("\n[2コースの凹み] 2コースが1コース・3コースの両方より0.05秒以上遅い")
dent = [x for x in rows if x["st2"] - x["st1"] >= 5 and x["st2"] - x["st3"] >= 5]
print("凹みあり", agg(dent))
print("それ以外", agg([x for x in rows if not (x["st2"] - x["st1"] >= 5 and x["st2"] - x["st3"] >= 5)]))

print("\n[1コースがトップST(同タイム含む)か] × 風速")
for wl, wf in [("全体", lambda w: True), ("0〜2m", lambda w: w <= 2), ("3〜4m", lambda w: 3 <= w <= 4), ("5m以上", lambda w: w >= 5)]:
    a = [x for x in rows if wf(x["wind"]) and x["c1top"]]
    b = [x for x in rows if wf(x["wind"]) and not x["c1top"]]
    print(wl, "トップ", agg(a)["n"], agg(a)["c1"], "/ トップでない", agg(b)["n"], agg(b)["c1"])

print("\n[1コースのST差の分布(2コース比)]")
c = Counter(bucket(x["st2"] - x["st1"]) for x in rows)
for b in sorted(c): print(b, c[b], pct(c[b], len(rows)))
