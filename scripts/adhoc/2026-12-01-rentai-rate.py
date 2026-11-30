"""解説「2連対率・3連対率とは」用:直近1年(boat_stats.py と同じ期間)の
コース別 着順分布(1〜6着・着外)、1着率/2連対率/3連対率と合計、
2着率・3着率単独、場別の1コース2連対率・3連対率と6コース3連対率の順位、
1着率順位と2連対率順位のずれ"""
import os, sys
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct
from boat_parse import JCD

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = [r for r in races if r["date"] >= since]
es = [e for e in entries if e["date"] >= since and e["course"]]
print("期間", since, "〜", last, "レース", len(rs), "コースのある出走", len(es))

def table(ents):
    n = Counter(); fin = defaultdict(Counter)
    for e in ents:
        c = int(float(e["course"])); n[c] += 1
        f = e["finish"]
        fin[c][int(f) if f.isdigit() else "他"] += 1
    return n, fin

n, fin = table(es)
print("\n=== コース別 着順分布 (%)  分母=そのコースの全出走(F・欠場等含む、boat_stats.pyと同じ)")
tot = Counter()
for c in range(1, 7):
    row = [pct(fin[c][k], n[c]) for k in (1, 2, 3, 4, 5, 6, "他")]
    w = pct(fin[c][1], n[c]); t2 = pct(fin[c][1] + fin[c][2], n[c]); t3 = pct(fin[c][1] + fin[c][2] + fin[c][3], n[c])
    tot["w"] += w; tot["t2"] += t2; tot["t3"] += t3
    print(f" {c}コース n={n[c]} 1着{row[0]} 2着{row[1]} 3着{row[2]} 4着{row[3]} 5着{row[4]} 6着{row[5]} 他{row[6]} | 1着率{w} 2連対率{t2} 3連対率{t3} | 2連対-1着={round(t2-w,1)} 着外(4着以下+他)={round(100-t3,1)}")
print(f" 合計: 1着率{round(tot['w'],1)} 2連対率{round(tot['t2'],1)} 3連対率{round(tot['t3'],1)}")
print(" 2着の多い順:", sorted(range(1, 7), key=lambda c: -fin[c][2] / n[c]))
# 2着になった艇のコース構成
s2 = sum(fin[c][2] for c in range(1, 7))
print(" 2着艇のコース構成:", {c: pct(fin[c][2], s2) for c in range(1, 7)}, "n=", s2)
s1 = sum(fin[c][1] for c in range(1, 7))
print(" 1着艇のコース構成:", {c: pct(fin[c][1], s1) for c in range(1, 7)}, "n=", s1)
# 1着を逃したとき2着に残る割合(1コース)
for c in range(1, 7):
    notwin = n[c] - fin[c][1]
    print(f" {c}コースが1着を逃した{notwin}回のうち2着 {pct(fin[c][2], notwin)}%")

print("\n=== 場別 1コース1着率・2連対率・3連対率、6コース3連対率")
rows = []
for jcd in sorted(JCD):
    ev = [e for e in es if e["jcd"] == jcd]
    if not ev:
        continue
    nn, ff = table(ev)
    rows.append({"jcd": jcd, "name": JCD[jcd], "n1": nn[1],
                 "c1w": pct(ff[1][1], nn[1]), "c1t2": pct(ff[1][1] + ff[1][2], nn[1]),
                 "c1t3": pct(ff[1][1] + ff[1][2] + ff[1][3], nn[1]),
                 "n6": nn[6], "c6t3": pct(ff[6][1] + ff[6][2] + ff[6][3], nn[6]),
                 "c2t2": pct(ff[2][1] + ff[2][2], nn[2]), "n2": nn[2]})
for key in ("c1w", "c1t2", "c1t3", "c6t3", "c2t2"):
    srt = sorted(rows, key=lambda r: -r[key])
    for i, r in enumerate(srt):
        r["rank_" + key] = i + 1
for r in sorted(rows, key=lambda r: -r["c1t2"]):
    print(f" {r['jcd']} {r['name']}: 1C n={r['n1']} 1着{r['c1w']}({r['rank_c1w']}位) 2連対{r['c1t2']}({r['rank_c1t2']}位) 3連対{r['c1t3']}({r['rank_c1t3']}位) "
          f"| 2C 2連対{r['c2t2']}({r['rank_c2t2']}位 n={r['n2']}) | 6C n={r['n6']} 3連対{r['c6t3']}({r['rank_c6t3']}位)")
ds = sorted(rows, key=lambda r: -abs(r["rank_c1w"] - r["rank_c1t2"]))[:5]
print(" 1着率順位と2連対率順位の差が大きい場:", [(r["name"], r["rank_c1w"], r["rank_c1t2"]) for r in ds])
