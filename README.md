# Tradebot (nepgeld)
- `python3 bot.py`: een controle op live Bitvavo-koersen, werkt `state.json` en `dashboard.html` bij. Draai elk half uur.
- `python3 download_data.py && python3 backtest.py`: strategieën vergelijken op historie.
- `python3 replay.py`: terugblik voor het dashboard. `python3 test_bot.py`: tests.

Python 3.9+, geen extra pakketten. Echte orders zijn niet gebouwd.

## Automatisch draaien
`.github/workflows/bot.yml` controleert elk half uur de koersen en ververst het dashboard op GitHub Pages.
Eenmalig instellen: Settings, Pages, Source: **GitHub Actions**. Stoppen: Actions, Tradebot, Disable workflow.
Bij elke koop, verkoop of noodstop maakt de workflow een issue aan, waarover GitHub de eigenaar mailt.
