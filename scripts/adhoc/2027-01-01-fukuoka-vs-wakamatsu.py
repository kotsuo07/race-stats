"""福岡(22)と若松(20)の比較:直近1年のコース別成績、決まり手、風速・波高、風速別1コース1着率、
レース番号帯別1コース1着率、進入・ST、1コース以外の勝者コース、3連単の配当帯と人気決着"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

JCDS = ("22", "20")
races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
print(f"期間 {since}〜{last}")
by_race = defaultdict(list)
for e in entries:
    if e["date"] >= since and e["jcd"] in JCDS:
        by_race[(e["date"], e["jcd"], e["rno"])].append(e)


def ents(r):
    return by_race.get((r["date"], r["jcd"], r["rno"]), [])


by_race_all = defaultdict(list)
for e in entries:
    if e["jcd"] in JCDS and e["course"] == "1":
        by_race_all[(e["date"], e["jcd"], e["rno"])].append(e)


def c1_win_all(rs):
    n = w = 0
    for r in rs:
        for e in by_race_all.get((r["date"], r["jcd"], r["rno"]), []):
            n += 1
            w += e["finish"] == "1"
    return pct(w, n), n


def c1_win(rs):
    n = w = 0
    for r in rs:
        for e in ents(r):
            if e["course"] == "1":
                n += 1
                w += e["finish"] == "1"
    return pct(w, n), n


for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    print(f"\n==== {rs[0]['venue']} {len(rs)}レース  開催日数 {len({r['date'] for r in rs})}")
    es = [e for r in rs for e in ents(r)]
    print("コース別 1着率/2連対率/3連対率 (件数)")
    for c in "123456":
        ce = [e for e in es if e["course"] == c]
        n = len(ce)
        print(" ", c, pct(sum(e["finish"] == "1" for e in ce), n),
              pct(sum(e["finish"] in ("1", "2") for e in ce), n),
              pct(sum(e["finish"] in ("1", "2", "3") for e in ce), n), n)
    km = Counter(r["kimarite"] for r in rs if r["kimarite"])
    tk = sum(km.values())
    print("決まり手", tk, {k: pct(v, tk) for k, v in km.most_common()})
    winds = [float(r["wind_m"]) for r in rs if r["wind_m"]]
    waves = [float(r["wave_cm"]) for r in rs if r["wave_cm"]]
    print("風速 平均", round(statistics.mean(winds), 2), "件数", len(winds),
          "5m以上", pct(sum(w >= 5 for w in winds), len(winds)))
    print("波高 平均", round(statistics.mean(waves), 2), "件数", len(waves),
          "値の種類", sorted(Counter(waves).items())[:12])
    for lab, lo, hi in [("0〜2m", 0, 2), ("3〜4m", 3, 4), ("5m以上", 5, 999)]:
        sub = [r for r in rs if r["wind_m"] and lo <= float(r["wind_m"]) <= hi]
        print(f"  風速{lab}: {len(sub)}レース 1コース1着率", c1_win(sub))
    wd = Counter(r["wind_dir"] for r in rs if r["wind_dir"])
    print("風向 上位", wd.most_common(8))
    for d, _ in wd.most_common(4):
        sub = [r for r in rs if r["wind_dir"] == d]
        print(f"  風向{d}: {len(sub)}レース 1コース1着率", c1_win(sub))
    for lab, lo, hi in [("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)]:
        sub = [r for r in rs if lo <= int(r["rno"]) <= hi]
        print(f"  {lab}: {len(sub)}レース 1コース1着率", c1_win(sub))
    print("全体 1コース1着率", c1_win(rs))
    b1 = [e for e in es if e["boat"] == "1" and e["course"]]
    print("1号艇の1コース進入率", pct(sum(e["course"] == "1" for e in b1), len(b1)), len(b1))
    full = nr = 0
    for r in rs:
        ee = ents(r)
        if len(ee) == 6 and all(e["course"] for e in ee):
            nr += 1
            full += all(e["boat"] == e["course"] for e in ee)
    print("枠なり率", pct(full, nr), nr)
    print("コース別平均ST(F除く)")
    for c in "123456":
        st = [float(e["st"]) for e in es if e["course"] == c and e["st"] and e["flying"] == "0"
              and e["st"].replace(".", "").isdigit()]
        print(" ", c, round(statistics.mean(st), 3) if st else None, len(st))
    lose = Counter()
    for r in rs:
        w = [e for e in ents(r) if e["finish"] == "1"]
        if w and w[0]["course"] and w[0]["course"] != "1":
            lose[w[0]["course"]] += 1
    tot = sum(lose.values())
    print("1コース以外が勝ったレース", tot, pct(tot, len(rs)), {c: (lose[c], pct(lose[c], tot)) for c in "23456"})
    tri = [int(r["tri_pay"]) for r in rs if r["tri_pay"]]
    print("3連単 件数", len(tri), "中央値", statistics.median(tri), "平均", round(statistics.mean(tri)),
          "最高", max(tri), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
    for lab, lo, hi in [("1,000円未満", 0, 999), ("1,000〜2,999円", 1000, 2999), ("3,000〜9,999円", 3000, 9999),
                        ("1万〜4万9,999円", 10000, 49999), ("5万円以上", 50000, 10**9)]:
        k = sum(lo <= x <= hi for x in tri)
        print(" ", lab, k, pct(k, len(tri)))
    pops = [int(r["tri_pop"]) for r in rs if r["tri_pop"]]
    print("3連単 1番人気決着", pct(sum(p == 1 for p in pops), len(pops)),
          "1〜3番人気決着", pct(sum(p <= 3 for p in pops), len(pops)), len(pops))
    allr = [r for r in races if r["jcd"] == jcd]
    print("全期間", min(r["date"] for r in allr), len(allr), "1コース1着率(全期間)", c1_win_all(allr))

# 参考:全国のレース番号帯別1コース1着率(直近1年)
c1 = {}
for e in entries:
    if e["date"] >= since and e["course"] == "1":
        c1[(e["date"], e["jcd"], e["rno"])] = e["finish"] == "1"
print("\n全国 レース番号帯別 1コース1着率")
for lab, lo, hi in [("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)]:
    v = [w for k, w in c1.items() if lo <= int(k[2]) <= hi]
    print(f"  {lab}: {pct(sum(v), len(v))} n={len(v)}")

# 追加:波高別 1コース1着率(直近1年)
print("\n波高別 1コース1着率")
for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    for lab, lo, hi in [("0〜2cm", 0, 2), ("3〜4cm", 3, 4), ("5cm以上", 5, 999)]:
        sub = [r for r in rs if r["wave_cm"] and lo <= float(r["wave_cm"]) <= hi]
        print(f"  {rs[0]['venue']} 波高{lab}: {len(sub)}レース", c1_win(sub))

# 追加:全国の枠なり率(直近1年)
allby = defaultdict(list)
for e in entries:
    if e["date"] >= since:
        allby[(e["date"], e["jcd"], e["rno"])].append(e)
full = nr = 0
for ee in allby.values():
    if len(ee) == 6 and all(e["course"] for e in ee):
        nr += 1
        full += all(e["boat"] == e["course"] for e in ee)
print("\n全国 枠なり率", pct(full, nr), nr)

# 追加:風速帯・波高帯の割合、ナイター判定の代わりにレース番号帯の件数
print("\n風速帯・波高帯の割合")
for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    w = [float(r["wind_m"]) for r in rs if r["wind_m"]]
    v = [float(r["wave_cm"]) for r in rs if r["wave_cm"]]
    print(rs[0]["venue"], "風0〜2", pct(sum(x <= 2 for x in w), len(w)), "風3〜4", pct(sum(3 <= x <= 4 for x in w), len(w)),
          "風5+", pct(sum(x >= 5 for x in w), len(w)), "波0〜2", pct(sum(x <= 2 for x in v), len(v)),
          "波3〜4", pct(sum(3 <= x <= 4 for x in v), len(v)), "波5+", pct(sum(x >= 5 for x in v), len(v)))
    rt = Counter(r["race_type"] for r in rs)
    print("  レース種別上位", rt.most_common(6))
    yr = defaultdict(list)
    for r in rs:
        yr[r["date"][:7]].append(r)
    print("  月別1コース1着率", [(m, c1_win(yr[m])) for m in sorted(yr)])

# 追加:レース番号別の1コース1着率と、波高が風速と同じ値で記録されたレースの割合
print("\nレース番号別 1コース1着率")
for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    print(rs[0]["venue"], [(n, c1_win([r for r in rs if int(r["rno"]) == n])) for n in range(1, 13)])
    print("  波高=風速の値で記録されたレース", pct(sum(r["wind_m"] == r["wave_cm"] for r in rs), len(rs)))
    early = [r for r in rs if int(r["rno"]) <= 4]
    k = Counter(r["kimarite"] for r in early if r["kimarite"])
    print("  1〜4R 決まり手", {a: pct(b, sum(k.values())) for a, b in k.most_common()})
    st1 = [float(e["st"]) for r in early for e in ents(r) if e["course"] == "1" and e["st"] and e["flying"] == "0"
           and e["st"].replace(".", "").isdigit()]
    print("  1〜4R 1コース平均ST", round(statistics.mean(st1), 3), len(st1))

# 追加:季節別(2026年1〜3月と6〜8月)の1コース1着率と風速5m以上の割合
print("\n季節別")
for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    for lab, ms in [("2026年1〜3月", ("2026-01", "2026-02", "2026-03")), ("2026年6〜8月", ("2026-06", "2026-07", "2026-08"))]:
        sub = [r for r in rs if r["date"][:7] in ms]
        w = [float(r["wind_m"]) for r in sub if r["wind_m"]]
        print(rs[0]["venue"], lab, len(sub), "1コース1着率", c1_win(sub), "風5m以上", pct(sum(x >= 5 for x in w), len(w)),
              "平均風速", round(statistics.mean(w), 2))

# 追加:全国の決まり手・平均ST(コース別)・3連単配当帯(直近1年)
print("\n全国 コース別平均ST")
for c in "123456":
    st = [float(e["st"]) for e in entries if e["date"] >= since and e["course"] == c and e["st"] and e["flying"] == "0"
          and e["st"].replace(".", "").isdigit()]
    print(" ", c, round(statistics.mean(st), 3), len(st))
tri = [int(r["tri_pay"]) for r in races if r["date"] >= since and r["tri_pay"]]
print("全国 3連単1,000円未満", pct(sum(x < 1000 for x in tri), len(tri)), len(tri))
# 追加:優勝戦・予選の1コース1着率、2コース差しの成功
for jcd in JCDS:
    rs = [r for r in races if r["date"] >= since and r["jcd"] == jcd]
    print(rs[0]["venue"], "1コース2着率", pct(sum(e["finish"] == "2" for r in rs for e in ents(r) if e["course"] == "1"), len(rs)))
