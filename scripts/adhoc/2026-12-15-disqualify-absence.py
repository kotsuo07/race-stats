"""解説記事「失格(S)と欠場(K)」用:直近1年(boat_stats.py と同じ期間)の
着順記号の内訳、S・K の発生件数と発生率、進入コース別のS率、風速・波高別のS発生率、場別のS発生率、
Sが出たレース/F・L・K・Sがどれも出なかったレースの1コース1着率・決まり手「恵まれ」の割合・3連単配当。"""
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
key = lambda e: (e["date"], e["jcd"], e["rno"])
es = [e for e in entries if e["date"] >= since and key(e) in rs]
print("出走エントリー", len(es))

print("\n=== 着順の記号の内訳(数字以外)")
cnt = Counter(e["finish"] for e in es if not (e["finish"].isdigit() and e["finish"] != "0"))
for k, v in cnt.most_common():
    print(f" {k}: {v} ({pct(v, len(es), 2)}%)")

is_s = lambda e: e["finish"].startswith("S")
is_k = lambda e: e["finish"].startswith("K")
is_f = lambda e: e["finish"] == "F" or e["flying"] == "1"
is_l = lambda e: e["finish"].startswith("L")
s_ent = [e for e in es if is_s(e)]
k_ent = [e for e in es if is_k(e)]
s_r = {key(e) for e in s_ent}
k_r = {key(e) for e in k_ent}
any_r = {key(e) for e in es if is_s(e) or is_k(e) or is_f(e) or is_l(e)}
print(f"\nS艇 {len(s_ent)} ({pct(len(s_ent), len(es), 2)}%) / Sが出たレース {len(s_r)} ({pct(len(s_r), N, 2)}%) 1000レースあたり {round(1000*len(s_r)/N, 1)}")
print(f"K艇 {len(k_ent)} ({pct(len(k_ent), len(es), 2)}%) / Kが出たレース {len(k_r)} ({pct(len(k_r), N, 2)}%)")
print(f"F・L・K・S のいずれかが出たレース {len(any_r)} ({pct(len(any_r), N, 2)}%)")
print("1レースのS艇数の内訳:", dict(sorted(Counter(Counter(key(e) for e in s_ent).values()).items())))
print("K艇の進入コース記録あり:", sum(1 for e in k_ent if e["course"]), "/", len(k_ent))

print("\n=== 進入コース別 S率(出走に占めるS艇の割合)")
n_c, s_c = Counter(), Counter()
for e in es:
    if not e["course"]:
        continue
    c = int(float(e["course"]))
    n_c[c] += 1
    s_c[c] += is_s(e)
for c in range(1, 7):
    print(f" {c}コース S {s_c[c]} / {n_c[c]} = {pct(s_c[c], n_c[c], 2)}%")
print(" S艇のうちコース記録あり:", sum(s_c.values()), "/", len(s_ent))

def wind_band(r):
    w = int(r["wind_m"]) if r["wind_m"] else None
    if w is None: return None
    return "0〜2m" if w <= 2 else "3〜4m" if w <= 4 else "5m以上"
def wave_band(r):
    w = int(r["wave_cm"]) if r["wave_cm"] else None
    if w is None: return None
    return "0〜2cm" if w <= 2 else "3〜4cm" if w <= 4 else "5cm以上"
for lab, f, order in (("風速", wind_band, ["0〜2m", "3〜4m", "5m以上"]), ("波高", wave_band, ["0〜2cm", "3〜4cm", "5cm以上"])):
    print(f"\n=== {lab}別 Sが出たレースの割合")
    n, s = Counter(), Counter()
    for k, r in rs.items():
        b = f(r)
        if b is None: continue
        n[b] += 1
        s[b] += k in s_r
    for b in order:
        print(f" {b}: {s[b]} / {n[b]} = {pct(s[b], n[b], 2)}%")

print("\n=== 場別 Sが出たレースの割合(上位・下位)")
n, s = Counter(), Counter()
for k, r in rs.items():
    n[r["venue"]] += 1
    s[r["venue"]] += k in s_r
rows = sorted(n, key=lambda v: -s[v] / n[v])
for v in rows:
    print(f" {v}: {s[v]} / {n[v]} = {pct(s[v], n[v], 2)}%")

print("\n=== レース結果の比較")
def summary(keys, lab):
    tri = [int(rs[k]["tri_pay"]) for k in keys if rs[k]["tri_pay"]]
    c1w = 0; c1n = 0
    for e in es:
        if key(e) in keys and e["course"] and int(float(e["course"])) == 1:
            c1n += 1; c1w += e["finish"] == "1"
    km = Counter(rs[k]["kimarite"] for k in keys)
    print(f" {lab}: レース {len(keys)} / 1コース1着率 {pct(c1w, c1n)}% (n={c1n}) / 恵まれ {pct(km['恵まれ'], len(keys))}% "
          f"/ 3連単中央値 {round(statistics.median(tri)) if tri else None}円 / 万舟率 {pct(sum(x >= 10000 for x in tri), len(tri))}% (n={len(tri)})")
summary(s_r, "Sが出たレース")
summary(set(rs) - any_r, "F・L・K・Sなし")
summary(k_r, "Kが出たレース")

print("\n=== 恵まれ の内訳")
megu = {k for k, r in rs.items() if r["kimarite"] == "恵まれ"}
print(f" 恵まれ {len(megu)} レース, うちSが出たレース {len(megu & s_r)} ({pct(len(megu & s_r), len(megu))}%), F・L・K・Sいずれか {len(megu & any_r)} ({pct(len(megu & any_r), len(megu))}%)")
print(f" Sが出たレースのうち1コースがS: {len({key(e) for e in s_ent if e['course'] and int(float(e['course']))==1})}")
