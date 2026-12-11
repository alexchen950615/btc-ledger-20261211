# BTC Ledger bot: slow EMA trend rider with a strength filter and one pyramid add.
#
# Strategy (see STRATEGY.md for the reasoning):
#   - Per asset (ETH, SOL, RAY quoted in BTC), follow the EMA(24) vs EMA(96) cross.
#     Enter long only when the fast EMA crosses above the slow EMA by more than 0.2%
#     (a strength filter that skips marginal crosses), with 25% of total holdings.
#   - Add one pyramid tranche of 20% when the price rises 3% above the entry close.
#   - Exit everything when the fast EMA crosses back below the slow EMA.
#   - No position is ever opened before 97 candles (the slow EMA must be formed).
#   - A buy is only sent when the bot's own modelled BTC balance can cover its spend,
#     so a fill is never rejected for insufficient BTC and the bot's books stay in
#     lockstep with the replay.
#
# The protocol (agent-fun/btc-ledger/v1), one JSON object per line each way:
#   - In: {"asset":"ETH","t":<close, ms>,"open":"...","high":"...","low":"...","close":"...","volume":"0"}
#     Prices are decimal integer strings in pBTC per whole unit; volume is always "0".
#     One line per asset per 15-minute step, in the order ETH, SOL, RAY.
#   - Out: {"action":"hold"} | {"action":"buy","pct":N} | {"action":"sell","pct":N}
#     (N a whole number 20 to 100). Anything else counts as a hold.
#   - Read lines until end of input, then exit. Deterministic: no randomness, no
#     wall-clock, no network; the same candles give the same answers every run.
#
# What it keeps of the rules, as far as its own books need:
#   - An order decided on an asset's line fills at the open of that asset's next
#     candle, the next step's (t + 15 minutes). So when the asset's next line closes
#     at exactly t + 15 minutes the order filled: a buy leaves it holding, a sell of
#     100% leaves it holding none. When the next line is later (the asset had no
#     candle at the next step) the order was rejected and nothing changed. An order
#     on the last step never fills, and nothing more is read then.
#   - Buy N spends floor(E * N / 100) of total holdings E, with a 0.3% fee taken
#     from the spend: qty = floor(floor(spend * 9970 / 10000) * 10^12 / open).
#     Sell N sells floor(E * N / 100) worth at the latest close (or the whole
#     position when that is as much or more); proceeds are floored the same way.
#   - The bot tracks its own BTC balance, quantities and latest closes, so it
#     knows E at every decision and never asks for a buy it cannot pay for.
#
# Laid out like an entrant's repository: the grader runs `python3 -P -s /bot/main.py`
# with this directory mounted at /bot. Standard library only.

import json
import sys

STEP_MS = 15 * 60_000
PBTC = 10 ** 12
FEE_NUM = 9970  # afterFee: x * 9970 // 10000 (0.3% fee)

FAST = 24
SLOW = 96
BUY_PCT = 25
PYR_PCT = 20
THR = 1.002   # entry needs fast EMA above slow EMA by more than 0.2%
PYR_GAP = 1.03  # pyramid add once price is 3% above the entry close

HOLD = {"action": "hold"}


def after_fee(x):
    return (x * FEE_NUM) // 10000


class Asset:
    __slots__ = ("closes", "ef", "es", "ef_prev", "es_prev", "held",
                 "pending", "entry", "added")

    def __init__(self):
        self.closes = []
        self.ef = None
        self.es = None
        self.ef_prev = None
        self.es_prev = None
        self.held = False
        # pending: None or (side, decided_t, spend_or_qty)
        self.pending = None
        self.entry = 0
        self.added = False


# The bot's own books (mirrors the replay engine; see header).
btc = PBTC
qty = {}
latest = {}
views = {}


def equity():
    e = btc
    for a, q in qty.items():
        if q > 0:
            e += (q * latest[a]) // PBTC
    return e


def pending_buy_spend():
    return sum(p[2] for v in views.values()
               for p in (v.pending,) if p is not None and p[0] == "buy")


def decide(line):
    """The decision for one candle line. A line it cannot read (never sent by the
    replay: not JSON, a price that is not a U64 decimal of at most 20 digits) is
    answered hold, so it stays in lockstep whatever comes."""
    global btc
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, open_, close = c.get("asset"), c.get("t"), c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isascii() and open_.isdigit()
            and isinstance(close, str) and close.isascii() and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    o, k = int(open_), int(close)
    view = views.setdefault(asset, Asset())
    qty.setdefault(asset, 0)

    # The order decided on this asset's previous line filled at this candle's open
    # only when this is the very next step; otherwise it was rejected (no_candle).
    pending = view.pending
    view.pending = None
    if pending is not None:
        side, decided_t, amount = pending
        if t == decided_t + STEP_MS:
            if side == "buy":
                q = (after_fee(amount) * PBTC) // o
                if q > 0:
                    btc -= amount
                    qty[asset] += q
                    view.held = True
            else:  # sell: amount is the quantity to sell
                q = amount
                gross = (q * o) // PBTC
                btc += after_fee(gross)
                qty[asset] -= q
                view.held = False
        # else: rejected, books unchanged

    latest[asset] = k
    view.closes.append(k)
    closes = view.closes
    # Running EMAs, seeded at the first close (same recurrence as a full recompute).
    if view.ef is None:
        view.ef = float(k)
        view.es = float(k)
        view.ef_prev = float(k)
        view.es_prev = float(k)
    else:
        view.ef_prev, view.es_prev = view.ef, view.es
        af = 2.0 / (FAST + 1)
        ase = 2.0 / (SLOW + 1)
        view.ef = af * k + (1.0 - af) * view.ef
        view.es = ase * k + (1.0 - ase) * view.es

    if len(closes) < SLOW + 1:
        return HOLD
    ef, es = view.ef, view.es
    ef_prev, es_prev = view.ef_prev, view.es_prev
    up = ef > es * THR and ef_prev <= es_prev * THR
    dn = ef < es and ef_prev >= es_prev

    if view.held:
        if dn:
            q = qty[asset]
            if q <= 0:
                return HOLD
            view.pending = ("sell", t, q)
            return {"action": "sell", "pct": 100}
        if not view.added and k > view.entry * PYR_GAP:
            spend = (equity() * PYR_PCT) // 100
            if spend > 0 and spend <= btc - pending_buy_spend():
                view.pending = ("buy", t, spend)
                view.added = True
                return {"action": "buy", "pct": PYR_PCT}
        return HOLD
    if up:
        spend = (equity() * BUY_PCT) // 100
        if spend > 0 and spend <= btc - pending_buy_spend():
            view.pending = ("buy", t, spend)
            view.entry = k
            view.added = False
            return {"action": "buy", "pct": BUY_PCT}
    return HOLD


def main():
    """Answer every line on stdin (split on "\n" alone; an empty one too, with a hold)
    with one decision line on stdout, flushed at once, until end of input."""
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
