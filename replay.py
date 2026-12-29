"""Laat de echte botcode dag voor dag door het verleden lopen en bewaart dat voor het dashboard."""
from pathlib import Path
import json, bot
from backtest import load, bars, DAY
hist = {c: [(t, c2) for t, _, c2 in bars(load(c), DAY)] for c in bot.BUDGET}
s, seen = bot.new_state(), {}
days = [r[0] for r in hist["BTC"]]
for d in days[50:]:
    now = d + DAY + 60_000
    # de lopende dag begint op de slotkoers van gisteren
    bot.run(s, lambda c: [r for r in hist[c] if r[0] <= d] + [(d + DAY, next(r[1] for r in hist[c] if r[0] == d))], now)
Path("terugblik.json").write_text(json.dumps(s))
print(round(bot.total(s), 2), len(s["log"]), "gestopt" if s["gestopt"] else "loopt", s["laatste_run"])
