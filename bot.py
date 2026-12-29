"""Tradebot met NEPGELD. Een run = een controle. Draai hem elk half uur; hij handelt alleen op een nieuwe dagkoers.
Echte orders zitten er bewust niet in: dit programma vraagt geen sleutel en kan geen geld uitgeven."""
import json, os, sys, time, urllib.request
from pathlib import Path
from strategy import decide, cost
import dashboard
BUDGET = {"BTC": 20.0, "ETH": 20.0, "SOL": 10.0}
MIN_ORDER = 5.0
NOODSTOP = 0.30           # totaal 30% onder de inleg: alles verkopen en stoppen
DAY = 86_400_000

def bitvavo(coin):
    """Openbare dagkoersen, geen account nodig. Bitvavo geeft nieuwste eerst."""
    with urllib.request.urlopen(f"https://api.bitvavo.com/v2/{coin}-EUR/candles?interval=1d&limit=170", timeout=30) as r:
        return sorted((int(x[0]), float(x[4])) for x in json.load(r))

def new_state():
    return {"inleg": sum(BUDGET.values()), "gestopt": False, "laatste_run": 0, "historie": [], "log": [], "start": {}, "koersen": {},
            "munten": {c: {"cash": b, "units": 0.0, "peak": 0.0, "kocht_voor": 0.0, "candle": 0, "koers": 0.0, "status": ""} for c, b in BUDGET.items()}}

def total(s): return sum(m["cash"] + m["units"] * m["koers"] for m in s["munten"].values())

def hold_value(s):
    """Wat de inleg nu waard was geweest met kopen op dag 1 en niets doen."""
    return sum(b * (1 - cost(c)) * s["munten"][c]["koers"] / s["start"][c] for c, b in BUDGET.items())

def trade(s, coin, action, reason, now):
    m, k = s["munten"][coin], cost(coin)
    e = {"tijd": now, "munt": coin, "actie": action, "koers": m["koers"], "reden": reason}
    if action == "koop":
        amount = m["cash"]
        if amount < MIN_ORDER:
            m["status"] = f"te weinig saldo (minimum {MIN_ORDER:.0f} euro)"; return
        m.update(units=amount * (1 - k) / m["koers"], cash=0.0, peak=m["koers"], kocht_voor=amount)
        e.update(bedrag=amount, kosten=amount * k)
    else:
        gross = m["units"] * m["koers"]; net = gross * (1 - k)
        e.update(bedrag=net, kosten=gross * k, resultaat=net - m["kocht_voor"])
        m.update(units=0.0, cash=net, peak=0.0, kocht_voor=0.0)
    m["status"] = reason; s["log"].append(e)

def run(s, fetch, now):
    if s["gestopt"]: return s
    # eerst alles ophalen: valt er een munt uit, dan verandert er niets
    data = {c: fetch(c) for c in s["munten"]}
    for c, rows in data.items():
        if not rows or rows[-1][1] <= 0 or now - rows[-1][0] > 2 * DAY: raise RuntimeError(f"geen verse koers voor {c}")
        s["munten"][c]["koers"] = rows[-1][1]
        s["start"].setdefault(c, rows[-1][1])
        s["koersen"][c] = [r for r in rows if r[0] + DAY <= now][-170:]
    if total(s) < s["inleg"] * (1 - NOODSTOP):
        for c, m in s["munten"].items():
            if m["units"]: trade(s, c, "verkoop", "noodstop: totaal te ver gedaald", now)
        s["gestopt"] = True
    else:
        for c, rows in data.items():
            m, done = s["munten"][c], [r for r in rows if r[0] + DAY <= now]   # alleen afgesloten dagen
            if not done or done[-1][0] <= m["candle"]: continue
            m["candle"] = done[-1][0]
            if m["units"]: m["peak"] = max(m["peak"], done[-1][1])
            action, reason = decide([x[1] for x in done], m["units"] > 0, m["peak"])
            if action == "wacht": m["status"] = reason
            else: trade(s, c, action, reason, now)
    s["laatste_run"] = now; point = [now // DAY * DAY, round(total(s), 4), round(hold_value(s), 4)]
    if s["historie"] and s["historie"][-1][0] == point[0]: s["historie"][-1] = point
    else: s["historie"].append(point)
    return s

def melding(s, al_gemeld):
    """Titel en tekst over nieuwe orders, of None als er niets gebeurd is."""
    nieuw = s["log"][al_gemeld:]
    if not nieuw: return None
    eur = lambda x: f"€ {x:.2f}".replace(".", ",")
    woord = lambda e: "gekocht" if e["actie"] == "koop" else "verkocht"
    titel = ("Noodstop: " if s["gestopt"] else "") + ", ".join(f"{e['munt']} {woord(e)}" for e in nieuw)
    regels = [f"- **{e['munt']} {woord(e)}** voor {eur(e['bedrag'])}. Reden: {e['reden']}." + (f" Resultaat: {eur(e['resultaat'])}." if "resultaat" in e else "") for e in nieuw]
    if s["gestopt"]: regels.append("\nDe bot is gestopt en handelt niet meer.")
    return titel, "\n".join(regels) + f"\n\nTotaal nu: {eur(total(s))} (nepgeld)."

def kern(s): return [len(s["log"]), s["gestopt"], [m["candle"] for m in s["munten"].values()]]

def save(s, path):
    tmp = Path(str(path) + ".tmp"); tmp.write_text(json.dumps(s, indent=1)); os.replace(tmp, path)

if __name__ == "__main__":
    f = Path("state.json")
    s = json.loads(f.read_text()) if f.exists() else new_state()
    voor = kern(s) if f.exists() else None
    orders = len(s["log"])
    try: run(s, bitvavo, int(time.time() * 1000))
    except Exception as e: sys.exit(f"Controle mislukt, niets veranderd: {e}")
    save(s, f); dashboard.write(s)
    m = melding(s, orders)
    if m: Path("melding_titel.txt").write_text(m[0], encoding="utf-8"); Path("melding.md").write_text(m[1], encoding="utf-8")
    # alleen bewaren in de repository als er echt iets veranderd is, niet elk half uur voor een nieuwe koers
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out: out.write(f"bewaren={'ja' if kern(s) != voor else 'nee'}\n")
    print(f"Totaal {total(s):.2f} euro, {len(s['log'])} orders in logboek")
