"""Test de regels op historische koersen. Order gaat altijd pas door op de opening van de volgende candle."""
import csv, json
from strategy import decide, cost, SLOW
DAY = 86_400_000
def load(coin):
    return [(int(r[0]), float(r[1]), float(r[4])) for r in csv.reader(open(f"data/{coin}.csv"))]
def bars(rows, ms):
    out = {}
    for t, o, c in rows:
        k = t - t % ms
        if k in out: out[k][2] = c
        else: out[k] = [k, o, c]
    return [out[k] for k in sorted(out)]
def simulate(coin, rows, ms, rule):
    """Geeft (dagwaarde bij inleg 1, aantal orders, betaalde kosten)."""
    b, k = bars(rows, ms), cost(coin)
    start = rows[0][0] + SLOW * DAY            # zelfde startdag voor elke variant
    cash, units, entry, peak, orders, paid = 1.0, 0.0, 0, 0, 0, 0.0
    pending, daily, closes = None, {}, []
    for t, o, c in b:
        if pending == "koop":
            paid += cash * k; units, cash, entry, peak = cash * (1 - k) / o, 0.0, o, o; orders += 1
        elif pending == "verkoop":
            paid += units * o * k; cash, units = units * o * (1 - k), 0.0; orders += 1
        pending = None
        closes.append(c)
        if units: peak = max(peak, c)
        if t >= start:
            daily[t // DAY] = cash + units * c
            a = rule(closes[-SLOW:], units > 0, peak, entry)
            if a != "wacht": pending = a
    return daily, orders, paid
trend = lambda cl, h, p, e: decide(cl, h, p)[0]
def snel(cl, h, p, e):      # 'gaat hij omhoog, dan verkopen': +3% winst pakken, -3% verlies nemen
    if not h: return "koop"
    return "verkoop" if abs(cl[-1] / e - 1) >= 0.03 else "wacht"
hold = lambda cl, h, p, e: "wacht" if h else "koop"
VARIANTS = [("Trend, elke 30 min", 1_800_000, trend), ("Trend, elke 4 uur", 14_400_000, trend), ("Trend, 1x per dag", DAY, trend),
            ("Snel +3%/-3%, elke 30 min", 1_800_000, snel), ("Kopen en vasthouden", DAY, hold)]
def main():
    data = {c: load(c) for c in ("BTC", "ETH", "SOL", "TRUMP")}
    res = []
    for third in ("SOL", "TRUMP"):
        mix = {"BTC": 20, "ETH": 20, third: 10}
        first = max(data[c][0][0] for c in mix)
        for name, ms, rule in VARIANTS:
            per = {c: simulate(c, [r for r in data[c] if r[0] >= first], ms, rule) for c in mix}
            days = sorted(set.intersection(*(set(p[0]) for p in per.values())))
            val = {d: sum(w * per[c][0][d] for c, w in mix.items()) for d in days}
            win = [sum(w * per[c][0][d + 30] / per[c][0][d] for c, w in mix.items()) / 50 - 1
                   for d in days if all(d + 30 in per[c][0] for c in mix)]
            win.sort(); peak = dd = 0
            for d in days: peak = max(peak, val[d]); dd = max(dd, 1 - val[d] / peak)
            r = dict(mix="+".join(mix), naam=name, eind=round(val[days[-1]], 2), orders=sum(p[1] for p in per.values()),
                     kosten=round(sum(w * per[c][2] for c, w in mix.items()), 2), max_daling=round(dd, 3),
                     beste30=round(win[-1], 3), mediaan30=round(win[len(win)//2], 3), slechtste30=round(win[0], 3),
                     vensters=len(win), verdubbeld=sum(x >= 1 for x in win), winst_pct=round(sum(x > 0 for x in win)/len(win), 2),
                     per_munt={c: round(per[c][0][days[-1]], 2) for c in mix}, dagen=len(days))
            res.append(r); print(r)
    json.dump(res, open("backtest_resultaat.json", "w"), indent=1)
if __name__ == "__main__": main()
