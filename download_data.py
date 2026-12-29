"""Haalt historische 30-minutenkoersen op (openbaar archief van Binance) naar data/<MUNT>.csv."""
import csv, io, sys, urllib.request, urllib.error, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
BASE = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision/data/spot/monthly/klines"
PAIRS = {"BTC": "BTCEUR", "ETH": "ETHEUR", "SOL": "SOLEUR", "TRUMP": "TRUMPUSDT"}

def month(pair, y, m):
    url = f"{BASE}/{pair}/30m/{pair}-30m-{y}-{m:02d}.zip"
    try:
        raw = urllib.request.urlopen(url, timeout=60).read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return []
        raise
    z = zipfile.ZipFile(io.BytesIO(raw))
    rows = []
    for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
        if not r[0].isdigit(): continue
        t = int(r[0]); t = t // 1000 if t > 10**14 else t   # nieuwere bestanden: microseconden
        rows.append((t, *map(float, r[1:6])))
    return rows

def main(months=24):
    today = date.today(); n = today.year * 12 + today.month - 1
    yms = [divmod(i, 12) for i in range(n - months, n)]
    Path("data").mkdir(exist_ok=True)
    for coin, pair in PAIRS.items():
        with ThreadPoolExecutor(8) as ex:
            rows = sorted({r[0]: r for rs in ex.map(lambda q: month(pair, q[0], q[1] + 1), yms) for r in rs}.values())
        with open(f"data/{coin}.csv", "w", newline="") as f:
            csv.writer(f).writerows(rows)
        if rows:
            print(coin, len(rows), date.fromtimestamp(rows[0][0]/1000), date.fromtimestamp(rows[-1][0]/1000), "start", rows[0][1], "eind", rows[-1][4])
        else: print(coin, "GEEN DATA")
if __name__ == "__main__": main(int(sys.argv[1]) if len(sys.argv) > 1 else 24)
