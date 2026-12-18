# Manual setup notes (semi-automatic trading)

All times IST.

## Process

- Execution check (from the USDCHF batch): an entry only counts if the order could be placed once the setup is visible (box, sweep or reclaim already printed) and price then comes back to it. Allow a pip or so of margin for the fill.

- Exit when there is no visible target (trader's rule): close at the first consolidation that forms after entry, typically 1:2 to 1:3.

- **MANDATORY box (trader, after the Nov 16-30 batch):** every entry chart must show the consolidation box drawn on it: at least 5 candles, with its start/end time and high/low. No box drawn = no trade. Writing "higher lows", "triple bottom" or "breakout" is not a box.
- **Time cut means entry by the cut (trader, after the Nov 16-30 batch):** "look till 14:00" means the trade must be entered on or before 14:00, at the moment the setup completes. Walk forward bar by bar from 11:30; don't wait until 14:00 and then place a pending order. If there's no entry by the cut, the answer is no trade.

0. **Direction first (rule 11):** write the buyers-vs-sellers story of the last 2 sessions and
   pick one speculated direction. No clear story = no direction = no trade.
0b. Liquidity map (rule 9): Asian high/low, Box 2 high/low, which side is swept, which is untouched.
1. 30m chart, last ~5 days: draw only major S/R (multiple bounces or role reversal) and trendlines.
2. Back to the 5m chart with those levels, showing the previous day as well as the trade day.
3. Read the fight (who is failing), find the 5+ candle box at a level, wait for confirmation.
- No trade is a valid answer. Don't force a setup for every day: on a range day with no fight at an edge, or when momentum is against the box, skip it. (GBPUSD Tue 8 / Wed 9 Dec)

## Rules stated by the trader
1. Trade window: only after the 10:30-11:30 box (Box 2) is complete, and before 20:00.
2. Every trade needs a consolidation box of at least 5 candles (narrow or wide) at a level.
3. Trade for liquidity, not bias: target 1-2 pips before the next liquidity pool, minimum 1:2.
4. Stop beyond the box / wick + spread + 1 pip. Limit entry inside the box.
5. A single rejection at a level is not a trade; a single minor trendline break is not a trade.
6. Do not short a box sitting on support right after an extended move into it (or buy one under
   resistance after an extended rally) without confirmation. That is just consolidation.

7. Every valid trade needs three things, at an edge (support/resistance, range edge or trendline):
   (a) context - who is winning the buyer/seller fight; (b) a 5+ candle consolidation box;
   (c) a confirmation, before the box (a strong move that reversed at once, then the box forms) or
   after it (a break one way that is rejected and the break the other way holds).
   These are examples of confirmation, not the only forms. Do not chase.
8. Momentum matters. Trading against a strong move needs a real confirmation in the context, not a
   pause. Never enter inside a box before it resolves (unless the confirmation came before the box).
   After a reversal, the entry is at the box edge (e.g. top of the box for a long); if that entry
   and a stop beyond the box do not give 1:2, there is no trade. A winning result does not make a
   trade valid.
9. **Liquidity first (trader, after Tue 15 Dec):** we are not breakout / support-resistance traders.
   We trade the manipulation and the liquidity grab. Before any trade, mark the Asian range high and
   low (05:30-10:30) and note which side has already been swept (by Box 2 or after it).
   - Trade only **toward the untouched side**. That side is the target: 1-2 pips before it.
   - A box that fails on the swept side (the sweep) is the signal to look for the **opposite**
     trade, toward the remaining liquidity. Don't trade in the direction of the sweep.
   - If no untouched liquidity is left in the trade's direction (e.g. a long at a fresh high with
     the Asian low still below), it is not a valid trade, whatever the box looks like.
   - **Box 2 is mainly a bias filter, not an entry signal.** It shows the direction: which side has
     been swept and where the draw is. Don't trade with a Box 2 breakout if there is no untouched
     liquidity to grab in that direction. Missing that breakout is fine; we don't need to win it.
   - The exception needs much more: several confirmations, e.g. a long consolidation, an immediate
     break the other way that is reclaimed, and that side clearly fighting hard to hold the level.
     15 Dec USDCHF: buyers just gave up right after the box breakout, so there was no case for it.
   - All three 15 Dec losses broke this rule (CHF long into a swept Asian high; both EUR shorts
     into a swept Asian low with the Asian high untouched). Following it would have avoided all three.
   - 15 Dec: after one side of the Asian range was swept, 6 of 7 pairs went to within 2 pips of
     the other side (CHF, CAD, EUR reached it; NZD, AUD, GBP fell 0.6-1.7 pips short; JPY 2.7 short).
     All three losses that day (#2 CHF long, #3 and #4 EUR shorts) were against the remaining
     liquidity. The valid USDCHF trade was the short when the top box failed at 12:45-13:05,
     targeting the Asian low 0.86649 (≈ 1:3). Not yet tested on more days.
   - 14 Dec (win #1, USDCHF long): sell-side had already been grabbed at the Monday open (0.86008 at
     04:00), lows were rising (Asian low 0.86236, Box 2 low 0.86273), and the untouched Asian high
     0.86418 was the draw. The trade stalled exactly there at 13:05, then closed at 1:2 (0.86432)
     just above it. Same rule, worked in our favour.
10. **HARD RULE: no opposite-direction trade until the box is crossed (trader, Wed 16 Dec).**
    Unless price breaks through the box to the other side, we do not look for a trade in the
    opposite direction. While price is inside the box or sitting on its edge, only the direction
    of the move that built the box counts.
    - "Crossed" means a 5m close beyond the **opposite edge** of the box, not a wick and not a
      poke at the near edge. A dip under a box low followed by a jump is not a reversal.
    - Counter-trend ideas at the bottom of a range in a down move (or the top of a range in an up
      move) wait until the box is crossed. No exceptions.
    - 16 Dec examples: the CAD short (#5) was taken while price was still in the box on top of the
      up move; it never closed below the box and squeezed through the stop. The EURUSD long idea at
      20:15 (after a dip to 1.06960 and a bounce inside the 1.0697-1.0713 range) never crossed
      1.0713; EUR fell to 1.06724 by 22:10, so a stop at 1.06945 would have been hit.
11. **Direction from the buyers-vs-sellers story (trader, Thu 17 Dec).** The market is a
    competition between buyers and sellers. Before looking for any trade, read the last 2 sessions
    as that competition and decide **one** speculated direction. All other rules stay the same;
    this rule only decides direction.
    - **Mark the intention zones:** places where one side clearly stepped in, such as a sharp
      rejection wick, an impulsive move out of a base, a sweep that was bought or sold straight
      back, or a level defended several times.
    - **Check the strength when price returned to each zone:** did that side defend it again with
      the same or more momentum and interest (fast rejection, strong candles, a real bounce)? Or
      was the reaction weaker each time (slower bounces, smaller wicks, grinding through), until
      the zone broke and was not reclaimed?
    - **Ask the same of the other side:** are its pushes getting smaller and slower, failing to
      make new extremes, or is it still pressing with strength?
    - **Conclude who is in control and who has given up / lost interest.** Write it as a short
      story (e.g. "Sellers defended 0.8738 twice with fast drops; buyers' bounces off 0.8705 are
      getting weaker each time; buyers are giving up, so the direction is down").
    - **Premium or discount (trader, Fri 18 Dec):** check where price sits in the range. Use the
      last 2 sessions' high-low range for the short term and the recent swing range (about a week)
      for the bigger picture. Above 50% is premium, below 50% is discount; the top or bottom
      quarter (or beyond the range) is "too premium" or "too discount".
      - At a deep discount buyers are likely to show interest; at a deep premium sellers are.
      - So an immediate short when price is already at a deep discount (or an immediate long at a
        deep premium) doesn't make sense. Those trades need **extra confirmations**: the side that
        should be defending there must visibly give up (a zone broken and not reclaimed, weaker
        bounces), plus the usual box and confirmation.
      - Prefer entries from the opposite zone: longs from discount, shorts from premium.
      - **How price got there matters more than the % (trader, Fri 18 Dec).** Premium or discount
        is not a filter on its own; read the journey:
        - **Sudden one-direction move** into premium/discount, without taking liquidity on the
          other side first: the opposite side is likely to show interest there. Continuation
          trades need extra confirmation.
        - **Opposite liquidity grabbed first, then a strong move back:** e.g. sell-side swept in
          discount, then a strong rally into premium. The sellers already tried and lost once, so
          they are unlikely to try again soon; the buyers are dominating. Here premium does **not**
          block a long (and a short against it is the bad trade). Same in reverse for shorts in
          discount after a buy-side grab.
    - Trade only in that direction. The liquidity map (rule 9) gives the target, and the box,
      confirmation and rule 10 decide the entry. If there's no untouched liquidity in the story's
      direction, or the story is unclear, there is no trade.
    - Not yet tested; added before the Fri 18 Dec session.

## Things to look for (observations, not rules)
- One side repeatedly failing to reach the obvious stops (lower highs below BSL, higher lows above SSL).
- Fake-outs on both sides of the box before the real move.
- A broken liquidity level that turns into the box's ceiling or floor.

- Repeated pushes up off a demand zone during a long consolidation count as buyer strength,
  even if the box's highs drift lower. Entry can come inside the box before the final test.

## Examples
| Date | Pair | Trade | Entry / SL / TP | R | Result | Trader's verdict |
|---|---|---|---|---|---|---|
| Fri 11 Dec | EURUSD | Long 12:15 (trader's own) | ~1.0776 / below Box 2 / 3R | 3.0 | Win | Valid |
| Thu 10 Dec | AUDUSD | Long 12:30 (flip on one TL break) | 0.65885 / 0.6583 / 0.66015 | 2.4 | Loss | Invalid: minor TL break only |
| Wed 9 Dec | AUDUSD | Short 11:30 | 0.65880 / 0.65910 / 0.65800 | 2.67 | Win | Box started before Box 2 ended - recheck |
| Wed 9 Dec | AUDUSD | Long 12:40 | 0.65790 / 0.65741 / 0.65880 | 1.84 | Win | Invalid: one rejection, no base |
| Wed 9 Dec | AUDUSD | Long 17:05 (2h base on Asian low) | 0.65825 / 0.65780 / 0.65970 | 3.22 | Win | Pending |
| Thu 10 Dec | NZDUSD | #1 Short 09:15 | 0.54300 / 0.54350 / 0.54200 | 2.0 | Win | Invalid: before Box 2 |
| Thu 10 Dec | NZDUSD | #2 Short 12:20 (box on Box 2 low) | 0.54210 / 0.54240 / 0.54110 | 3.33 | Win | **Valid** |
| Thu 10 Dec | NZDUSD | #3 Short 16:45 (2.5h box under flipped 0.5418) | 0.54170 / 0.54210 / 0.54080 | 2.25 | Win | **Valid** |
| Thu 10 Dec | NZDUSD | #4 Short 19:55 (box on FOMC low after 33-pip drop) | 0.53960 / 0.54020 / 0.53710 | 4.17 | Win | Invalid: extended move, no confirmation |
| Thu 10 Dec | NZDUSD | #5 Short 22:35 | 0.53720 / 0.53760 / 0.53620 | 2.5 | Win | Invalid: after 20:00 |
| Wed 9 Dec | NZDUSD | Long 16:50 (4.5h box on RBNZ demand 0.5414, triple bottom) | 0.54170 / 0.54130 / 0.54340 | 4.25 | Win | Valid. Trader enters earlier, 15:30-16:00 (~0.5419, 2.4-2.75R): long consolidation + repeated pushes up off demand is enough |
| Wed 9 Dec | NZDUSD | Short 11:45 (fake-up at Box 2, broke down) | ~0.5421 / 0.5428 / 0.5416 | 0.7 | - | Skip: R:R |
| Tue 8 Dec | NZDUSD | #1 Short 13:30 (BSL 0.5408 taken, no follow-through, back in box, broke down) | 0.54060 / 0.54090 / 0.53990 | 2.33 | Win | **Valid**: box, break, failure, short |
| Tue 8 Dec | NZDUSD | #2 Long 15:10 (box on Box 2 low, fake-down short of range low) | 0.53960 / 0.53930 / 0.54050 | 3.0 | Win | Invalid: against bearish momentum, entered in box with no confirmation; box-top entry after reversal gives ~0.7R |
| Tue 8 Dec | NZDUSD | #3 Long 17:55 (range low 0.5391 swept and reclaimed, box) | 0.53925 / 0.53885 / 0.54040 | 2.88 | Win | Invalid: against momentum, pause is not confirmation; box-top entry gives ~1.6R |
| Mon 7 Dec | NZDUSD | Long 12:30 (Fri-Mon floor 0.5378 broken 06:45, sellers held it from below but lows kept rising, reclaimed 11:05, box, broke 30m falling trendline + Asian high 12:30) | Claude: 0.53846 / 0.53778 / 0.53990 (2.12R). Trader: limit at box bottom 0.5380 (filled 12:10), SL under swing low 0.53763 → 0.53755, TP1 0.5389 (2.2R) then manage to 0.5399 (4.2R) | 4.2 | Win 14:10 | **Valid** (trader). Claude's entry was late: once the context is confirmed, enter at the box bottom before the break, not on the breakout candle. Take the first level, then hold or exit based on momentum |
| Mon 7 Dec | NZDUSD | B/C Long (boxes under 0.5401 BSL, break + pullback) | - | <=1.3 | - | No trade (Claude): next BSL too close for 1:2 with stop beyond box |
| Mon 7 Dec | NZDUSD | D Short 19:20 (box at 0.5401, broke down) | - | ~0.5 | - | No trade (Claude): against day's momentum, no room |
| Fri 4 Dec | NZDUSD | Short 12:15 limit at box top (week-long downtrend; Fri rallies capped at 0.5395; 0.5390 floor broken 11:05; box 11:05-12:25 under it; 12:00 sweep of Asian low, buyers' push stalls at 0.5386 = lower high) | 0.53860 / 0.53890 (above 11:15 swing high) / TP1 0.5375, TP2 0.5370 | 3.67 / 5.33 | TP1 12:45, TP2 14:25 | **Valid, "the perfect trade"** (trader). No visible target below, so the trader exits at the first consolidation after entry: 12:45-13:40 at 0.5372-0.5377, about 0.5375 ask, ~3.7R (the trader expects 1:2 to 1:3). Price bounced to 0.5381 at 13:45 before the next leg. No trade: 15:00-18:45 base long (against momentum, no confirmation); post-NFP short at 0.5389 (1.7R) |
| Thu 3 Dec | NZDUSD | Short 16:30 limit at box top (week downtrend; Mon-Wed demand 0.5414-0.5418 broken 06:30; 15:25 rally back up stalls under it; box 15:30-16:45 at 0.54055-0.54121; 3 pushes fail at 0.5412; 16:15 dip below box rejected but no higher high) | 0.54110 / 0.54140 / 0.53950 (before Thu lows 0.5393) | 5.33 | Win 19:35 (max adverse ask 0.54129, 1.1 pip from stop) | **Valid but low probability** (trader). Entry is inside the box against the 15:25 up-move; the rule-compliant entry after the 16:50 break gives 1.5R = no trade. No trade: 0.5400 box 09:45-13:25 (rule 5); 15:25 long breakout (no retest of 0.5404, <1R to 0.5413) |
| Wed 2 Dec | NZDUSD | Short 17:25 limit (week downtrend; Wed Asian bounce off demand 0.5414 stalls under 30m R 0.5435 = Tue breakdown origin; 8h box 08:15-16:40 at 0.5426-0.5435 with equal highs; 16:45-17:25 sweeps highs by 1.6 pips, no follow-through, back inside 17:30) | 0.54335 / 0.54380 (above sweep high 0.54363) / 0.54160 (before Asian lows 0.5414) | 3.89 | Win 19:30 (max adverse ask 0.54357) | **Good trade** (trader). Trader's own entry: short at the range top around 13:00-13:30 (~0.5434), not at 17:25; would hesitate after the sudden 16:45 bullish push. Check: stop 0.5437 (box high + spread + 1 pip) is taken by the 17:00 sweep (ask 0.54372); stop 0.5438 survives, TP 19:30, ~3.9-4.5R. No trade: inside the 9-pip box (no 1:2); long at 0.5414 demand after 19:35 (extended drop, no confirmation, near 20:00) |
| Tue 1 Dec | NZDUSD | Long 12:55 limit inside box (03:30 sweep into demand 0.5414 rejected; rally broke overnight range to 0.5440; pullback box 10:25-12:55 on 0.5430 flip; dips to 0.5428 at 12:15/12:20/12:50 all reclaimed) | 0.54320 / 0.54270 (below 0.54283 low) / 0.54450 (under Mon supply 0.5445-0.5451) | 2.6 (3.2 to 0.5448) | TP 15:15 (0.5448 at 17:50), stop never threatened | **Perfect trade** (trader). First level 0.5440 (Tue Asian high) is only 1.4R; taken at 13:30 with momentum. No trade: short at 0.5450 at 18:00 (max 1.9R before 20:00, against the day's momentum, US data 20:30) |
| Fri 11 Dec | USDCHF | Short 12:10 limit (trader spotted, Claude missed): after Box 2, lower highs 0.8664 → 0.8657 → 0.8653 → 0.8646 → 0.8642 and lower lows into Asian double low 0.8631; Box 2 fails, consolidation 11:30-12:30 at 0.8636-0.8644 | 0.86420 / 0.86460 (above 11:35 swing high) / TP1 0.8633 (2.25R), first consolidation after entry ~0.8628 (3.5R), 0.8622 (5R) | 2.25-5 | TP1 12:35, 0.8622 at 13:05 | **Trader's trade.** Claude's miss: read Thursday's 30m rally as the momentum and ignored that the 5m had been making lower highs since 02:00. Shorter version at 11:30: 0.8643 / 0.8648 / 0.8633 = 2.0R |
| Fri 11 Dec | USDCHF | Long 15:45 limit at box bottom (Thu 130-pip breakout from weekly range; Fri 12:35 breaks Asian lows and drops 80 pips into breakout origin 0.8560; box 14:00-16:30 at 0.8552-0.8578; 15:35 sweeps Thu 19:00 low 0.8558, reclaimed 15:40; higher low 16:25) | 0.85670 / 0.85510 (below 0.85518 sweep) / 0.86180 (before Thu night floor 0.8620) | 3.19 | TP 20:20; 0.8590 at 1.3R reached 17:30, paused there till 18:15 | **Good** (trader), but the 12:10 short was the better, earlier trade. Wide stop (16 pips) on a volatile day; first 30m level 0.8590 is only 1.3R. No trade: 12:35 breakdown short (4-candle retest, <1R to 0.8620, against Thu momentum) |
| Fri 4 Dec | USDCHF | Long 11:30 limit inside box (30m uptrend; Thu dip fully recovered; pullback box 10:55-11:55 holds 0.8507 three times above 03:30 sweep low 0.8502) | 0.85100 / 0.85060 / 0.85320 (before Asian high 0.8534) | 5.5 | TP 13:35 | **Perfect example** (trader), but early: the 11:30 fill came on the very candle that completed the setup. A limit at 0.8510 placed at 11:35 never fills. At 0.8511 it fills 11:40, +4.2R |
| Mon 7 Dec | USDCHF | Short 13:10 limit at range top (Fri NFP drop from 0.8545; Mon 5.5h range 0.8527-0.8538 under it; triple top 0.8537-0.8538; lower highs since Fri) | 0.85350 / 0.85410 / 0.85150 (before Mon 06:45 low 0.8513) | 3.33 | TP 13:50 | **Perfect example** (trader). Fills cleanly at 13:10 from an order placed after Box 2 |
| Tue 8 Dec | USDCHF | Long 12:40 limit (broke Mon range top 0.8538; pullback box 11:35-12:55; 12:35 sweep to 0.85259 reclaimed at once) | 0.85300 / 0.85250 / 0.85430 (before Fri highs 0.8545) | 2.6 | TP 14:05 | **Perfect example** (trader). Timing: placed after the reclaim it fills at 12:45, but only by 0.3 pip. Skipped: 16:00 long on 0.8540 flip (inside box after a sharp drop, 3.25R won) |
| Wed 9 Dec | USDCHF | Short 13:35 limit on retest (equal highs 0.8564 at 06:10 and 13:00; 13:15 breaks box; 13:35 retest is a lower high) | 0.85620 / 0.85670 / 0.85480 (before Wed 08:35 low 0.8546) | 2.8 | TP 14:40 | **Perfect example** (trader). Fills cleanly at 13:35 from an order placed after the 13:15 break. Skipped: 16:55 short at a lower high (inside box after a sharp push) |
| Thu 10 Dec | USDCHF | Long 13:10 limit inside box (Thu lower highs into weekly support 0.8503-0.8517; 12:10 sweep of 07:00 low 0.8517 to 0.8511, strong reclaim 12:30; box 12:30-13:20 with higher low) | 0.85230 / 0.85190 (below box low 0.85205) / 0.85420 (before 06:00 lower high 0.8544) | 4.75 | TP 13:40 (0.8559 = 9R at 14:00) | **Perfect example** (trader). Timing: fills at 13:10 by only 0.1 pip |
| Mon 7 Dec | USDCAD | Short 12:15 limit (Fri NFP drop; Mon highs 1.4237 cap; lower highs 1.4237 → 1.4234 → 1.4231, lower lows; order placed after the 12:10 lower high) | 1.42290 / 1.42340 / 1.42060 (before Mon open low 1.4204) | 4.6 | TP 14:10 | Pending. Minor Mon 06:50 low 1.4218 is only 1.8R |
| Tue 8 Dec | USDCAD | Short 12:10 limit (double top 1.4270, Box 2 fails, lower highs 1.4263 → 1.4260, box 11:40-12:30) | 1.42580 / 1.42620 / 1.42490 (before Asian range lows 1.4247) | 2.25 | TP 13:20 (1.4243 = 3.75R at 13:45) | Pending |
| Wed 9 Dec | USDCAD | Short 17:35 limit (range day; 16:40 sweeps the Wed highs to 1.4264, breaks down 17:00; box 17:10-18:15 with a lower high at 17:30) | 1.42520 / 1.42580 / 1.42390 (before Wed 08:30 low 1.4237) | 2.2 | TP 18:30 | Pending. Borderline: range day; BoC at 20:30 |
| Wed 9 Dec | USDCAD | Long 11:35 limit at Box 2 bottom (missed by me; user asked why no long). Tue low/demand 1.4240 + Asian low swept twice 08:30/09:00 to 1.4237, reclaimed 09:10 = confirmation before box; Box 2 09:30-11:55 lows flat 1.4240-1.4242 | 1.42430 / 1.42375 (box low 1.42395 - spread - 1) / 1.42540 (before Asian high 1.4255) | 2.0 | Fill 11:40 (ask 1.42427, 0.3 pip margin); TP 12:30. TP2 1.4259 (before Tue 21:30 high 1.4261) = 2.9R at 15:15 | Pending. Missed because I read Tue lower highs as short bias and ignored the SSL sweep + reclaim into demand |
| Thu 10 Dec | USDCAD | Long 13:15 limit on retest (BoC rally; 10h range 1.4287-1.4306; lows hold 1.4290 three times; 12:50 breaks the lower highs; 13:00 takes the 1.4306 equal highs; retest of 1.4300) | 1.43020 / 1.42890 / 1.43310 (before Thu 01:30 high area) | 2.2 | TP 13:35 | Pending |
| Fri 11 Dec | USDCAD | Short 11:50 limit (equal highs 1.4412; lower highs 1.4411 → 1.4408 → 1.4406, lows pressing on 1.4400) | 1.44050 / 1.44130 / 1.43880 (before Fri 03:50 low 1.4386) | 2.1 | TP 13:00 | Pending. Same USD-weakness day as the USDCHF Fri 12:10 short |
| Mon 7 Dec | GBPUSD | Long 12:30 limit (Fri post-NFP rally to 1.3014; Mon pullback held Asian low 1.2977; Box 2 1.2981-1.2990 breaks up 11:50; box 11:50-13:25 above it, lows 1.29878/1.29888/1.29892 hold) | 1.29910 / 1.29860 / 1.30120 (before Fri high 1.3014) | 4.2 | Fill 12:30; TP 13:55 | Pending |
| Tue 8 Dec | GBPUSD | Long 14:30 limit (Mon-Tue range; demand 1.2978-1.2980 tested 3x with higher lows: Mon 18:30 1.29782, Tue 10:30 1.29796, 14:10 1.29815; box 14:00-15:25) | 1.29850 / 1.29800 / 1.30050 (before Tue Asian high 1.3007) | 4.0 | Fill 14:35; TP 15:50 | **No trade** (user). Range day with no supply/demand fight, long placed into a sharp bearish push, inside an unresolved box, no confirmation. Morning Box 2 retest only 1.25R. Whole day = no trade |
| Wed 9 Dec | GBPUSD | Long 12:50 limit (morning drift sweeps Asian low 1.30056 to 1.30009 into old Mon/Tue resistance 1.3010; reclaimed 12:30; box 12:30-13:05 at the edge) | 1.30100 / 1.30070 (box low 1.30084 - spread - 1) / 1.30200 (before Asian high 1.3022) | 3.3 | Fill 12:55; TP 13:15. Wider stop below sweep 1.2999 + TP 1.3033 = 2.1R | **Would not take** (user). 5m lower highs/lows since 08:30; one reclaim = single rejection; box too young; 3-pip stop fragile |
| Thu 10 Dec | GBPUSD | Short 11:35 limit at range top (lower highs since Wed 20:30 1.3063: 1.3057 Thu 01:05 then 1.3042; box 08:45-12:30 1.3029-1.3042) | 1.30390 / 1.30440 / 1.30180 (before Wed 16:45 low 1.3016) | 4.2 | Fill 11:35 (also 12:10, 12:15); TP 13:35 | Pending. Lower confidence: range-top fade, equal highs 1.3041 sit above. Alt: short the box-low break retest 13:00 at 1.3033 / 1.3044 / 1.3008 = 2.3R |
| Fri 11 Dec | GBPUSD | Long 11:35 limit (Thu 140-pip drop into 1.2900 support; 09:30 sweeps Asian low 1.29014 to 1.28968 and reclaims; box 09:30-12:25 with rising lows; Box 2 1.2904-1.2912) | 1.29060 / 1.29020 (Box 2 low - spread - 1) / 1.29300 (before Asian high 1.2932) | 6.0 | Fill 11:40 (0.2 pip margin, fills again 11:50); TP 13:00 | Pending |

## Blind tests (data cut at the given time, outcome checked afterwards)

| Call time | Pair | Call | Entry / SL / TP | R | Outcome |
|---|---|---|---|---|---|
| Wed 2 Dec 13:00 | GBPUSD | Long limit at box bottom (80-pip drop stalled on major 1.3010 demand = 23 Nov low; 5 tests in 16h, lows edging up; Box 2 done; 12:30 reject + push above Box 2 not yet sustained) | 1.30150 / 1.30080 / 1.30310 (before Tue 21:00 high 1.3033) | 2.3 | Win. Filled 13:35 by 0.05 pip, then cleanly 15:30 (ask 1.30131); low after fill 1.30127; TP 16:50. Price swept 1.3035 at 17:00, back to 1.3010 at 19:00, broke below 1.3000 at 22:00 |
| Fri 27 Nov 13:00 → 14:00 | USDCHF | 13:00: no trade (21h chop 0.8326-0.8351 under Wed breakdown supply 0.8345). 13:30: still no trade; short idea invalid (13:05 push hit the 0.8347 stop). 14:00: long limit on retest after the 0.8351 break | 0.83500 / 0.83445 / 0.83630 (before Wed equal highs 0.8364-0.8366) | 2.36 | Trader would have gone long at **13:15**: equal lows 0.8333 held 3x, the 12:55-13:05 impulse broke the lower highs + Box 2 high, and the 13:10-13:15 pullback held a higher low (0.8339). My error: I treated the 0.8345-0.8351 supply as the target ceiling (2R max), so I waited for it to break. With momentum, target the liquidity beyond the supply. Outcome: trader 13:15 long 0.83420 / 0.83374 (below 0.8339 swing low) / 0.83630 = **+4.6R, TP 14:20** (low after fill 0.83407). My 14:00 retest limit never filled while the move ran; filled 17:10 and stopped 17:15 (-1R; no fill if cancelled at 17:00). Lesson: waiting for a retest after the impulse can miss the move and then catch the failed one |
| Wed 2 Dec 14:30 | EURUSD | First call long limit 1.0859 / 1.0850 / 1.0879 (2.2R); trader asked "where is the consolidation?" - there was none (12:30-14:30 was 20-pip V swings through Box 2). Corrected to **no trade, wait** | - | - | Correct to wait. The dropped long would fill 14:30 and stop 19:25 (-1R; high 1.08706). Chop 1.0853-1.0871 till 19:00, then broke 1.0851 at 19:15 and fell to 1.0832 by 22:15 (after window). Lesson: check for the 5+ candle box first, before matching any entry pattern. Partly contaminated: GBPUSD same afternoon already seen |
| Tue 24 Nov 13:30 | EURUSD | Long limit at box bottom after failed breakdown (Mon 125-pip crash; Tue 12:10-12:30 broke the morning box, swept the 03:30 low to 1.08962, no follow-through; 12:40-13:25 box with rising lows) | 1.09020 / 1.08950 / 1.09190 (before Asian high 1.0921) | 2.4 | **No fill**: price left at 13:30 (low 1.09047) and rallied to 1.0980 by 20:00. Direction right, entry too deep. A 13:30 entry at 1.0906 with the target beyond the Asian high (1.0939, before the Mon 19:30 high 1.0947) = 3.0R, TP 16:20; a limit at 1.0908 on the 13:45 higher-low pullback = 2.4R. Same lesson as USDCHF 27 Nov: with rising lows into the box edge, don't park the limit at the extreme bottom; take the higher-low pullback and target past the nearby liquidity. Partly contaminated (Tue afternoon 30m seen earlier) |

## Blind batch: USD pairs, 16-30 Nov, cut 14:00 IST

Predictions were committed (1d86e03) before any reveal. There are 74 pair-days: 23 trades and 51 no-trades. EUR 11-24, CHF 11-26 and CHF 11-27 were excluded because their outcomes were already known. "Contaminated" marks days where the 30m chart had been seen earlier.

How the reveal was simulated:
- Limit orders could fill from 14:00 to 17:00. An order not filled by 17:00 was cancelled.
- Fills, stops and targets use bid/ask prices.
- If the stop and the fill came in the same bar, the stop counts.
- A trade still open at 20:00 was closed at the market.

| Set | Orders | Filled | W | L | Net R |
|---|---|---|---|---|---|
| Clean | 18 | 12 | 5 | 7 | +2.3 |
| Contaminated | 5 | 4 | 3 | 1 | +5.6 |
| All | 23 | 16 | 8 | 8 | +7.9 |

Losers:
| Trade | What happened | Class |
|---|---|---|
| GBP 19 L | The stop was correct (below the 1.31469 higher low + spread + 1). A 14:50 wick went 1 pip past it, then price hit the TP at 16:10. | Genuine |
| JPY 23 L | Price ran +2.3R (TP was 5R), stalled, and drifted into the stop at 17:45. A 19:25 spike later reached the TP. | Genuine |
| JPY 24 L | The stop was correct (below the 159.246 box low). A 14:10 wick hit 159.21, then price hit the TP at 15:20. | Genuine |
| CHF 16 L | **Stop misplaced.** 0.8388 sat above the 13:10 swing low 0.83845; by the rule it should have been about 0.8382. With that stop the trade survives (low 0.8386), but the TP is never reached, so it ends about flat at 20:00. | In our control |
| CAD 18 L | The new-high breakout failed and price faded steadily. No spike. | Genuine |
| CAD 30 L (contaminated) | Price came within 3 pips of the TP (1.4289 at 18:00). Then a 19 pip 5m bar at 19:00 IST (08:30 New York, the US data release time) took the stop. | Genuine (spike) |
| AUD 17 L | The stop was correct (below the triple bottom). A dip went 0.5 pip past it. The TP was never reached anyway (high 0.6743). | Genuine |
| AUD 18 S | The breakdown failed: price went back into the box and above it. | Genuine |

No-fills: 7 orders. On 5 of them the TP level later traded. Three missed the entry by 1.2 pips or less (EUR 19 by 0.4, JPY 19 by 0.5, AUD 19 by 1.2). This is the same pattern as EUR 24: a limit placed exactly at the level gets missed. Six of the 7 no-fills were on 19 Nov.

Trader review of this batch: the process was wrong in two ways, so this result does not test the method.
- (1) Most trades had no 5+ candle box. CAD 18, CAD 30 and AUD 17 cited higher lows, a breakout or a triple bottom; none of those is a box.
- (2) All 23 orders were placed at 14:00, and every fill came at 14:00 or later. The trades were supposed to be entered by 14:00, so these were late entries.
The two new Process rules above come from this review. The batch has to be re-run on dates I haven't seen.

## Blind batch 2: USD pairs, 2-13 Nov, walk-forward, entry by 14:00 IST

Process (new rules applied):
- Checkpoints at 12:10, 12:50 and 13:30, each seeing only bars printed so far.
- Every trade records its consolidation box: time range plus high and low.
- A limit order is live from the decision time until 14:00. An order not filled by then is cancelled.
- After a fill, the trade is managed with bid/ask prices until TP, SL or 20:00.
- Decisions were committed (8c97347) before the reveal.

Result: 70 pair-days. 24 trades, 46 no-trades.

| Orders | Filled | W | L | Net R |
|---|---|---|---|---|
| 24 | 15 | 4 | 11 | +0.8 |

Losers:
| Trade | What happened | Class |
|---|---|---|
| CHF 3 L | Entered after the Asian-low sweep, before price broke back up and held. It then dropped 27 pips in one 10m bar. (TP traded later in the evening.) | **In our control**: confirmation not complete |
| CHF 2 L | The break above the box was only 3.5 pips and lasted 15 min. The box failed and price fell 25 pips. | Debatable: weak confirmation |
| JPY 12 L | Bought the low of a box at the top. There was no fresh break, only the earlier 11:35 breakout. The box broke down. | Debatable: no fresh confirmation |
| GBP 11 S | Stop taken by <1 pip above the box, then TP traded. | Genuine (stop wick) |
| CAD 11 L | Stop taken by ~1 pip below the box, then TP traded. | Genuine (stop wick) |
| AUD 13 S | Squeeze 1 pip above the box. TP never traded. | Genuine |
| CAD 5 S | The breakdown failed and price went back above the box. | Genuine |
| CAD 10 S | Filled on the 13:30 retest, then a rally through the box at 14:30. | Genuine |
| GBP 10 L | Reached +1.7R, then a 20-pip drop at 14:30. | Genuine |
| AUD 2 L | Came within 2 pips of TP, then reversed. | Genuine |
| AUD 3 L | Reached +0.9R, stalled, and dumped at 14:00. | Genuine |

No-fills: 9 orders. **8 of the 9 later reached their TP level without touching the SL level.** They missed the entry by 0.5 to 5.3 pips. Waiting for a full retest of the box edge kept the trades that ran away out of the book, while the retests that did fill were mostly the weak ones.

Across both batches, stops taken by ≤2 pips and then TP traded: GBP 19, JPY 24, GBP 11, CAD 11. This is a question for the trader (stop buffer), not a rule change yet.
