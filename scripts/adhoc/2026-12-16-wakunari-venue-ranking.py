"""全国ランキング:場別の枠なり進入率(6艇すべてが艇番どおりのコースに入ったレースの割合)。
直近1年(boat_stats.py と同じ期間)と前年同期間を比較。進入固定レースを除いた率、
1号艇の1コース率、枠なり/枠なり以外の1コース1着率と3連単配当、内側へ動いた艇の号艇内訳も出す。"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
prev_since = (date.fromisoformat(since) - timedelta(days=365)).isoformat()
prev_last = (date.fromisoformat(since) - timedelta(days=1)).isoformat()
print("直近1年", since, "〜", last, " 前年同期間", prev_since, "〜", prev_last)

by_race = defaultdict(list)
for e in entries:
    if e["date"] >= prev_since:
        by_race[(e["date"], e["jcd"], e["rno"])].append(e)
key = lambda r: (r["date"], r["jcd"], r["rno"])


def full(rr):
    """6艇の進入がそろったレース → (race, entries, 枠なりか)"""
    out = []
    for r in rr:
        ee = by_race.get(key(r), [])
        if len(ee) == 6 and all(e["course"] for e in ee):
            out.append((r, ee, all(e["boat"] == e["course"] for e in ee)))
    return out


def c1win(ff):
    n = w = 0
    for r, ee, _ in ff:
        c = [e for e in ee if e["course"] == "1"]
        if c:
            n += 1; w += c[0]["finish"] == "1"
    return pct(w, n), n


def pay(ff):
    tri = [int(r["tri_pay"]) for r, _, _ in ff if r["tri_pay"]]
    if not tri:
        return None, None, 0
    return statistics.median(tri), pct(sum(x >= 10000 for x in tri), len(tri)), len(tri)


def agg(rr):
    f = full(rr)
    nf = [x for x in f if "進入固定" not in x[0]["race_type"]]
    b1 = [e for _, ee, _ in f for e in ee if e["boat"] == "1"]
    wn = [x for x in f if x[2]]; ot = [x for x in f if not x[2]]
    return dict(races=len(rr), n=len(f), waku=pct(len(wn), len(f)), nwaku=len(wn),
                fixed=len(f) - len(nf), n_nf=len(nf), waku_nf=pct(sum(x[2] for x in nf), len(nf)),
                b1c1=pct(sum(e["course"] == "1" for e in b1), len(b1)), nb1=len(b1),
                c1_all=c1win(f), c1_w=c1win(wn), c1_o=c1win(ot), pay_w=pay(wn), pay_o=pay(ot), n_o=len(ot))


cur = [r for r in races if since <= r["date"] <= last]
prv = [r for r in races if prev_since <= r["date"] <= prev_last]
A, B = agg(cur), agg(prv)
print("全国 直近", A)
print("全国 前年", B)

# 内側へ動いた艇(進入コース < 艇番)の号艇内訳・行き先(直近、全国)
mv = Counter(); dest = Counter(); n_ot = 0; races_moved_by = Counter()
for r, ee, w in full(cur):
    if w:
        continue
    n_ot += 1
    movers = [e for e in ee if int(e["course"]) < int(e["boat"])]
    for e in movers:
        mv[e["boat"]] += 1; dest[(e["boat"], e["course"])] += 1
    races_moved_by[len(movers)] += 1
print("\n枠なり以外", n_ot, "レース。内側へ動いた艇の号艇別", sorted(mv.items()), "合計", sum(mv.values()))
print("  号艇→コース 上位", dest.most_common(10))
print("  1レースで内側へ動いた艇数", sorted(races_moved_by.items()))

names = {}
cv, pv = defaultdict(list), defaultdict(list)
for r in cur:
    cv[r["jcd"]].append(r); names[r["jcd"]] = r["venue"]
for r in prv:
    pv[r["jcd"]].append(r)
rows = [(j, names[j], agg(cv[j]), agg(pv[j])) for j in sorted(cv)]
rows.sort(key=lambda x: (-x[2]["waku"], x[0]))
prev_rank = {}
srt = sorted(rows, key=lambda x: -x[3]["waku"])
for i, x in enumerate(srt):
    prev_rank[x[0]] = 1 + sum(1 for y in srt if y[3]["waku"] > x[3]["waku"])
cur_rank = {x[0]: 1 + sum(1 for y in rows if y[2]["waku"] > x[2]["waku"]) for x in rows}

print("\n順位 jcd 場 | 枠なり率(n) 進入固定数 固定除く率(n) 1号艇1コース率 | 1C1着率 全体/枠なり/以外(n) | 前年 枠なり率 順位 差")
for j, nm, a, b in rows:
    print(f"{cur_rank[j]:2d} {j} {nm} | {a['waku']}({a['n']}) fix{a['fixed']} {a['waku_nf']}({a['n_nf']}) {a['b1c1']} | "
          f"{a['c1_all'][0]}/{a['c1_w'][0]}/{a['c1_o'][0]}({a['c1_o'][1]}) | {b['waku']}({b['n']}) {prev_rank[j]}位 {a['waku']-b['waku']:+.1f}")

print("\n枠なり以外が300レース以上の場:1コース1着率 枠なり vs 以外、3連単中央値・万舟率")
for j, nm, a, b in sorted(rows, key=lambda x: (x[2]['c1_o'][0] or 0) - (x[2]['c1_w'][0] or 0)):
    if a["n_o"] >= 300:
        print(f" {nm} 以外{a['n_o']} 1C {a['c1_w'][0]}→{a['c1_o'][0]} 差{(a['c1_o'][0]-a['c1_w'][0]):+.1f} | 中央値 {a['pay_w'][0]}→{a['pay_o'][0]} 万舟 {a['pay_w'][1]}→{a['pay_o'][1]}")
print("枠なり以外300未満:", [(nm, a["n_o"], a["c1_w"][0], a["c1_o"][0]) for j, nm, a, b in rows if a["n_o"] < 300])

xs = [a["waku"] for _, _, a, _ in rows]; ys = [a["c1_all"][0] for _, _, a, _ in rows]
mx, my = statistics.mean(xs), statistics.mean(ys)
rr = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** .5
print("\n枠なり率と1コース1着率の相関 r =", round(rr, 2))
up = sum(a["waku"] > b["waku"] for _, _, a, b in rows); dn = sum(a["waku"] < b["waku"] for _, _, a, b in rows)
print("前年より上がった", up, "下がった", dn)
print("n範囲 直近", min(a["n"] for *_, a, b in rows), max(a["n"] for *_, a, b in rows),
      "前年", min(b["n"] for *_, b in rows), max(b["n"] for *_, b in rows))
print("進入固定のある場", [(nm, a["fixed"]) for j, nm, a, b in rows if a["fixed"]])

fx = [x for x in full(cur) if "進入固定" in x[0]["race_type"]]
print("進入固定レース(直近)", len(fx), "うち枠なり", sum(x[2] for x in fx), pct(sum(x[2] for x in fx), len(fx)))
print("6艇そろわないレース(直近)", len(cur) - A["n"])
sub = [(a["waku"], a["c1_o"][0] - a["c1_w"][0]) for _, _, a, _ in rows if a["n_o"] >= 300]
print("枠なり以外300以上の場数", len(sub), " 枠なり率と1C1着率差(以外-枠なり)の相関 r =",
      round(statistics.correlation([x for x, _ in sub], [y for _, y in sub]), 2))
