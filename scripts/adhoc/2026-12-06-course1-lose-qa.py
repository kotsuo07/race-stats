"""Q&A「1コースが負けるとき、何が起きている?」用:直近1年(boat_stats.py と同じ期間)の
1コース艇の着順の内訳、1コースが負けたレースの1着コース・決まり手・配当(3連単・2連単)・1番人気決着率、
1コースが2着/3着/着外のときの配当、1コースの着順別の万舟率"""
import os, sys, statistics
from collections import Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = {(r["date"], r["jcd"], r["rno"]): r for r in races if r["date"] >= since}
print("期間", since, "〜", last, "レース", len(rs))

c1fin = {}       # race -> 1コース艇の着順
win_course = {}  # race -> 1着艇の進入コース
for e in entries:
    if e["date"] < since:
        continue
    k = (e["date"], e["jcd"], e["rno"])
    if e["course"] == "1":
        c1fin[k] = e["finish"]
    if e["finish"] == "1" and e["course"]:
        win_course[k] = int(e["course"])

n = len(c1fin)
print("\n=== 1コース艇の着順の内訳 (1コース艇のいたレース", n, ")")
cnt = Counter(f if f in "123456" and f else "その他" for f in c1fin.values())
for f in ["1", "2", "3", "4", "5", "6", "その他"]:
    print(f"  {f}着: {cnt[f]} {pct(cnt[f], n)}%")
other = Counter(f for f in c1fin.values() if f not in list("123456"))
print("  その他の内訳:", dict(other))
lose = [k for k, f in c1fin.items() if f != "1"]
nl = len(lose)
print(f"  1コースが1着以外: {nl} {pct(nl, n)}%")
for lab, keys in (("2着", "2"), ("3着", "3"), ("4〜6着", "456")):
    c = sum(1 for k in lose if c1fin[k] in list(keys))
    print(f"  負けたうち{lab}: {c} {pct(c, nl)}%")
c = sum(1 for k in lose if c1fin[k] not in list("23"))
print(f"  負けたうち3着以内に残れなかった(4着以下・F等含む): {c} {pct(c, nl)}%")

print("\n=== 1コースが負けたレースの1着コース")
wc = Counter(win_course[k] for k in lose if k in win_course)
tw = sum(wc.values())
for c in range(2, 7):
    print(f"  {c}コース: {wc[c]} {pct(wc[c], tw)}%")
print("  1着コース判明", tw)

print("\n=== 1コースが負けたレースの決まり手")
km = Counter(rs[k]["kimarite"] for k in lose if k in rs and rs[k]["kimarite"])
tk = sum(km.values())
for name, v in km.most_common():
    print(f"  {name}: {v} {pct(v, tk)}%")
print("  決まり手あり", tk)


def pay(keys, label):
    tri = [int(rs[k]["tri_pay"]) for k in keys if k in rs and rs[k]["tri_pay"]]
    ex = [int(rs[k]["ex_pay"]) for k in keys if k in rs and rs[k]["ex_pay"]]
    pops = [int(rs[k]["tri_pop"]) for k in keys if k in rs and rs[k]["tri_pop"]]
    print(f"  {label}: レース{len(keys)} 3連単n{len(tri)} 中央値{round(statistics.median(tri))} "
          f"平均{round(statistics.mean(tri))} 万舟{pct(sum(1 for x in tri if x >= 10000), len(tri))}% "
          f"万舟件数{sum(1 for x in tri if x >= 10000)} 2連単n{len(ex)} 中央値{round(statistics.median(ex))} "
          f"3連単1番人気{pct(pops.count(1), len(pops))}% 人気中央値{statistics.median(pops)}")


print("\n=== 配当(1コースの着順別)")
win = [k for k, f in c1fin.items() if f == "1"]
pay(list(c1fin), "全体")
pay(win, "1コース1着")
pay(lose, "1コース1着以外")
pay([k for k in lose if c1fin[k] == "2"], "1コース2着")
pay([k for k in lose if c1fin[k] == "3"], "1コース3着")
pay([k for k in lose if c1fin[k] in list("456")], "1コース4〜6着")

print("\n=== 万舟のうち1コースが負けたレースの割合")
man = [k for k in c1fin if k in rs and rs[k]["tri_pay"] and int(rs[k]["tri_pay"]) >= 10000]
ml = sum(1 for k in man if c1fin[k] != "1")
print(f"  万舟{len(man)} うち1コース1着以外 {ml} {pct(ml, len(man))}%")

print("\n=== 1コースが負けたとき、1着コース別の1コースの着順")
for c in range(2, 7):
    ks = [k for k in lose if win_course.get(k) == c]
    cc = Counter(c1fin[k] for k in ks)
    print(f"  {c}コース1着 n={len(ks)}: 1コース2着 {pct(cc['2'], len(ks))}% 3着 {pct(cc['3'], len(ks))}% "
          f"4着以下等 {pct(len(ks) - cc['2'] - cc['3'], len(ks))}%")
