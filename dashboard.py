"""Vult dashboard_sjabloon.html met de stand van de bot."""
import json
from pathlib import Path
HERE = Path(__file__).parent
def _load(name):
    f = HERE / name
    return json.loads(f.read_text()) if f.exists() else None
def render(state):
    data = {"nu": state, "terug": _load("terugblik.json"), "test": [r for r in _load("backtest_resultaat.json") or [] if r["mix"] == "BTC+ETH+SOL"]}
    return (HERE / "dashboard_sjabloon.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, separators=(",", ":")).replace("<", "\\u003c"))
def write(state): (HERE / "dashboard.html").write_text(render(state), encoding="utf-8")
