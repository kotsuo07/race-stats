"""常滑(08)の場別データ:直近1年の全国順位、進入が動いたレースの内訳(誰が何コースへ動いたか)と成績、
1コースST帯別1着率、季節別の1コース1着率と強風割合、レース種別、勝者コース別の決まり手、3連単頻出、全国との比較"""
import os, sys, statistics
from collections import defaultdict, Counter
from datetime import date, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from boat_stats import load, pct

JCD = "08"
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


def pay(rr):
    tri = [int(r["tri_pay"]) for r in rr if r["tri_pay"]]
    if not tri:
        return None
    return {"n": len(tri), "万舟": pct(sum(x >= 10000 for x in tri), len(tri)), "中央値": statistics.median(tri)}


def full(rr):
    out = []
    for r in rr:
        ee = by_race.get(key(r), [])
        if len(ee) == 6 and all(e["course"] for e in ee):
            out.append((r, ee, all(e["boat"] == e["course"] for e in ee)))
    return out


# 全国順位
print("\n[全24場] 1コース1着率・万舟率・3連単中央値・枠なり率 の順位")
rows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j]
    f = full(vr)
    rows.append((j, vr[0]["venue"], c1win(vr)[0], pay(vr)["万舟"], pay(vr)["中央値"], pct(sum(x[2] for x in f), len(f))))
for idx, nm in ((2, "1コース1着率"), (3, "万舟率"), (4, "3連単中央値"), (5, "枠なり率")):
    srt = sorted(rows, key=lambda x: -x[idx])
    pos = [i for i, x in enumerate(srt, 1) if x[0] == JCD][0]
    print("  ", nm, "常滑", [x[idx] for x in srt if x[0] == JCD][0], "順位", pos, "/ 下位5:", [(x[1], x[idx]) for x in srt[-5:]])

for lab, rr in (("常滑", rs), ("全国", allrs)):
    print(f"\n===== {lab} =====")
    print("1コース1着率", c1win(rr), "配当", pay(rr))
    f = full(rr)
    wn = [x for x in f if x[2]]; nwn = [x for x in f if not x[2]]
    print("進入6艇そろい", len(f), "枠なり", len(wn), pct(len(wn), len(f)))
    for nm, sub in (("枠なり", wn), ("枠なり以外", nwn)):
        print("  ", nm, len(sub), "1コース1着率", c1win([x[0] for x in sub]), "配当", pay([x[0] for x in sub]))
    # 枠なり以外: 1コースに入った艇番
    c1boat = Counter(next(e["boat"] for e in ee if e["course"] == "1") for r, ee, w in nwn)
    print("  枠なり以外で1コースに入った艇番", c1boat.most_common())
    # 内側に動いた(艇番より内のコースに入った)艇の艇番
    mv = Counter()
    for r, ee, w in nwn:
        for e in ee:
            if int(e["course"]) < int(e["boat"]):
                mv[e["boat"]] += 1
    print("  艇番より内のコースに入った艇(艇番別の延べ数)", sorted(mv.items()))
    # 6号艇の進入コース分布と1着率
    b6 = [e for r, ee, w in f for e in ee if e["boat"] == "6"]
    print("  6号艇の進入コース", len(b6), {c: (k, pct(k, len(b6))) for c, k in sorted(Counter(e["course"] for e in b6).items())})
    for c in ("6", "5", "4", "3"):
        s = [e for e in b6 if e["course"] == c]
        if s:
            print("     6号艇が", c, "コース", len(s), "1着率", pct(sum(e["finish"] == "1" for e in s), len(s)),
                  "3連対率", pct(sum(e["finish"] in ("1", "2", "3") for e in s), len(s)))
    # 1号艇の進入
    b1 = [e for r, ee, w in f for e in ee if e["boat"] == "1"]
    print("  1号艇の進入コース", {c: (k, pct(k, len(b1))) for c, k in sorted(Counter(e["course"] for e in b1).items())})
    for c in ("1", "2"):
        s = [e for e in b1 if e["course"] == c]
        print("     1号艇が", c, "コース時の1着率", pct(sum(e["finish"] == "1" for e in s), len(s)), len(s))
    # 1号艇1着率(艇番)
    print("  1号艇1着率", pct(sum(r["win_combo"] == "1" for r in rr), sum(1 for r in rr if r["win_combo"])))
    print("1コースのST帯別 1コース1着率(フライング除く)")
    bands = [("0.10未満", 0, 0.0999), ("0.10〜0.14", 0.10, 0.1499), ("0.15〜0.19", 0.15, 0.1999), ("0.20以上", 0.20, 9)]
    sts = [float(c1(r)["st"]) for r in rr if c1(r) and isst(c1(r))]
    for l, lo, hi in bands:
        n = w = 0
        for r in rr:
            e = c1(r)
            if e and isst(e) and lo <= float(e["st"]) <= hi:
                n += 1; w += e["finish"] == "1"
        print("  ", l, pct(w, n), n, "該当割合", pct(n, len(sts)))
    print("季節別 1コース1着率 / 風速5m以上の割合 / 平均風速")
    for l, ms in [("冬(12〜2月)", ("12", "01", "02")), ("春(3〜5月)", ("03", "04", "05")),
                  ("夏(6〜8月)", ("06", "07", "08")), ("秋(9〜11月)", ("09", "10", "11"))]:
        sub = [r for r in rr if r["date"][5:7] in ms]
        wm = [float(r["wind_m"]) for r in sub if r["wind_m"]]
        print("  ", l, len(sub), c1win(sub), "5m以上", pct(sum(x >= 5 for x in wm), len(wm)),
              "平均風速", round(statistics.mean(wm), 2), "万舟", pay(sub)["万舟"])
    print("勝者コース別 決まり手の内訳")
    km = defaultdict(Counter)
    for r in rr:
        w = winner(r)
        if w and w["course"] and r["kimarite"]:
            km[w["course"]][r["kimarite"]] += 1
    for c in "123456":
        t = sum(km[c].values())
        print("  ", c, t, {k: (v, pct(v, t)) for k, v in km[c].most_common(4)})
    tri = [r for r in rr if r["tri_combo"] and r["tri_pay"]]
    print("3連単 組み合わせ上位", len(tri), [(c, k, pct(k, len(tri))) for c, k in Counter(r["tri_combo"] for r in tri).most_common(6)])

print("\n[常滑] レース種別")
for t, k in Counter(r["race_type"] for r in rs).most_common(10):
    sub = [r for r in rs if r["race_type"] == t]
    print("  ", t, k, c1win(sub), pay(sub))
sub = [r for r in rs if r["race_type"] in ("準優勝戦", "優勝戦")]
print("  準優勝戦+優勝戦", len(sub), c1win(sub), pay(sub))
print("[常滑] 開催日数", len({r['date'] for r in rs}))
# 風速5m以上 × 進入
f = full(rs)
for nm, cond in (("風速5m以上", lambda r: r["wind_m"] and float(r["wind_m"]) >= 5), ("風速4m以下", lambda r: r["wind_m"] and float(r["wind_m"]) < 5)):
    s = [x for x in f if cond(x[0])]
    print("[常滑]", nm, "枠なり率", pct(sum(x[2] for x in s), len(s)), len(s))
# レース番号帯別
print("[常滑] レース番号帯別")
for nm, lo, hi in (("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)):
    sub = [r for r in rs if lo <= int(r["rno"]) <= hi]
    print("  ", nm, len(sub), c1win(sub), pay(sub))
print("[全国] レース番号帯別")
for nm, lo, hi in (("1〜4R", 1, 4), ("5〜8R", 5, 8), ("9〜12R", 9, 12)):
    sub = [r for r in allrs if lo <= int(r["rno"]) <= hi]
    print("  ", nm, len(sub), c1win(sub), pay(sub))
# 月別開催日数(全期間)
print("[常滑] 月別開催日数(全期間)", sorted(Counter(r["date"][:7] for r in races if r["jcd"] == JCD and r["rno"] == "1").items()))
# 全24場:風速5m以上の割合、1号艇が1コース以外に入った割合
print("[全24場] 風速5m以上の割合 / 1号艇が1コース以外の割合(6艇そろい)")
rows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j]
    wm = [float(r["wind_m"]) for r in vr if r["wind_m"]]
    f = full(vr)
    b1n = sum(1 for r, ee, w in f for e in ee if e["boat"] == "1" and e["course"] != "1")
    rows.append((j, vr[0]["venue"], pct(sum(x >= 5 for x in wm), len(wm)), len(wm), pct(b1n, len(f)), b1n, len(f)))
for idx, nm in ((2, "風速5m以上の割合"), (4, "1号艇が1コース以外")):
    srt = sorted(rows, key=lambda x: x[idx])
    pos = [i for i, x in enumerate(srt, 1) if x[0] == JCD][0]
    print("  ", nm, "低い順", pos, "位", [x for x in rows if x[0] == JCD][0], "/ 低い3:", [(x[1], x[idx]) for x in srt[:3]], "高い3:", [(x[1], x[idx]) for x in srt[-3:]])
# 進入の中身:1号艇が1コースを取れなかったレースの1号艇成績
f = full(rs)
s = [e for r, ee, w in f for e in ee if e["boat"] == "1" and e["course"] != "1"]
print("[常滑] 1号艇が1コース以外", len(s), "1着", sum(e["finish"] == "1" for e in s), "3連対率", pct(sum(e["finish"] in ("1","2","3") for e in s), len(s)))
# 全24場:3コース・4コース1着率の順位(進入コース基準)
print("[全24場] 3コース・4コースの1着率(進入コース基準)")
def cwin(rr, c):
    n = w = 0
    for r in rr:
        ee = [e for e in by_race.get(key(r), []) if e["course"] == c]
        if ee:
            n += 1; w += ee[0]["finish"] == "1"
    return pct(w, n), n
rows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j]
    rows.append((j, vr[0]["venue"], cwin(vr, "3")[0], cwin(vr, "4")[0]))
for idx, nm in ((2, "3コース1着率"), (3, "4コース1着率")):
    srt = sorted(rows, key=lambda x: -x[idx])
    pos = [i for i, x in enumerate(srt, 1) if x[0] == JCD][0]
    print("  ", nm, "高い順", pos, "位", [x[idx] for x in rows if x[0] == JCD][0], "/ 上位3:", [(x[1], x[idx]) for x in srt[:3]], "下位3:", [(x[1], x[idx]) for x in srt[-3:]])
print("  4コース1着率が3コース1着率を上回る場", [(x[1], x[2], x[3]) for x in rows if x[3] > x[2]])
# 風速5m以上の割合:高い順の順位
wrows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j]
    wm = [float(r["wind_m"]) for r in vr if r["wind_m"]]
    wrows.append((j, vr[0]["venue"], pct(sum(x >= 5 for x in wm), len(wm))))
srt = sorted(wrows, key=lambda x: -x[2])
print("[全24場] 風速5m以上の割合 高い順", [i for i, x in enumerate(srt, 1) if x[0] == JCD][0], "位")
# 冬の強風割合:24場順位
wrows = []
for j in sorted({r["jcd"] for r in allrs}):
    vr = [r for r in allrs if r["jcd"] == j and r["date"][5:7] in ("12", "01", "02")]
    wm = [float(r["wind_m"]) for r in vr if r["wind_m"]]
    wrows.append((j, vr[0]["venue"], pct(sum(x >= 5 for x in wm), len(wm)), len(wm)))
srt = sorted(wrows, key=lambda x: -x[2])
print("[全24場] 冬(12〜2月)の風速5m以上の割合 高い順", [i for i, x in enumerate(srt, 1) if x[0] == JCD][0], "位 / 上位5:", srt[:5])
# 常滑:風向き別(風速5m以上)
s5 = [r for r in rs if r["wind_m"] and float(r["wind_m"]) >= 5]
print("[常滑] 風速5m以上の風向き", Counter(r["wind_dir"] for r in s5).most_common())
print("[常滑] 風向き(全レース)", Counter(r["wind_dir"] for r in rs).most_common())
for d, k in Counter(r["wind_dir"] for r in s5).most_common(4):
    sub = [r for r in s5 if r["wind_dir"] == d]
    print("   5m以上", d, k, c1win(sub), pay(sub))
# 冬 × 風速
w = [r for r in rs if r["date"][5:7] in ("12", "01", "02")]
for nm, cond in (("4m以下", lambda r: r["wind_m"] and float(r["wind_m"]) < 5), ("5m以上", lambda r: r["wind_m"] and float(r["wind_m"]) >= 5)):
    sub = [r for r in w if cond(r)]
    print("[常滑] 冬", nm, len(sub), c1win(sub), pay(sub))
# 波高
for nm, cond in (("0〜2cm", lambda r: r["wave_cm"] and int(r["wave_cm"]) <= 2), ("3〜4cm", lambda r: r["wave_cm"] and 3 <= int(r["wave_cm"]) <= 4), ("5cm以上", lambda r: r["wave_cm"] and int(r["wave_cm"]) >= 5)):
    sub = [r for r in rs if cond(r)]
    print("[常滑] 波高", nm, len(sub), c1win(sub), pay(sub))
