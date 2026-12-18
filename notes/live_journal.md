# Live Trade Journal

Only real trades that have closed go here. Blind tests and backtests live in `manual_setups.md`.
Times are IST. Risk is shown in $ and R.

---

## #1 — Mon 14 Dec 2026 · USDCHF long · WIN +2R (≈ +$30)

| Field | Value |
|---|---|
| Direction | Long, limit at the bottom of the consolidation box |
| Entry | 0.86322 (filled ≈ 12:17) |
| Stop (initial) | 0.86267 (5.5 pips below the box low, plus spread and buffer) |
| Target | 0.86544 (≈ 1:4) |
| Risk | $15. On a $5,000 account (balance ≈ $4,616) with a drawdown floor near $4,500, that is ≈ 13% of the $116 drawdown buffer |
| Exit | Stopped at the trailed 1:2 level, 0.86432 (≈ 13:30–13:35) |
| Result | +11 pips, **+2R, ≈ +$30** |

**Context**
- After Box 2, USDCHF was building a box on support at the session lows.
- Claude's live scan that morning flagged only a USDJPY long (limit 161.550 / SL 161.475 / TP 161.700). The trader did not take it.
- The trader asked for a recheck on CHF and went long at the bottom of the box.

**How it played out**
- 12:17–12:50: flat. Price chopped around entry, and the wait was hard.
- ≈13:05: price ran into the **Asian high (0.86418–0.86421)** and was rejected. 1:2 (0.86432) was not quite reached.
- The trader moved the stop to breakeven.
- 13:28: the London push broke the Asian high and 1:2 was hit (0.86442). The high after entry was 0.86475 (≈ +$41 open).
- ≈13:30: a sharp pullback. The trader moved the stop to 1:2 (0.86432) and was taken out on the drop. Price kept falling hard afterwards (0.86376 by 13:35).

**Lessons**
1. **Liquidity sat between entry and target.** The Asian high was the first obvious stall. Next time, plan for it before entry: take a partial there, or set the TP 1–2 pips below it if it already gives 1:2.
2. **Trailing the stop to 1:2 with price only 1 pip above it means you'll almost certainly be taken out.** It was acceptable here because it locked in the day, and the drop that followed proved it right. Still, a stop just below the last higher low (around 0.8640) would have been the more structural choice.
3. **Breakeven after a rejection at liquidity was reasonable.** It removed the risk without giving up the trade.
4. **Risk size vs the drawdown buffer:** the account is $5,000 with a drawdown limit around $4,500, leaving ≈ $116 of room before this trade. At $15 a trade that is about 7 straight losses before the limit. Today's +$30 widens the buffer to ≈ $146 (about 9 losses). Keep risk fixed at $15 while rebuilding toward breakeven, and re-size only as the buffer grows.
5. **Missed runners:** other pairs the trader had read ran to 1:3–1:4 without them. Don't chase them. This is more evidence for the open question of entering on the first pullback rather than waiting at the box edge.

**Emotional note:** nervous through the flat period and the rejection at the Asian high, but the plan was followed and the profit was locked in. A green day.

**After the close**
- Price went nowhere for about 2 hours after the stop at 1:2, sitting right where the trade closed. It never came back to breakeven.
- About 15:30 it broke out of the box above the Asian high and ran to 0.86510 by 15:35. That's about 1:3.4 from the original entry, so holding would have paid more.
- **How it felt:** some regret at seeing 1:3 without me, but more relief. Sitting through two dead hours with an open trade would have been mental torture. Closing at 1:2 was the price paid for peace of mind, and I'd make that trade-off again at this stage. A calm 2R beats a stressful 3R that might have come to nothing.
- **Afterwards:** I didn't take the follow-up CHF long from the 15:20 scan. I didn't trust a long after the morning's resistance at the Asian high, and I chose to wait for either side to confirm. It broke up without me, and I didn't chase it.

---

## #2 — Tue 15 Dec 2026 · USDCHF long · LOSS −1R (≈ −$11.62)

| Field | Value |
|---|---|
| Direction | Long, buy limit on the retest of the box / Monday high |
| Planned | Buy limit 0.86800 · SL 0.86767 · TP 0.86865 (2R) |
| Entry | 0.86807 (filled 12:35, during the UK unemployment release spike) |
| Stop | 0.86759 (4.8 pips; below the box low 0.86786 + spread + buffer) |
| Target | 0.86865 (1 pip under today's high 0.86875); ≈ 1.2R from the actual fill and stop |
| Risk | Planned $10; slippage made it ≈ $11.62 (≈ 0.18 lots, ≈ $2.42/pip) |
| Exit | Stopped at 0.86759, 13:05 |
| Result | −4.8 pips, **−1R, ≈ −$11.62** |

**Context**
- The dollar was strong across the board after Monday evening's rally. USDCHF was in a steady 30m uptrend on a rising support trendline, at a one-month high.
- A 13-candle box formed 10:35–11:40 (0.86786–0.86825) right on Monday's high (0.86803). It broke up at 11:45, was rejected back into the box, then broke up again at 12:10.
- Claude graded it **B**, not A: price was very stretched (≈ 400 pips in 3 weeks, no real pullback), the stop was tight against the 0.9-pip spread, and the only target liquidity (today's high) was close.
- GBPUSD was skipped because of the 12:30 UK unemployment release.

**How it played out**
- 12:35: the news spike filled the order at 0.86807 with a big bearish candle (low 0.86797). Price bounced to 0.86844 (+0.6R) by 12:41.
- 12:45: sold back down; the 12:45 candle closed at 0.86778, **below the box low**. Sellers pushed to 0.86773 three times but couldn't go lower.
- 12:50–13:00: buyers fought back into the box and price returned to breakeven (0.86807) but was sold again at entry.
- 13:05: a sharp dollar sell-off hit every pair in the same candle (USDCAD −10 pips, EURUSD +5, AUDUSD to a new high). USDCHF fell to 0.86740 and took the stop.

**Lessons**
1. **The dollar picture warned against it.** AUDUSD and NZDUSD were sitting on support, so a dollar pullback was always likely. Before buying a USD pair, check that the other side of the dollar isn't at support.
2. **Buying a stretched move without a pullback is lower odds.** A long consolidation and breakout was a fair reason to take it, but after a run with no pullback the cleaner trade may be the reversal, which is what came.
3. **Don't let a limit sit through news.** The fill came on the release spike, with slippage, and turned a $10 plan into $11.62. Pull resting orders before red-folder news and re-place them after.
4. **A 5m close back below the box was the signal.** The plan had a rule for it (close back below 0.86786 = the reason for the trade is gone). Cutting there, or at the return to breakeven at 13:00, would have been about −$6 or ≈ $0 instead of −$11.62. Decide in advance whether that rule means "exit" or "warning only".
5. **Fair trade, bad outcome.** It followed the rules: box at an edge, confirmation, limit entry, stop beyond the box. Not a mistake, just a B setup that didn't work.

**Emotional note:** worried as soon as it filled on a bearish candle. Eyes were straining and I didn't want to keep watching the chart. It felt like "we're screwed" as it went towards the stop, then hope when buyers pushed back to breakeven, then frustration when it got sold again. I chose not to close early and let the stop do its job. Afterwards: the short was the better side, and I should have got out at breakeven once it broke the box low.

---

## #3 — Tue 15 Dec 2026 · EURUSD short · LOSS −1R (≈ −$11.30)

| Field | Value |
|---|---|
| Direction | Short, sell limit at the top of the box under the morning ceiling |
| Planned | Sell limit 1.07370 · SL 1.07399 · TP 1.07312 (Claude's numbers, given before the full rule check) |
| Entry | 1.07386 (filled 13:30 on a spike up to the ceiling; slippage from the limit) |
| Stop | 1.07440 (5.4 pips, above the 1.07392 ceiling) |
| Target | 1.07312 (above the box low 1.07310); ≈ 1.4R from the actual fill and stop |
| Risk | ≈ $11.30 |
| Exit | Stopped at 1.07440, ≈ 13:55 |
| Result | −5.4 pips, **−1R, ≈ −$11.30** |

**Context**
- EURUSD had made lower highs all day (1.07459 → 1.0742 → 1.07392 → 1.07386). The morning ceiling at 1.0737–1.0739 had capped price from 09:10 to 11:30.
- After the 11:30 flush to 1.07217, an 8-candle box formed 12:45–13:20 (1.07310–1.07373) right under the ceiling.
- The view: the dollar is strong on the higher timeframes, and the 13:05 drop was only a pullback. NZDUSD and AUDUSD had started falling too.
- Claude first suggested the short, then re-checked it rule by rule when asked: **grade C, not valid.** The true ceiling was 1.07392, so a rule-based stop (1.07405) left only 1.7R to the box low, and there was no confirmation (no break and failure). By then the order had already filled.

**How it played out**
- 13:30: a spike to the ceiling filled the order at 1.07386, then price swung down to 1.07335 and back.
- 13:35–13:45: buyers kept pressing 1.0740 on the ask, but candles closed under the ceiling.
- 13:50: the 5m candle closed **above the ceiling** at its high (1.07423). The reason for the trade was gone.
- 13:55: price ran to 1.07451 and took the stop.

**Lessons**
1. **Run the rule check before placing the order, not after.** The checklist (box, context, confirmation, correct stop, ≥ 1:2) said no, but the order was already live.
2. **A level tested many times tends to break.** The ceiling had been touched about 20 times since 09:00. Each test weakens it, and a short with no break-and-fail confirmation was a bet that it would hold one more time.
3. **Measure the stop from the real high.** The ceiling was 1.07392, not 1.07386. One pip changed the trade from 2R to 1.7R, below the minimum.
4. **A spike fill at the level is a warning, not a gift.** It filled on a push higher, and price closed above the level 20 minutes later.
5. **Same lesson as #2:** decide in advance what a 5m close through the level means. Exiting at the 13:50 close would have cost ≈ −$8 instead of −$11.30.

**Emotional note:** asked Claude to double-check instead of just agreeing, but the order filled before the answer came back. Felt it was a bad trade that shouldn't have been entered. Planned to stop for the day if it hit the stop.

---

## #4 — Tue 15 Dec 2026 · EURUSD short (re-entry) · LOSS −1R (≈ −$11, exact $ to confirm)

| Field | Value |
|---|---|
| Direction | Short, re-entry after #3 when price fell back below the old ceiling |
| Entry | ≈ 1.07386 (same price as #3), ≈ 14:25 |
| Stop | ≈ 1.07451, the 13:55 high (≈ 6.5 pips) |
| Target | No take-profit at the first liquidity |
| Risk | ≈ $11 (approximate) |
| Exit | Stopped ≈ 16:05 |
| Result | **−1R, ≈ −$11** |

**Context**
- After #3 was stopped, EURUSD chopped 1.0739–1.0745 above the broken ceiling, then fell back under it at 14:25. That looked like a breakdown in the original direction, so the trader re-entered short.
- This was the third trade of the day, taken after the planned two-loss daily stop.
- Session efficiency (11:30–15:30, all pairs) was 0.04, the choppiest of the last 11 trading days. EURUSD's 30m candles changed direction 7 times in 4 hours.

**How it played out**
- 14:25–15:10: price fell to **1.07283 (≈ +1.6R)**, right into the liquidity zone (box low 1.07310 / 12:20 low 1.07269). A target 1–2 pips before it (1.07312) was touched at 14:55 and 15:10.
- 15:15–15:25: a straight reversal, four green candles back to 1.0742.
- 15:25–16:00: stuck just under the stop, then 16:05 pushed through 1.07451.

**Lessons**
1. **Bank at the first liquidity on a choppy day.** The trade reached the planned liquidity twice. A TP at 1.07312 would have been a ≈ +1.1R win.
2. **Move the stop to breakeven at +1R.** +1R (≈ 1.07321) was reached at 14:55. That alone turns this into a scratch.
3. **Respect the daily stop.** Two losses was the stated limit. A third trade after two losses is a revenge trade even when the setup looks right.
4. **Don't re-sell a level that has already broken.** The ceiling broke up at 13:50, so it was no longer a clean edge, just the middle of a chop zone.
5. **Spot the range day early.** After a big trend (Fri 11 Dec and Monday evening's dollar rally), tight ranges by 11:30 are a sign of a rotation day: fade edges only after a fake-out, target the other side, take profit early, stop after one loss.

**Emotional note:** re-entered because price was moving in my direction again and broke support. Watching it go to 1.5R and come straight back was infuriating. The market had no direction all day. After this one hit, I closed the platform for the day. Three losses gave back everything earned on Monday, and it felt really bad.

---

## #5 — Wed 16 Dec 2026 · USDCAD short · LOSS −1R (≈ −$10, exact $ to confirm)

| Field | Value |
|---|---|
| Direction | Short, sell limit inside the box on top of the swept highs |
| Entry | 1.44454 (filled ≈ 12:20) |
| Stop | 1.44503 (4.9 pips, above the box high 1.44472 + spread + buffer) |
| Target | 1.44352 (≈ 2R) |
| Risk | ≈ $10 (approximate) |
| Exit | Stopped at 1.44503, ≈ 13:15 |
| Result | −4.9 pips, **−1R, ≈ −$10** |

**Context**
- USDCAD swept the Asian high (1.44442) and yesterday's high (1.44459) at 10:30, then built a 2-hour box at 1.44423–1.44472. Rule 9 pointed down, toward the untouched Asian low (1.44165).
- Claude graded the drawn plan **C+**: right direction, but the entry was inside the box and the break below had not held. The valid trigger was a 5m close below 1.44390, then a hold.
- The trade was taken around the breakdown, just before the 12:30 UK data.

**How it played out**
- 12:30–12:35: the break went to 1.44377, about +1.5R, but no 5m candle closed below 1.44390.
- 12:35–12:55: price stalled around 1.4440 with no follow-through.
- 13:00–13:15: a straight squeeze back through the box high took the stop. CAD then ran to 1.4473 by 14:35.
- The rest of the dollar never agreed. GBP fell about 30 pips on the UK data, and AUD and NZD made new lows. The dollar was strong, not weak.

**Lessons**
1. **Dollar cross-check:** a USD trade needs at least two other dollar pairs confirming the same direction. Every other pair said dollar strength.
2. **A break is a close plus a hold.** The breakdown candle was the liquidity grab, taking the long stops under the box. Selling it made us the liquidity again.
3. **No entries around high-impact news,** on any pair. The fake break happened on the 12:30 UK release.
4. **The far Asian side is low probability on breakout days with a big Asian range.** 11-week study: when the Asian session broke yesterday's range and the Asian range was ≥ 1.5× normal, the opposite side was reached only about 42% of the time (CAD was 1.5×, CHF 2.1× today).

**Emotional note:** took it after the breakout. Seeing it reach 1:1.5 and then come all the way back to the stop was frustrating.

---

## #6 — Wed 16 Dec 2026 · USDJPY short · BREAKEVEN 0R

| Field | Value |
|---|---|
| Direction | Short from the top range after the 13:35 spike high |
| Entry | 162.088 (after the 13:35–13:45 spike to 162.202; exact time to confirm) |
| Stop | 162.189 (10.1 pips, above the spike high) |
| Target | 161.886 (2R) |
| Exit | Closed at breakeven, ≈ 18:50 |
| Result | **0R, ≈ $0** |

**Context**
- USDJPY swept the Asian high at 10:30 and spiked to 162.202 at 13:35. It then ranged 162.04–162.20 with lower highs (162.202 → 162.153 → 162.140). The Asian low (161.683) was the untouched draw below.
- This was the second trade of the day, taken right after the CAD loss, against the plan to wait for an A-grade setup only.
- The dollar cross-check failed. GBP, AUD and NZD were at new lows, so the dollar was strong.

**How it played out**
- 17:00–17:25: the range broke and price fell to **161.927, ≈ +1.55R**, about 4 pips short of the target.
- That move took the intraday sell-side (the 12:30 low 161.998 and the 15:00 lows near 162.02), then bounced straight back.
- 18:30–18:50: price came back to about 162.07, and the trade was closed at breakeven.

**Lessons**
1. **Target the liquidity, not a fixed 2R.** The stall point was just past the intraday lows (161.93–161.99). The rule is 1–2 pips before the next liquidity, and if that is under 1:2, skip the trade.
2. **Breakeven after a near-miss protected the day.** One loss and one scratch, not two losses.
3. **Check the state of mind.** The trade was taken in a "fuck it" mood after a loss. The result was fine, but the reasoning is what decides the next one.

**Emotional note:** "Fuck it, I took the second trade." Frustrated after the CAD loss. It came within a few pips of 1:2, then came back, and I closed at breakeven.

---

## #7 — Fri 18 Dec 2026 · AUDUSD long · LOSS −1R

| Field | Value |
|---|---|
| Direction | Long, limit at the bottom of the afternoon range |
| Entry | 0.64632 (filled ≈ 16:15; exact time to confirm) |
| Stop | 0.64582 (5 pips, under the equal lows ≈ 0.6461) |
| Target | 0.64784 (2 pips under today's high 0.64786), ≈ 3R |
| Risk | ≈ $10 (approximate; exact $ to confirm) |
| Exit | Stopped at 0.64582, ≈ 20:10 |
| Result | −5 pips, **−1R, ≈ −$10** |

**Context**
- AUDUSD rallied through Asia (0.64433 → 0.64669) without taking the Asian low, then made the day's high 0.64786 at 12:15. After that it made lower highs for 4 hours (0.64756 → 0.64747 → 0.64729 → 0.64704).
- Lows kept landing at the same level (0.64627, 0.64631, 0.64626), which left equal lows just under the entry.
- Price sat at 87% of the two-session range (premium), reached by a one-way move with the Asian low still untouched.
- Claude's check at 16:00 said **not valid**: 1.7R from market, no 5m close above the 0.64704 box top, and equal lows right where the stop would sit. The valid version was a sweep of 0.6463 and a reclaim, then a long.

**How it played out**
- 16:15–20:05: price stayed in a 0.6461–0.6472 range for about 4 hours. The best point was 0.64721 at 18:50 (≈ +1.8R).
- The lows kept coming back to ≈ 0.6461 (16:35, 16:45, 18:00, 19:15). The 19:15 dip missed the stop by about a pip.
- 20:10: the equal lows broke and took the stop.

**Lessons**
1. **Equal lows under the stop get taken.** The stop was 2–3 pips below a growing pool of sell-side liquidity, so it was the obvious target.
2. **No confirmation, no trade.** The box top was never closed above. The rule-based entry was a sweep of the lows and a reclaim, not a buy above them.
3. **The day's real move was a stronger dollar.** EUR, JPY, CHF and CAD all moved in the dollar's favour after the 11:35–12:05 fake moves. Buying AUD against that was trading yesterday's story.
