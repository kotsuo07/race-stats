"""解説記事「フライング(F)と出遅れ(L)」用:直近1年(boat_stats.py と同じ期間)の
F・L の発生件数と発生率、F艇の進入コース・Fの幅(0秒より何秒早かったか)、場別・季節別・レース種別のF発生率、
Fが出たレースと出なかったレースの1コース1着率・3連単配当。比較用に年別のF発生率(全期間)も出す。"""
import os, sys, statistics
from collections import Counter, defaultdict
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
rs = {(r["date"], r["jcd"], r["rno"]): r for r in races if r["date"] >= since}
N = len(rs)
print("期間", since, "〜", last, "レース", N)

es = [e for e in entries if e["date"] >= since and (e["date"], e["jcd"], e["rno"]) in rs]
is_f = lambda e: e["finish"] == "F" or e["flying"] == "1"
is_l = lambda e: e["finish"].startswith("L")
f_ent = [e for e in es if is_f(e)]
l_ent = [e for e in es if is_l(e)]
f_races = {(e["date"], e["jcd"], e["rno"]) for e in f_ent}
l_races = {(e["date"], e["jcd"], e["rno"]) for e in l_ent}
print(f"\n出走 {len(es)} / F艇 {len(f_ent)} ({pct(len(f_ent), len(es), 2)}%) / L艇 {len(l_ent)} ({pct(len(l_ent), len(es), 2)}%)")
print(f"Fが出たレース {len(f_races)} ({pct(len(f_races), N, 2)}%) 1000レースあたり {round(1000*len(f_races)/N, 1)}")
print(f"Lが出たレース {len(l_races)} ({pct(len(l_races), N, 2)}%)")
fc = Counter((e["date"], e["jcd"], e["rno"]) for e in f_ent)
print("1レースのF艇数の内訳:", dict(sorted(Counter(fc.values()).items())))
print("Lの記号内訳:", dict(Counter(e["finish"] for e in l_ent)))

print("\n=== F艇の進入コース (コース別出走数に対するF率)")
nc = Counter(e["course"] for e in es if e["course"])
fcnt = Counter(e["course"] for e in f_ent)
for c in "123456":
    print(f"  {c}コース: F {fcnt[c]} 件 (F艇全体の{pct(fcnt[c], len(f_ent))}%) 出走{nc[c]} F率 {pct(fcnt[c], nc[c], 2)}%")
print("  コース不明:", fcnt[""])

print("\n=== Fの幅(記録上 0秒より何秒早かったか)")
st = Counter(e["st"] for e in f_ent)
nst = sum(st.values())
for k, v in sorted(st.items()):
    print(f"  {k}: {v} {pct(v, nst)}%")
small = sum(v for k, v in st.items() if k in ("0.01", "0.02"))
print(f"  0.01〜0.02秒: {small} {pct(small, nst)}%")

print("\n=== 場別 Fが出たレースの割合")
vn = Counter(r["venue"] for r in rs.values())
vf = Counter(rs[k]["venue"] for k in f_races)
rows = sorted(((pct(vf[v], vn[v], 2), v, vf[v], vn[v]) for v in vn), reverse=True)
for i, (p, v, a, b) in enumerate(rows, 1):
    print(f"  {i:2d} {v}: {a}/{b} {p}%")

print("\n=== 季節別 (12〜2月=冬, 3〜5=春, 6〜8=夏, 9〜11=秋)")
season = lambda d: {12: "冬", 1: "冬", 2: "冬", 3: "春", 4: "春", 5: "春", 6: "夏", 7: "夏", 8: "夏"}.get(int(d[5:7]), "秋")
sn = Counter(season(k[0]) for k in rs)
sf = Counter(season(k[0]) for k in f_races)
for s in "春夏秋冬":
    print(f"  {s}: {sf[s]}/{sn[s]} {pct(sf[s], sn[s], 2)}%")

print("\n=== レース種別 (レース数300以上)")
tn = Counter(r["race_type"] for r in rs.values())
tf = Counter(rs[k]["race_type"] for k in f_races)
for t, n in tn.most_common():
    if n >= 300:
        print(f"  {t}: {tf[t]}/{n} {pct(tf[t], n, 2)}%")
fin = [t for t in tn if "優勝" in t]
a = sum(tf[t] for t in fin); b = sum(tn[t] for t in fin)
print(f"  優勝戦系({fin}): {a}/{b} {pct(a, b, 2)}%")

print("\n=== Fが出たレース/出なかったレース")
c1win = {}
for e in es:
    if e["course"] == "1":
        c1win[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"
c1f = {(e["date"], e["jcd"], e["rno"]) for e in f_ent if e["course"] == "1"}
for lab, keys in (("Fあり", f_races), ("Fなし", set(rs) - f_races),
                  ("Fあり(1コース以外がF)", f_races - c1f), ("Fあり(1コースがF)", c1f)):
    w = [c1win[k] for k in keys if k in c1win]
    tri = [int(rs[k]["tri_pay"]) for k in keys if rs[k]["tri_pay"]]
    print(f"  {lab}: レース{len(keys)} 1コース1着率 {pct(sum(w), len(w))}% (n={len(w)}) "
          f"3連単中央値 {round(statistics.median(tri)) if tri else None} 万舟率 {pct(sum(1 for x in tri if x >= 10000), len(tri))}% (n={len(tri)})")
kim = Counter(rs[k]["kimarite"] for k in f_races - c1f)
print("  Fあり(1コース以外がF)の決まり手:", {k: pct(v, sum(kim.values())) for k, v in kim.most_common()})

print("\n=== 年別 Fが出たレースの割合(全期間)")
yr = Counter(r["date"][:4] for r in races)
allf = {(e["date"], e["jcd"], e["rno"]) for e in entries if is_f(e)}
yf = Counter(k[0][:4] for k in allf)
for y in sorted(yr):
    print(f"  {y}: {yf[y]}/{yr[y]} {pct(yf[y], yr[y], 2)}% (期間 {min(r['date'] for r in races if r['date'][:4]==y)}〜{max(r['date'] for r in races if r['date'][:4]==y)})")
