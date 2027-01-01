"""先週(2026-12-21〜12-27)の振り返り:レース数、1コース1着率(直近1年・前年同週との比較)、
日別の1コース1着率、3連単の中央値・万舟率、高配当トップ10、決まり手、場別1コース1着率"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct, KIMARITE

WS, WE = "2026-12-21", "2026-12-27"
PS, PE = "2025-12-22", "2025-12-28"  # 前年同週(月〜日)
YS, YE = "2025-12-21", "2026-12-20"  # 先週より前の1年(比較用の平常値)

races, entries = load("races"), load("entries")
print("データ最終日", max(r["date"] for r in races))

def c1(es):
    c = [e for e in es if e["course"] == "1"]
    return sum(e["finish"] == "1" for e in c), len(c)

def pay(rs):
    tri = [int(r["tri_pay"]) for r in rs if r["tri_pay"]]
    pops = [int(r["tri_pop"]) for r in rs if r["tri_pop"]]
    return {"tri_n": len(tri), "median": round(statistics.median(tri)), "mean": round(statistics.mean(tri)),
            "manshu": sum(x >= 10000 for x in tri), "manshu_pct": pct(sum(x >= 10000 for x in tri), len(tri)),
            "10man": sum(x >= 100000 for x in tri), "pop1_pct": pct(sum(p == 1 for p in pops), len(pops))}

def kim(rs):
    k = Counter(r["kimarite"] for r in rs if r["kimarite"])
    t = sum(k.values())
    return {x: pct(k[x], t) for x in KIMARITE}, t

for lab, s, e in [("先週", WS, WE), ("前年同週", PS, PE), ("直前1年", YS, YE), ("前週", "2026-12-14", "2026-12-20")]:
    rs = [r for r in races if s <= r["date"] <= e]
    es = [x for x in entries if s <= x["date"] <= e]
    w, n = c1(es)
    print(f"\n=== {lab} {s}〜{e} レース{len(rs)} 開催日x場 {len({(r['date'], r['jcd']) for r in rs})}"
          f" 場数{len({r['jcd'] for r in rs})}")
    print(" 1コース1着率", pct(w, n), f"({w}/{n})")
    print(" 3連単", pay(rs))
    print(" 決まり手", kim(rs))

wk = [r for r in races if WS <= r["date"] <= WE]
wke = [x for x in entries if WS <= x["date"] <= WE]
print("\n=== 先週 日別")
for d in sorted({r["date"] for r in wk}):
    rs = [r for r in wk if r["date"] == d]
    w, n = c1([x for x in wke if x["date"] == d])
    p = pay(rs)
    print(f" {d} レース{len(rs)} 場{len({r['jcd'] for r in rs})} 1C {pct(w, n)} ({w}/{n}) 万舟{p['manshu']} ({p['manshu_pct']}%) 中央値{p['median']}")

print("\n=== 先週 3連単高配当トップ10")
ent = defaultdict(dict)
for x in wke:
    ent[(x["date"], x["jcd"], x["rno"])][x["boat"]] = x
top = sorted([r for r in wk if r["tri_pay"]], key=lambda r: -int(r["tri_pay"]))[:10]
for r in top:
    ee = ent[(r["date"], r["jcd"], r["rno"])]
    win = [x for x in ee.values() if x["finish"] == "1"]
    wc = win[0]["course"] if win else "?"
    b1 = ee.get("1", {})
    print(f" {r['date']} {r['venue']} {r['rno']}R {r['race_type']} 3連単{r['tri_combo']} {int(r['tri_pay']):,}円 "
          f"{r['tri_pop']}番人気 決まり手{r['kimarite']} 1着進入{wc}C 1号艇着順{b1.get('finish')} "
          f"風{r['wind_m']}m 波{r['wave_cm']}cm 天候{r['weather']}")

print("\n=== 先週 場別 1コース1着率(全レース数)")
rows = []
for j in sorted({r["jcd"] for r in wk}):
    rs = [r for r in wk if r["jcd"] == j]
    w, n = c1([x for x in wke if x["jcd"] == j])
    yr = c1([x for x in entries if YS <= x["date"] <= YE and x["jcd"] == j])
    p = pay(rs)
    rows.append((pct(w, n), rs[0]["venue"], j, w, n, pct(*yr), yr[1], p["manshu"], p["manshu_pct"]))
for r in sorted(rows, reverse=True):
    print(f" {r[1]}({r[2]}) 先週{r[0]}% ({r[3]}/{r[4]}) 直前1年{r[5]}% (n={r[6]}) 差{round(r[0]-r[5],1)} 万舟{r[7]} ({r[8]}%)")

print("\n=== 先週 優勝戦")
for r in wk:
    if "優勝" in r["race_type"]:
        ee = ent[(r["date"], r["jcd"], r["rno"])]
        win = [x for x in ee.values() if x["finish"] == "1"]
        print(f" {r['date']} {r['venue']} {r['race_type']} 1着{win[0]['boat'] if win else '?'}号艇 進入{win[0]['course'] if win else '?'} "
              f"{r['kimarite']} 3連単{r['tri_combo']} {r['tri_pay']}円 {r['tri_pop']}番人気")

print("\n=== 先週 優勝戦のみ(準優勝戦を除く)集計")
fin = [r for r in wk if r["race_type"] == "優勝戦"]
c1w = 0
for r in fin:
    ee = ent[(r["date"], r["jcd"], r["rno"])]
    c1w += any(x["course"] == "1" and x["finish"] == "1" for x in ee.values())
print(f" 優勝戦 {len(fin)}レース うち1コース1着 {c1w} ({pct(c1w, len(fin))}%)")
print(" 3連単", pay(fin))

print("\n=== 先週 日別 風速5m以上・波高5cm以上の割合")
for d in sorted({r["date"] for r in wk}):
    rs = [r for r in wk if r["date"] == d]
    w5 = sum(1 for r in rs if r["wind_m"] and float(r["wind_m"]) >= 5)
    v5 = sum(1 for r in rs if r["wave_cm"] and float(r["wave_cm"]) >= 5)
    print(f" {d} 風5m以上 {w5}/{len(rs)} ({pct(w5, len(rs))}%) 波5cm以上 {v5}/{len(rs)} ({pct(v5, len(rs))}%) 場:{','.join(sorted({r['venue'] for r in rs}))}")

print("\n=== 追加: 先週の最高配当の位置づけ")
mx = max(int(r["tri_pay"]) for r in wk if r["tri_pay"])
allp = [r for r in races if r["tri_pay"]]
print(f" 全期間 {min(r['date'] for r in races)}〜{max(r['date'] for r in races)} 3連単払戻あり{len(allp)}レース")
print(" 先週最高", mx, "以上の件数(全期間)", sum(int(r["tri_pay"]) >= mx for r in allp))
yr = [r for r in allp if YS <= r["date"] <= WE]
print(f" {YS}〜{WE} {len(yr)}レース中 {mx}以上", sum(int(r["tri_pay"]) >= mx for r in yr))
for r in sorted(allp, key=lambda r: -int(r["tri_pay"]))[:5]:
    print("  ", r["date"], r["venue"], r["rno"], r["tri_combo"], r["tri_pay"], r["tri_pop"])

print("\n=== 追加: 先週 風速5m以上とそれ以外の1コース1着率")
idx = {(r["date"], r["jcd"], r["rno"]): r for r in wk}
for lab, f in [("風5m以上", lambda r: r["wind_m"] and float(r["wind_m"]) >= 5),
               ("風5m未満", lambda r: not (r["wind_m"] and float(r["wind_m"]) >= 5))]:
    keys = {k for k, r in idx.items() if f(r)}
    w, n = c1([x for x in wke if (x["date"], x["jcd"], x["rno"]) in keys])
    print(f" {lab} レース{len(keys)} 1C {pct(w, n)} ({w}/{n})")

print("\n=== 追加: 1コースが勝ったか否か別の万舟率(先週・直前1年)")
c1win = {(x["date"], x["jcd"], x["rno"]) for x in entries if x["course"] == "1" and x["finish"] == "1"}
for lab, s, e in [("先週", WS, WE), ("直前1年", YS, YE)]:
    rs = [r for r in races if s <= r["date"] <= e and r["tri_pay"]]
    for g, f in [("1コース1着", lambda r: (r["date"], r["jcd"], r["rno"]) in c1win),
                 ("1コース以外1着", lambda r: (r["date"], r["jcd"], r["rno"]) not in c1win)]:
        sub = [r for r in rs if f(r)]
        m = sum(int(r["tri_pay"]) >= 10000 for r in sub)
        med = round(statistics.median([int(r["tri_pay"]) for r in sub]))
        print(f" {lab} {g} {len(sub)}レース 万舟{m} ({pct(m, len(sub))}%) 中央値{med}")

print("\n=== 追加: 直前1年で先週最高配当以上の件数")
mx = max(int(r["tri_pay"]) for r in wk if r["tri_pay"])
yr = [r for r in races if YS <= r["date"] <= YE and r["tri_pay"]]
print(f" {YS}〜{YE} {len(yr)}レース中 {mx}円以上 {sum(int(r['tri_pay']) >= mx for r in yr)}")

print("\n=== 追加: 先週 10万円以上の件数と6コース(進入)1着数")
print(" 10万以上", sum(int(r["tri_pay"]) >= 100000 for r in wk if r["tri_pay"]))
w6 = sum(1 for x in wke if x["course"] == "6" and x["finish"] == "1")
n6 = sum(1 for x in wke if x["course"] == "6")
print(f" 6コース1着 {w6}/{n6} ({pct(w6, n6)}%)")
y6 = [x for x in entries if YS <= x["date"] <= YE and x["course"] == "6"]
print(f" 直前1年 6コース1着 {sum(x['finish']=='1' for x in y6)}/{len(y6)} ({pct(sum(x['finish']=='1' for x in y6), len(y6))}%)")

print("\n=== 追加: 先週 6コース(進入)1着のレース内訳")
c6 = [x for x in wke if x["course"] == "6" and x["finish"] == "1"]
rmap = {(r["date"], r["jcd"], r["rno"]): r for r in wk}
pays6 = [int(rmap[(x["date"], x["jcd"], x["rno"])]["tri_pay"]) for x in c6 if rmap[(x["date"], x["jcd"], x["rno"])]["tri_pay"]]
print(f" 6コース1着 {len(c6)}レース 3連単中央値 {round(statistics.median(pays6))} 万舟 {sum(p >= 10000 for p in pays6)}")
print(" 場別", Counter(rmap[(x['date'], x['jcd'], x['rno'])]['venue'] for x in c6).most_common())
print(" 決まり手", Counter(rmap[(x['date'], x['jcd'], x['rno'])]['kimarite'] for x in c6).most_common())
print(" トップ10のうち6コース1着", sum(1 for r in top if any(x['course'] == '6' and x['finish'] == '1' for x in ent[(r['date'], r['jcd'], r['rno'])].values())))
# 直前1年の週平均
yrs = [x for x in entries if YS <= x["date"] <= YE and x["course"] == "6" and x["finish"] == "1"]
print(f" 直前1年 6コース1着 {len(yrs)} 件 / 52週 = {round(len(yrs)/52.14, 1)} 件/週")


print("\n=== 追加: 風速5m以上/未満の1コース1着率・万舟率(先週・直前1年)")
def wind_split(rs_all, es_all):
    rmap2 = {(r["date"], r["jcd"], r["rno"]): r for r in rs_all}
    for lab, f in [("風5m以上", lambda r: r["wind_m"] and float(r["wind_m"]) >= 5),
                   ("風5m未満", lambda r: not (r["wind_m"] and float(r["wind_m"]) >= 5))]:
        keys = {k for k, r in rmap2.items() if f(r)}
        w, n = c1([x for x in es_all if (x["date"], x["jcd"], x["rno"]) in keys])
        ms = [int(rmap2[k]["tri_pay"]) for k in keys if rmap2[k]["tri_pay"]]
        m = sum(p >= 10000 for p in ms)
        print(f"  {lab} レース{len(keys)} 1C {pct(w, n)} ({w}/{n}) 万舟{m}/{len(ms)} ({pct(m, len(ms))}%) 中央値{round(statistics.median(ms))}")
print(" 先週"); wind_split(wk, wke)
yrr = [r for r in races if YS <= r["date"] <= YE]
yre = [x for x in entries if YS <= x["date"] <= YE]
print(" 直前1年"); wind_split(yrr, yre)

print("\n=== 追加: 直前1年 3連単10万円以上の週平均")
n10 = sum(int(r["tri_pay"]) >= 100000 for r in yrr if r["tri_pay"])
print(f" {n10}件 / 52.14週 = {round(n10/52.14, 1)} 件/週")

print("\n=== 追加: 先週 枠なり以外(艇番と進入コースが違う艇がいた)レース数")
diff = {(x["date"], x["jcd"], x["rno"]) for x in wke if x["course"] and x["boat"] != x["course"]}
print(f" {len(diff)}/{len(wk)} ({pct(len(diff), len(wk))}%)")
diffy = {(x["date"], x["jcd"], x["rno"]) for x in yre if x["course"] and x["boat"] != x["course"]}
print(f" 直前1年 {len(diffy)}/{len(yrr)} ({pct(len(diffy), len(yrr))}%)")

print("\n=== 追加: 先週 日別 風5m以上レースの1C率と最大風速")
for d in sorted({r["date"] for r in wk}):
    keys = {(r["date"], r["jcd"], r["rno"]) for r in wk if r["date"] == d and r["wind_m"] and float(r["wind_m"]) >= 5}
    w, n = c1([x for x in wke if (x["date"], x["jcd"], x["rno"]) in keys])
    print(f" {d} 風5m以上{len(keys)} 1C {pct(w, n) if n else '-'} ({w}/{n})")
mxw = max(float(r["wind_m"]) for r in wk if r["wind_m"])
print(" 先週最大風速", mxw, [(r["date"], r["venue"], r["rno"]) for r in wk if r["wind_m"] and float(r["wind_m"]) == mxw])
print(" 風5m以上 場別", Counter(r["venue"] for r in wk if r["wind_m"] and float(r["wind_m"]) >= 5).most_common(8))

print("\n=== 追加: 場別の詳細(先週全場)")
for v in sorted({r["jcd"] for r in wk}):
    rs = [r for r in wk if r["jcd"] == v]
    es = [x for x in wke if x["jcd"] == v]
    days = sorted({r["date"] for r in rs})
    win = Counter(x["course"] for x in es if x["finish"] == "1")
    k = Counter(r["kimarite"] for r in rs)
    perday = []
    for d in days:
        w, n = c1([x for x in es if x["date"] == d])
        perday.append(f"{d[5:]}:{w}/{n}")
    print(f" {rs[0]['venue']}({v}) {len(days)}日 {len(rs)}R 1着進入{sorted(win.items())} 決まり手{k.most_common()} {' '.join(perday)}")

print("\n=== 追加: トップ10の進入詳細(枠なりか)")
for r in top:
    ee = ent[(r["date"], r["jcd"], r["rno"])]
    print(f" {r['date']} {r['venue']} {r['rno']}R", sorted((x["course"], x["boat"], x["finish"]) for x in ee.values()))

print("\n=== 追加: 2026-12-01〜 1C率(月初からの流れ)")
for lab, s, e in [("12/1-12/27", "2026-12-01", "2026-12-27"), ("前年12/1-12/27", "2025-12-01", "2025-12-27")]:
    w, n = c1([x for x in entries if s <= x["date"] <= e])
    print(f" {lab} {pct(w, n)} ({w}/{n})")

print("\n=== 追加(1/2): 直前1年の週ごと(月〜日)1コース1着率の分布と先週の位置")
d0 = date(2025, 12, 22)  # 直前1年の範囲に入る最初の月曜
wk_rates = []
while d0 + timedelta(days=6) <= date(2026, 12, 20):
    s, e = d0.isoformat(), (d0 + timedelta(days=6)).isoformat()
    w, n = c1([x for x in entries if s <= x["date"] <= e])
    if n:
        wk_rates.append((round(100 * w / n, 1), s, n))
    d0 += timedelta(days=7)
w, n = c1(wke)
cur = round(100 * w / n, 1)
print(f" 週数 {len(wk_rates)} 先週{cur}% 以上の週 {sum(r[0] >= cur for r in wk_rates)}")
print(" 上位5週", sorted(wk_rates, reverse=True)[:5])
print(" 最小", min(wk_rates), "中央値", statistics.median(r[0] for r in wk_rates))

print("\n=== 追加(1/2): 先週の決まり手件数")
print(" ", Counter(r["kimarite"] for r in wk).most_common())


print("\n=== 追加(1/2): 先週 失格(S)を含むレース数")
for lab, es in [("先週", wke), ("直前1年", yre)]:
    keysS = {(x["date"], x["jcd"], x["rno"]) for x in es if x["finish"].startswith("S")}
    nr = len({(x["date"], x["jcd"], x["rno"]) for x in es})
    print(f" {lab} 失格を含むレース {len(keysS)}/{nr} ({pct(len(keysS), nr)}%)")

print("\n=== 追加(1/2): 先週トップ3の全艇")
for r in top[:3]:
    print(f" {r['date']} {r['venue']} {r['rno']}R {r['race_type']}")
    for x in sorted(ent[(r["date"], r["jcd"], r["rno"])].values(), key=lambda x: x["boat"]):
        print(f"  {x['boat']}号艇 進入{x['course']} 着{x['finish']} ST{x['st']} F{x['flying']}")

print("\n=== 追加(1/2): 優勝戦+GP優勝戦(準優勝戦を除く、race_typeが『優勝戦』で終わるもの)")
fin2 = [r for r in wk if r["race_type"].endswith("優勝戦") and "準" not in r["race_type"]]
w = sum(any(x["course"] == "1" and x["finish"] == "1" for x in ent[(r["date"], r["jcd"], r["rno"])].values()) for r in fin2)
print(f" {len(fin2)}レース 1コース1着 {w} ({pct(w, len(fin2))}%) 種別{Counter(r['race_type'] for r in fin2)}")
print(" 3連単", pay(fin2))
for r in wk:
    if r["race_type"].startswith("GP"):
        print(" GP系", r["date"], r["venue"], r["rno"], r["race_type"], r["kimarite"], r["tri_combo"], r["tri_pay"], r["tri_pop"])
print("\n=== 追加(1/2): 12/26・12/27 場別1C・風5m以上件数")
for d in ["2026-12-26", "2026-12-27"]:
    for j in sorted({r["jcd"] for r in wk if r["date"] == d}):
        rs = [r for r in wk if r["date"] == d and r["jcd"] == j]
        w, n = c1([x for x in wke if x["date"] == d and x["jcd"] == j])
        w5 = [r for r in rs if r["wind_m"] and float(r["wind_m"]) >= 5]
        k5 = {(r["date"], r["jcd"], r["rno"]) for r in w5}
        ww, nn = c1([x for x in wke if (x["date"], x["jcd"], x["rno"]) in k5])
        print(f" {d} {rs[0]['venue']}({j}) 1C {w}/{n} 風5m以上{len(w5)}R(その1C {ww}/{nn}) 最大風速{max(float(r['wind_m']) for r in rs if r['wind_m'])}")
print("\n=== 追加(1/2): 先週 波高5cm以上/未満の1C率")
for lab, f in [("波5cm以上", lambda r: r["wave_cm"] and float(r["wave_cm"]) >= 5), ("波5cm未満", lambda r: not (r["wave_cm"] and float(r["wave_cm"]) >= 5))]:
    keys = {k for k, r in idx.items() if f(r)}
    w, n = c1([x for x in wke if (x["date"], x["jcd"], x["rno"]) in keys])
    print(f" {lab} {len(keys)} 1C {pct(w, n)} ({w}/{n})")

print("\n=== 追加(1/2): 直前1年の週ごとの3連単1番人気決着率・中央値の分布")
d0 = date(2025, 12, 22)
p1, meds = [], []
while d0 + timedelta(days=6) <= date(2026, 12, 20):
    s_, e_ = d0.isoformat(), (d0 + timedelta(days=6)).isoformat()
    rs = [r for r in races if s_ <= r["date"] <= e_]
    if rs:
        p = pay(rs)
        p1.append((p["pop1_pct"], s_)); meds.append((p["median"], s_))
    d0 += timedelta(days=7)
cur = pay(wk)
print(f" 週数{len(p1)} 先週1番人気{cur['pop1_pct']}% 以上の週 {sum(x[0] >= cur['pop1_pct'] for x in p1)} 最大{max(p1)}")
print(f" 先週中央値{cur['median']} 以下の週 {sum(x[0] <= cur['median'] for x in meds)} 最小{min(meds)}")
print(" 1番人気決着件数 先週", sum(1 for r in wk if r["tri_pop"] == "1"), "/", sum(1 for r in wk if r["tri_pop"]))
