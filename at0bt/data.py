"""Daily candles from OKX's public market-data API (no key, no account), cached as CSV.

Nothing is committed to this repository: run `python -m at0bt.data BTC-USDT` (or call `load()`) and the file is
written to ./data/ (git-ignored). Confirmed (closed) UTC days only.
"""
import csv
import json
import os
import sys
import time
import urllib.request
from dataclasses import dataclass

API = "https://www.okx.com/api/v5/market/history-candles?instId={inst}&bar=1Dutc&limit=100"
DATA_DIR = os.environ.get("AT0BT_DATA", os.path.join(os.getcwd(), "data"))


@dataclass
class Candles:
    """Parallel lists, oldest first. t = UTC open time in ms."""
    t: list
    open: list
    high: list
    low: list
    close: list
    volume: list

    def __len__(self):
        return len(self.close)

    def slice(self, a, b):
        return Candles(*(getattr(self, k)[a:b] for k in ("t", "open", "high", "low", "close", "volume")))


def _get(url, tries=4):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "at0-backtests"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get("data") or []
        except Exception:  # noqa: BLE001 - public endpoint, retry politely
            time.sleep(1.5 * (k + 1))
    raise RuntimeError(f"OKX request failed: {url}")


def fetch(inst="BTC-USDT"):
    """All confirmed daily candles for an OKX instrument, oldest first."""
    rows, after = {}, None
    while True:
        d = _get(API.format(inst=inst) + (f"&after={after}" if after else ""))
        if not d:
            break
        for r in d:
            if r[8] == "1":                       # confirmed candle
                rows[int(r[0])] = [int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])]
        after = int(d[-1][0])
        time.sleep(0.12)                          # stay well under the public rate limit
    return [rows[k] for k in sorted(rows)]


def path_for(inst):
    return os.path.join(DATA_DIR, f"okx_{inst.lower()}_1d.csv")


def save(rows, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "open", "high", "low", "close", "volume"])
        w.writerows(rows)


def read(path):
    with open(path, newline="") as f:
        rows = [[float(x) for x in r] for r in list(csv.reader(f))[1:]]
    return Candles([int(r[0]) for r in rows], *([r[i] for r in rows] for i in range(1, 6)))


def load(inst="BTC-USDT", refresh=False):
    """Cached candles for `inst` (downloads on first use)."""
    p = path_for(inst)
    if refresh or not os.path.isfile(p):
        save(fetch(inst), p)
    c = read(p)
    gaps = sum(1 for i in range(len(c) - 1) if c.t[i + 1] - c.t[i] != 86_400_000)
    if gaps:
        print(f"warning: {inst} has {gaps} gap(s) in its daily history", file=sys.stderr)
    return c


if __name__ == "__main__":
    for inst in sys.argv[1:] or ["BTC-USDT"]:
        c = load(inst, refresh=True)
        print(f"{inst}: {len(c)} daily candles -> {path_for(inst)}")
