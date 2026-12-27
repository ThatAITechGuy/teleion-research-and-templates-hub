# M03 · How dropping sold-out stores can reverse a result

This is a constructed counterexample using 20 synthetic stores. It tests an analysis choice. It does not measure a real promotion or estimate how often a sign reversal happens.

## Reproduce

Use Python 3.10 or later in this directory. Run `python3 stock.py` with assertions enabled. The command writes the default [pair table](pairs.csv) and a 390-row sensitivity table in the same directory. No network or packages are needed.

## Design

There are two opening-stock groups. Within each group, five pairs have identical untreated demand of 6, 15, 15, 15 and 15 units. The offer increases demand by four units at one store per pair. Each store sells up to its opening stock. Nothing is replenished. There is no spillover, variation in price, substitution or cross-day demand. Assignment is deterministic because both potential outcomes are specified.

| Opening units per store | Control sales | Offer sales | Change per store | Control and offer left after dropping sold-out stores | Filtered change |
| --- | --- | --- | ---: | --- | ---: |
| 16 | 6, 15, 15, 15, 15 | 10, 16, 16, 16, 16 | +1.6 | 5 and 1 | −3.2 |
| 30 | 6, 15, 15, 15, 15 | 10, 19, 19, 19, 19 | +4.0 | 5 and 5 | +4.0 |

At 16 units, control sales average 13.2 while offer sales average 14.8. Filtering by remaining stock removes the four busiest offer stores. This leaves the 10-unit offer store compared with all five controls, whose average is still 13.2. The apparent loss results entirely from changing who is compared.

The script varies stock from 1 to 30 and added demand from 0 to 12. It verifies the all-store difference against the average of extra units that fit in the remaining capacity. It checks that sales gains stay between zero and the added demand and never fall as capacity increases. Both filtered groups have observations for 234 settings. In 28 of those, the filter changes a positive difference into a negative one. Empty groups have a blank result. The grid is a design choice and the counts are not empirical rates.

## What to check in a real study

Record opening inventory before launching. Preserve assignment, compare all stores within each predeclared group, and report uncertainty at the assignment level. Track stockouts and replenishment as outcomes. Report sales of substitutes and contribution margin separately. A comparison across initial-stock groups may reflect store size, expected demand or replenishment policies. To isolate the effect of adding inventory, randomize that decision separately where feasible.

## Related evidence

[Demand Estimation under Incomplete Product Availability](https://www.aeaweb.org/articles?id=10.1257/mic.5.4.1) models incomplete availability in vending data. [In-Store Advertising with Digital Signage](https://journals.sagepub.com/doi/full/10.1177/00222429251351578) studies featured purchases across advertising campaigns. Neither source supplies the synthetic data or establishes our specific stock-by-offer comparison. The original empirical question remains open.
