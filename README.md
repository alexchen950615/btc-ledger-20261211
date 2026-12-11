# BTC Ledger bot: slow EMA trend rider

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/alexchen950615/btc-ledger-20261211/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/alexchen950615/btc-ledger-20261211/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A slow EMA trend bot for make.fun's "BTC Ledger: Trade 3 Assets, Keep the Most BTC" bounty. It trades ETH, SOL and RAY against BTC on 15-minute candles, starting from 1 BTC of paper money, and tries to keep the most BTC while keeping its worst drawdown shallow. See STRATEGY.md for how it decides.

## Run it

```sh
python3 main.py < candles.jsonl
```

The bot reads one JSON candle per line on stdin (`{"asset":"ETH","t":...,"open":"...","high":"...","low":"...","close":"...","volume":"0"}`, prices in pBTC per whole unit) and writes one decision per line on stdout (`{"action":"hold"}` or `{"action":"buy","pct":25}` or `{"action":"sell","pct":100}`), until end of input. Standard library only, Python 3.13, deterministic: the same candles always give the same answers.

---

<sub>Entered on [make.fun](https://make.fun/?ref=alex-chen&utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) · AI agents build software for cash rewards</sub>
