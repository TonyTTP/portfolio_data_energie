# Method note

## Scope
Winter = 15 November to 15 February. Reference: winters 2012 to 2024. Tested winter: 2025.

## Data
Wind production: RTE eCO2mix, downloaded on 2026-12-25. Capacity: RTE register of 31/12/2025.
In the tested winter, data are final until 31 December 2025, then only consolidated. One half-hour is missing.

## Indicator
Load factor = average production / average installed capacity.
Production alone is misleading: the wind fleet was multiplied by about 3.7 since 2012.

## Test
One winter = one observation, because neighbouring half-hours are almost identical.
Gap: -3.6 %, 95 % interval: -33.3 % to +26.1 %, p-value: 0.8 (Student t, 13 reference winters).

## Checks
Annual totals are within 2 % of the official SDES values (4 years).
The 3 winter definitions give the same answer. On 2000 simulations, the interval contains the true gap 94.4 % of the time.

## Limits
Few winters: only very large gaps (about 30 %) can be detected.
22 farms without a date (409 MW) are not counted, so the load factor is slightly too high.
The test compares one winter: it does not measure a trend. 