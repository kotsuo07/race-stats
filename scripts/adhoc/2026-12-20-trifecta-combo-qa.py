"""Q&A「3連単で一番多い組み合わせ(出目)は?」用:直近1年(boat_stats.py と同じ期間)の
3連単の出目ランキング、1着艇番ごとの2着艇番、出現の少ない出目、出目別の配当中央値・人気中央値、
場別の1-2-3出現率、1-2-3が出たレースの枠なり進入率"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
from itertools import permutations
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races = load("races")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = [r for r in races if r["date"] >= since]
print("期間", since, "〜", last, "レース", len(rs))

ALL = {"-".join(map(str, p)) for p in permutations(range(1, 7), 3)}
valid = [r for r in rs if r["tri_combo"] in ALL]
n = len(valid)
print("3連単の出目が有効なレース", n, "(同着などで除外", len(rs) - n, ")")
cnt = Counter(r["tri_combo"] for r in valid)


def ival(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def pays(combo):
    return [ival(r["tri_pay"]) for r in valid if r["tri_combo"] == combo and ival(r["tri_pay"])]


def pops(combo):
    return [ival(r["tri_pop"]) for r in valid if r["tri_combo"] == combo and ival(r["tri_pop"])]


print("\n=== 出目ランキング 上位15")
cum = 0
for i, (c, k) in enumerate(cnt.most_common(15), 1):
    cum += k
    p = pays(c)
    po = pops(c)
    print(f"  {i}. {c}: {k} {pct(k, n)}% 累計{pct(cum, n)}% 配当中央値{round(statistics.median(p))} "
          f"人気中央値{statistics.median(po)}")
top10 = sum(k for _, k in cnt.most_common(10))
print("  上位10出目の合計", top10, pct(top10, n), "%")
print("  出現した出目の種類", len(cnt), "/ 120")

print("\n=== 1着艇番別(3連単の1着)")
head = Counter(r["tri_combo"][0] for r in valid)
for b in "123456":
    print(f"  {b}号艇1着: {head[b]} {pct(head[b], n)}%")

print("\n=== 1号艇1着のときの2着艇番")
h1 = [r for r in valid if r["tri_combo"][0] == "1"]
sec = Counter(r["tri_combo"][2] for r in h1)
for b in "23456":
    print(f"  1-{b}: {sec[b]} {pct(sec[b], len(h1))}% (分母{len(h1)})")

print("\n=== 出現の少ない出目 下位10")
low = sorted(((cnt.get(c, 0), c) for c in ALL))
for k, c in low[:10]:
    p = pays(c)
    med = round(statistics.median(p)) if p else "-"
    mx = max(p) if p else "-"
    print(f"  {c}: {k} {pct(k, n, 2)}% 配当中央値{med} 最大{mx}")
print("  出現0の出目", [c for c in ALL if cnt.get(c, 0) == 0])
le20 = [c for c in ALL if cnt.get(c, 0) <= 20]
print("  20回以下の出目", len(le20))
s6 = sum(v for c, v in cnt.items() if c[0] == "6")
print("  6号艇1着の出目合計", s6, pct(s6, n), "%")

print("\n=== 出目の頻度の均等配分との比較")
print("  均等なら1出目あたり", round(n / 120, 1), "レース", pct(1, 120, 2), "%")

print("\n=== 場別 1-2-3 出現率")
by = defaultdict(list)
for r in valid:
    by[r["venue"]].append(r["tri_combo"])
rows = sorted(((pct(v.count("1-2-3"), len(v)), k, v.count("1-2-3"), len(v),
                Counter(v).most_common(1)[0]) for k, v in by.items()), reverse=True)
for i, (p, k, c, m, mc) in enumerate(rows, 1):
    print(f"  {i}. {k}: {p}% ({c}/{m}) 最多出目 {mc[0]} {pct(mc[1], m)}%")

print("\n=== 1-2-3 が出たレースのうち、1〜3号艇が1〜3コースどおりに進入していた割合")
ent = load("entries")
key = defaultdict(dict)
for e in ent:
    if e["date"] >= since:
        key[(e["date"], e["jcd"], e["rno"])][e["boat"]] = e["course"]
r123 = [r for r in valid if r["tri_combo"] == "1-2-3"]
ok = tot = 0
for r in r123:
    d = key.get((r["date"], r["jcd"], r["rno"]))
    if not d or not all(d.get(b) for b in "123"):
        continue
    tot += 1
    if d["1"] == "1" and d["2"] == "2" and d["3"] == "3":
        ok += 1
print(f"  {ok}/{tot} {pct(ok, tot)}%")
