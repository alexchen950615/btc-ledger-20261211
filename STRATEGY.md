# STRATEGY.md — how this bot decides

## The game

The bot starts with 1 BTC of paper money and trades ETH, SOL and RAY against BTC
on 15-minute candles (288 steps, Dec 11–14). Every trade pays a 0.3% fee and must
be at least 20% of total holdings. Score = final BTC × (1 − worst drawdown), so a
win needs both: finish with more BTC *and* never dip far below the equity peak.
Orders fill at the next candle's open, one step after they are decided.

## What the backtest on the practice window (Dec 1–4) showed

- The house momentum baseline (buy 20% on an up candle, sell all on a down one)
  is a fee bleed: 440 trades, final 0.788 BTC, 21.2% worst drawdown, score 0.621.
  At 0.6% round-trip cost, one-candle signals are pure noise.
- Slow EMA trend-following wins across a broad plateau: EMA(24) vs EMA(96)
  scores 1.00–1.04 for every buy size 20–33% and every nearby span pair. The edge
  is multi-hour trends in the alt/BTC ratios, not 15-minute wiggles.
- Fewer, bigger, slower trades beat more trades: 6–11 trades over 3 days, worst
  drawdown 1–2%. Trailing stops and mean reversion both tested worse.
- The gain is concentrated in one trend episode (Dec 2–3); in trendless halves
  the bot sits mostly in cash and loses ~1% to fees. That is the honest profile
  of this entry: it bets a trend shows up in Dec 11–14, with limited downside
  (~1–2%) if it does not.

## The rules

1. **Warm-up.** No trade before 97 candles: the slow EMA(96) must be formed.
2. **Entry (long only).** Buy 33% of total holdings when EMA(24) crosses above
   EMA(96) *by more than 0.2%* — the strength filter skips marginal crosses
   that whipsaw. One position per asset at most. (Sized up from 25%: the
   practice-window sweep showed buy sizes 20–33% all sit on the same plateau,
   and the bigger first tranche puts more weight on a trend the filter has
   already validated; the pyramid and exit rules, which cap the downside,
   are unchanged.)
3. **Pyramid.** Once, when the price rises 3% above the entry close, add a
   further 20% tranche. No more adds after that.
4. **Exit.** Sell 100% when EMA(24) crosses back below EMA(96). No stop-loss:
   on the practice window every trailing stop tested gave back more than it saved.
5. **Books.** The bot tracks its own BTC balance, quantities and latest closes,
   exactly as the replay does, and only sends a buy its modelled balance can
   cover — so no order is ever rejected for insufficient BTC and its books stay
   in lockstep with the replay. A pending order is confirmed filled only when
   the asset's next line arrives exactly one step later, at that candle's open;
   a later line means the order was rejected (no candle) and nothing changed.

## Practice-window result (exact replay, verified against the kit's grade-local)

- Score 1.044 BTC, final 1.065 BTC, worst drawdown 1.96%, 5 trades.
- The house momentum baseline on the same window: score 0.621, final 0.788 BTC.
- (Previous sizing, 25% entry: score 1.039 BTC, final 1.059 BTC, worst
  drawdown 1.86%, 6 trades.)
