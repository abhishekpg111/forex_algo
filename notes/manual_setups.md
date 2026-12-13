# Manual setup notes (semi-automatic trading)

All times IST. Charts: 5m with 30m major levels.

## Rules stated by the trader
1. Trade window: only after the 10:30-11:30 box (Box 2) is complete, and before 20:00.
2. Every trade needs a consolidation box of at least 5 candles (narrow or wide) at a level.
3. Trade for liquidity, not bias: target 1-2 pips before the next liquidity pool, minimum 1:2.
4. Stop beyond the box / wick + spread + 1 pip. Limit entry inside the box.
5. A single rejection at a level is not a trade; a single minor trendline break is not a trade.
6. Do not short a box sitting on support right after an extended move into it (or buy one under
   resistance after an extended rally) without confirmation. That is just consolidation.

## Things to look for (observations, not rules)
- One side repeatedly failing to reach the obvious stops (lower highs below BSL, higher lows above SSL).
- Fake-outs on both sides of the box before the real move.
- A broken liquidity level that turns into the box's ceiling or floor.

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
