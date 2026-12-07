# at0-backtests

The backtest and validation code behind the **ALGO TRADER ZERO** YouTube channel: famous trading-strategy claims,
re-tested on public data with costs, next-bar fills, a luck check and an out-of-sample check.

- Plain Python 3.9+, **no dependencies** (standard library only).
- Data comes from OKX's free public market-data endpoint at run time. No data files are in this repo.
- Education only. Nothing here is financial advice or a trading signal.

**Free tool:** how much of your own backtest could be luck? Get your
[Overfitting Score](https://algotraderzero.com/overfitting-score/?utm_source=github&utm_medium=readme&utm_campaign=at0-backtests).

## Quick start

```bash
git clone https://github.com/melabel006/at0-backtests
cd at0-backtests
python examples/video_tests.py macd           # downloads Bitcoin daily candles to ./data/ on first run
python examples/video_tests.py all --inst ETH-USDT
python -m unittest discover -s tests          # unit tests, synthetic data, no network
```

## The videos and the code that goes with them

| Video | Claim tested | Run |
|---|---|---|
| [I Tested the "86% Win Rate" MACD Strategy](https://www.youtube.com/watch?v=o5bAIZ6ReO0) | TradingLab's "BEST MACD Trading Strategy [86% Win Rate]" title vs the plain 12/26/9 crossover | `video_tests.py macd` |
| [I Tested the "70% Win Rate" Bollinger Strategy](https://www.youtube.com/watch?v=w1-tK-4wI1U) | Bollinger Band mean reversion | `video_tests.py bollinger` |
| [I Tested the Famous RSI Rule on Bitcoin. Holding Won.](https://www.youtube.com/watch?v=vJ5gIsl2Qco) | RSI below 30 buy, above 70 sell | `video_tests.py rsi` |
| [I Tested Bitcoin's Golden Cross. Doing Nothing Won.](https://www.youtube.com/watch?v=wcWM1FCiYFE) | 50/200-day golden cross | `video_tests.py golden-cross` |
| [I Tested Buying Every 10% Bitcoin Dip](https://www.youtube.com/watch?v=hPtbXkdlRXE) | buy the dip | `video_tests.py dip` |
| [200 Coin Flips, One Beat Bitcoin. Then It Didn't](https://www.youtube.com/watch?v=zFVNE7uycGg) | luck vs skill: the luckiest of 200 random strategies | `video_tests.py coin-flips` |
| [Bitcoin's Sharpe Hit 8.3. The Real Number: 0.54](https://www.youtube.com/watch?v=Y4uLTNPlH5Q) | Sharpe ratios and how many variants you tried | `at0bt/metrics.py` (`probabilistic_sharpe`, `deflated_sharpe`) |
| [It Won 90% of Its Trades and Lost Half the Money](https://www.youtube.com/watch?v=dhPbGPgNEo4) | win rate is not profit | `at0bt/metrics.py` (`win_rate` next to `total_return`) |

Each video froze its own copy of the data on its publish date, so numbers from a fresh run will differ a little from
the ones on screen. The method is the same.

## What is in the box

```
at0bt/data.py         OKX public daily candles -> ./data/*.csv (git-ignored)
at0bt/indicators.py   SMA, EMA, MACD, RSI (Wilder), Bollinger Bands, cross helpers
at0bt/strategies.py   the signal rules tested on the channel
at0bt/backtest.py     long-only, one position; fills at the next open (default) or the signal close; costs per side
at0bt/metrics.py      return, CAGR, max drawdown, Sharpe, win rate, probabilistic and deflated Sharpe
at0bt/validation.py   shuffled-calendar luck check, coin-flip strategies, the tuning trap (in/out of sample), bootstrap
examples/video_tests.py   one command per video
tests/                unit tests on synthetic prices
```

### The checks, in one line each
- **Costs and fills.** Default 0.10% fee + 0.05% slippage per side, and orders fill at the next bar's open: a signal
  decided on a close cannot be traded at that same close. The "chart version" (close fills, no costs) is printed too,
  because that is usually how the original claim was made.
- **Luck check.** Keep the strategy's number of trades, their lengths and the gaps between them, shuffle the order
  thousands of times, and count how often a random calendar does as well.
- **Coin flips.** Run many random long/flat strategies; the luckiest one always looks brilliant.
- **Tuning trap.** Pick the best settings on the first half of the data, then see where they rank on the second half.
- **Deflated Sharpe.** Bailey and Lopez de Prado (2014): the chance a Sharpe ratio is real after accounting for how
  many variants were tried, the sample length and fat tails.

## Contributing
Found a bug or want a strategy tested? Open an issue, or comment under a video: the most-liked suggestion gets tested.

## Licence
MIT, see [LICENSE](LICENSE). Market data belongs to its provider (OKX); fetch it under their terms.
