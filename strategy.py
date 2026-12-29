"""De handelsregels. Bot en backtest gebruiken exact dezelfde code."""
FEE = 0.0025                      # Bitvavo taker, laagste niveau
SLIPPAGE = {"TRUMP": 0.0025}      # verschil tussen koers en echte uitvoering (aanname)
DEFAULT_SLIPPAGE = 0.0005
FAST, SLOW = 20, 50
TRAILING_STOP = 0.12

def cost(coin): return FEE + SLIPPAGE.get(coin, DEFAULT_SLIPPAGE)

def decide(closes, holding, peak):
    """closes: slotkoersen oud naar nieuw. Geeft ('koop'|'verkoop'|'wacht', reden)."""
    if len(closes) < SLOW: return "wacht", "te weinig koersdata"
    price = closes[-1]
    fast, slow = sum(closes[-FAST:]) / FAST, sum(closes[-SLOW:]) / SLOW
    if holding:
        if price < peak * (1 - TRAILING_STOP): return "verkoop", f"koers {1-price/peak:.0%} onder de top (noodrem)"
        if fast < slow: return "verkoop", "stijgende trend is voorbij"
        return "wacht", "trend loopt nog, vasthouden"
    if fast > slow and price > slow * 1.01: return "koop", "stijgende trend"
    return "wacht", "geen stijgende trend"
