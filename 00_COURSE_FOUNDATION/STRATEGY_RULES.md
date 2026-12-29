# STRATEGY RULES (confirmed decisions)

## Strategy #1: Rubber Band (Mean Reversion)
| Rule | Buy setup | Sell setup |
|---|---|---|
| Market | Price stretched well below SMA 50 | Price stretched well above SMA 50 |
| Location | At a support zone | At a resistance zone |
| Trigger | Closed Hammer / Dragonfly Doji / Bullish Engulfing / Morning Star | Closed Shooting Star / Gravestone Doji / Bearish Engulfing / Evening Star |
| Entry | Open of the next candle | Open of the next candle |
| **Stop** ✅ | **Lower of (pattern low, support zone bottom) − 0.25 × ATR(14)** | **Higher of (pattern high, resistance zone top) + 0.25 × ATR(14)** |
| Target | SMA 50 at entry | SMA 50 at entry |
| **R:R filter** ✅ | **Skip if (target − entry) / (entry − stop) < 1.5** | Mirror |
| **Target handling** ✅ | Fixed at the SMA 50 value at entry; never moved | Mirror |
| **Breakeven** ✅ | At +1R, move stop to entry | Mirror |
| **Partials** ✅ | None (one entry, one exit) | Mirror |
| **Time exit** ✅ | Close at market if neither TP nor SL is hit within 10 candles of entry | Mirror |
| Skip when | Steep downtrend (SMA 50 falling, well below SMA 200), high-impact news, weak level, poor R:R, emotional state | Mirror |

ATR is measured on the timeframe being traded. Decided 2026-12-29.

## Strategy #2: Bullish Trend
⏳ Rules not yet confirmed (draft in `../../../00003.Course-Plan-v2.md`).
