"""多摩川(05)の場別データ:直近1年のレース番号帯別・季節別・1コースST帯別の1コース1着率、
コース別の決まり手、1コース敗戦時の勝者コース、3連単の頻出組み合わせ、レース種別、全国との比較"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

JCD = "05"
races, entries = load("races"), load("entries")
last = max(r["date"] for r in races)
since = (date.fromisoformat(last) - timedelta(days=364)).isoformat()
print(f"期間 {since}〜{last}")
rs = [r for r in races if r["date"] >= since and r["jcd"] == JCD]
allrs = [r for r in races if r["date"] >= since]
by_race = defaultdict(list)
for e in entries:
    if e["date"] >= since:
        by_race[(e["date"], e["jcd"], e["rno"])].append(e)
key = lambda r: (r["date"], r["jcd"], r["rno"])
print(rs[0]["venue"], len(rs), "レース / 全国", len(allrs))


def c1(r):
    ee = [e for e in by_race.get(key(r), []) if e["course"] == "1"]
    return ee[0] if ee else None


def c1win(rr):
    n = w = 0
    for r in rr:
        e = c1(r)
        if e:
            n += 1; w += e["finish"] == "1"
    return pct(w, n), n


def winner(r):
    w = [e for e in by_race.get(key(r), []) if e["finish"] == "1"]
    return w[0] if w else None


def isst(e):
    return e["st"] and e["flying"] == "0" and e["st"].replace(".", "").isdigit()


for lab, rr in (("多摩川", rs), ("全国", allrs)):
    print(f"\n===== {lab} =====")
    print("1コース1着率", c1win(rr))
    print("レース番号帯別 1コース1着率 / 万舟率 / 3連単中央値")
    for l, lo, hi in [("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)]:
        sub = [r for r in rr if lo <= int(r["rno"]) <= hi]
        tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
        print("  ", l, c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)), "中央値", statistics.median(tri), len(tri))
    print("季節別 1コース1着率")
    for l, ms in [("冬(12〜2月)", ("12", "01", "02")), ("春(3〜5月)", ("03", "04", "05")),
                  ("夏(6〜8月)", ("06", "07", "08")), ("秋(9〜11月)", ("09", "10", "11"))]:
        print("  ", l, c1win([r for r in rr if r["date"][5:7] in ms]))
    print("1コースのST帯別 1コース1着率(フライング除く)")
    bands = [("0.10未満", 0, 0.0999), ("0.10〜0.14", 0.10, 0.1499), ("0.15〜0.19", 0.15, 0.1999), ("0.20以上", 0.20, 9)]
    for l, lo, hi in bands:
        n = w = 0
        for r in rr:
            e = c1(r)
            if e and isst(e) and lo <= float(e["st"]) <= hi:
                n += 1; w += e["finish"] == "1"
        print("  ", l, pct(w, n), n)
    print("勝者コース別 決まり手の内訳")
    km = defaultdict(Counter)
    for r in rr:
        w = winner(r)
        if w and w["course"] and r["kimarite"]:
            km[w["course"]][r["kimarite"]] += 1
    for c in "1234":
        t = sum(km[c].values())
        print("  ", c, t, {k: (v, pct(v, t)) for k, v in km[c].most_common(4)})
    lose = Counter()
    for r in rr:
        w = winner(r)
        if w and w["course"] and w["course"] != "1":
            lose[w["course"]] += 1
    tot = sum(lose.values())
    print("1コース以外の勝利", tot, {c: (lose[c], pct(lose[c], tot)) for c in "23456"})
    tri = [r for r in rr if r["tri_combo"] and r["tri_pay"]]
    print("3連単 組み合わせ上位(件数, 割合)", len(tri))
    for combo, k in Counter(r["tri_combo"] for r in tri).most_common(8):
        print("  ", combo, k, pct(k, len(tri)))
    ex = [r for r in rr if r["ex_combo"]]
    print("2連単 上位", len(ex), [(c, k, pct(k, len(ex))) for c, k in Counter(r["ex_combo"] for r in ex).most_common(6)])
    print("1着艇番の分布", Counter(r["win_combo"] for r in rr if r["win_combo"]).most_common(6))

print("\n[多摩川] レース種別 件数上位と1コース1着率・万舟率")
for t, k in Counter(r["race_type"] for r in rs).most_common(10):
    sub = [r for r in rs if r["race_type"] == t]
    tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
    print("  ", t, k, c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
print("[多摩川] 準優勝戦+優勝戦", c1win([r for r in rs if r["race_type"] in ("準優勝戦", "優勝戦")]))
print("[多摩川] 風速5m以上の割合", pct(sum(1 for r in rs if r["wind_m"] and float(r["wind_m"]) >= 5), len(rs)))
print("[多摩川] 1号艇1着率(艇番)", pct(sum(r["win_combo"] == "1" for r in rs), sum(1 for r in rs if r["win_combo"])))
print("[多摩川] 開催日数", len({r['date'] for r in rs}))

# 追加:風向別・風速細分・波高別・抜きの内訳
print("\n[多摩川] 風向別 件数と1コース1着率・万舟率")
for wd, k in Counter(r["wind_dir"] for r in rs).most_common(12):
    sub = [r for r in rs if r["wind_dir"] == wd]
    tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
    print("  ", repr(wd), k, c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
print("[多摩川] 風速細分 1コース1着率・万舟率")
for l, lo, hi in [("0〜2m", 0, 2), ("3〜4m", 3, 4), ("5〜6m", 5, 6), ("7m以上", 7, 99)]:
    sub = [r for r in rs if r["wind_m"] and lo <= float(r["wind_m"]) <= hi]
    tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
    print("  ", l, len(sub), c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
print("[多摩川] 波高別")
for l, lo, hi in [("5cm以下", 0, 5), ("10cm", 6, 10), ("15cm以上", 11, 999)]:
    sub = [r for r in rs if r["wave_cm"] and lo <= float(r["wave_cm"]) <= hi]
    tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
    print("  ", l, len(sub), c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)))
print("[多摩川] 抜きで勝ったコース")
nk = Counter()
for r in rs:
    w = winner(r)
    if w and r["kimarite"] == "抜き":
        nk[w["course"]] += 1
t = sum(nk.values()); print("  ", t, {c: (nk[c], pct(nk[c], t)) for c in "123456"})
print("[多摩川] 1コース平均ST / 全国", 
      round(statistics.mean(float(c1(r)["st"]) for r in rs if c1(r) and isst(c1(r))), 3),
      round(statistics.mean(float(c1(r)["st"]) for r in allrs if c1(r) and isst(c1(r))), 3))

# 追加:多摩川の進入(枠なり・1号艇の進入)とレース番号帯
full_rs = []
for r in rs:
    ee = by_race.get(key(r), [])
    if len(ee) == 6 and all(e["course"] for e in ee):
        full_rs.append((r, all(e["boat"] == e["course"] for e in ee)))
wn = [r for r, f in full_rs if f]; nwn = [r for r, f in full_rs if not f]
print("\n[多摩川] 進入が6艇そろったレース", len(full_rs), "枠なり", len(wn), pct(len(wn), len(full_rs)))
for lab, rr in (("枠なり", wn), ("枠なり以外", nwn)):
    tri = [int(r["tri_pay"]) for r in rr if r["tri_pay"]]
    print("  ", lab, len(rr), "1コース1着率", c1win(rr), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)),
          "3連単中央値", statistics.median(tri) if tri else None)
b1 = [e for r in rs for e in by_race.get(key(r), []) if e["boat"] == "1" and e["course"]]
print("[多摩川] 1号艇の進入コース", len(b1), {c: (k, pct(k, len(b1))) for c, k in sorted(Counter(e["course"] for e in b1).items())})
for c in ("1", "2", "3"):
    sub = [e for e in b1 if e["course"] == c]
    print("   1号艇が", c, "コース進入時の1着率", pct(sum(e["finish"] == "1" for e in sub), len(sub)), len(sub))
print("[多摩川] 1コースに入った艇番", Counter(e["boat"] for r in rs for e in by_race.get(key(r), []) if e["course"] == "1").most_common())
# 全国の枠なり率
fn = ff = 0
for r in allrs:
    ee = by_race.get(key(r), [])
    if len(ee) == 6 and all(e["course"] for e in ee):
        fn += 1; ff += all(e["boat"] == e["course"] for e in ee)
print("[全国] 枠なり率", pct(ff, fn), fn)
b1a = [e for r in allrs for e in by_race.get(key(r), []) if e["boat"] == "1" and e["course"]]
print("[全国] 1号艇の1コース進入率", pct(sum(e["course"] == "1" for e in b1a), len(b1a)), len(b1a))
print("\n[多摩川/全国] レース番号帯")
for lab, lo, hi in [("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)]:
    for nm, rr in (("多摩川", rs), ("全国", allrs)):
        sub = [r for r in rr if lo <= int(r["rno"]) <= hi]
        tri = [int(r["tri_pay"]) for r in sub if r["tri_pay"]]
        print("  ", lab, nm, len(sub), c1win(sub), "万舟", pct(sum(x >= 10000 for x in tri), len(tri)),
              "中央値", statistics.median(tri))
print("[多摩川] 3連単 万舟率・中央値", pct(sum(int(r["tri_pay"]) >= 10000 for r in rs if r["tri_pay"]), sum(1 for r in rs if r["tri_pay"])))

# 追加:多摩川のまくりの内訳(勝者コース別)と、1コースが負けた時の1コースのST
print("\n[多摩川/全国] まくり・まくり差しで勝ったコースの内訳")
for nm, rr in (("多摩川", rs), ("全国", allrs)):
    for km_name in ("まくり", "まくり差し"):
        cc = Counter()
        for r in rr:
            w = winner(r)
            if w and r["kimarite"] == km_name and w["course"]:
                cc[w["course"]] += 1
        t = sum(cc.values())
        print("  ", nm, km_name, t, pct(t, len(rr)), {c: (cc[c], pct(cc[c], t)) for c in "23456"})
print("[多摩川/全国] 3〜6コースの平均ST(フライング除く)")
for nm, rr in (("多摩川", rs), ("全国", allrs)):
    out = {}
    for c in "123456":
        sts = [float(e["st"]) for r in rr for e in by_race.get(key(r), []) if e["course"] == c and isst(e)]
        out[c] = (round(statistics.mean(sts), 3), len(sts))
    print("  ", nm, out)
print("[多摩川] 直近1年の開催の月別レース数", sorted(Counter(r["date"][:7] for r in rs).items()))

# 追加:全24場のレース番号帯の差(9〜12R − 1〜4R)の順位
print("\n[全24場] 1コース1着率 1〜4R / 9〜12R / 差")
rows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j]
    a = c1win([r for r in vr if 1 <= int(r["rno"]) <= 4])[0]
    b = c1win([r for r in vr if 9 <= int(r["rno"]) <= 12])[0]
    rows.append((round(b - a, 1), vr[0]["venue"], a, b))
for i, x in enumerate(sorted(rows, reverse=True), 1):
    print("  ", i, x)
print("[多摩川/全国] 1コースST帯の該当割合")
for nm, rr in (("多摩川", rs), ("全国", allrs)):
    sts = [float(c1(r)["st"]) for r in rr if c1(r) and isst(c1(r))]
    n = len(sts)
    print("  ", nm, n, [pct(sum(lo <= s <= hi for s in sts), n) for lo, hi in [(0, .0999), (.1, .1499), (.15, .1999), (.2, 9)]])
