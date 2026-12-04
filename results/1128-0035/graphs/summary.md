# Results summary: 1128-0035

Made by `scripts/make_graphs.py` from the CSVs and logs in this folder. Times are medians.

## E1: Cache

Cache hit rate: 450 of 900 queries answered from the cache (50%).

| Condition | Miss (resolver ms) | Hit (resolver ms) |
| --- | --- | --- |
| Fast (2 ms) | 3.55 | 0.42 |
| WiFi-like (15 ms) | 16.94 | 0.44 |
| Cellular-like (60 ms) | 62.06 | 0.48 |

## E2: TTL expiry

TTL seen at each time, runs 1 / 2 / 3.

| Lookup at | Fast (2 ms) | WiFi-like (15 ms) | Cellular-like (60 ms) |
| --- | --- | --- | --- |
| 0 s | 10, 10, 10 | 10, 10, 10 | 10, 10, 10 |
| 5 s | 4, 4, 4 | 4, 5, 4 | 4, 5, 4 |
| 8 s | 1, 2, 2 | 1, 1, 1 | 2, 2, 2 |
| 12 s | 10, 10, 10 | 10, 10, 10 | 10, 10, 10 |

## E3: TCP fallback (big.lab)

| Condition | Client ms (3 runs) | Resolver ms (median) | Records | Bytes to/from Unbound |
| --- | --- | --- | --- | --- |
| Fast (2 ms) | 28 to 31 | 12.0 | 12 | 3,232 (TCP fallback 3 of 3) |
| WiFi-like (15 ms) | 71 to 73 | 53.9 | 12 | 3,232 (TCP fallback 3 of 3) |
| Cellular-like (60 ms) | 204 to 209 | 190.3 | 12 | 3,232 (TCP fallback 3 of 3) |

## E4: Plain DNS vs DNS over TLS

180 of 180 lookups correct.

| Condition | Plain DNS (ms) | DoT (ms) | DoT slower by |
| --- | --- | --- | --- |
| Fast (2 ms) | 15 | 72 | 4.8x |
| WiFi-like (15 ms) | 26 | 138 | 5.2x |
| Cellular-like (60 ms) | 71 | 366 | 5.2x |

## E5: 50 lookups at the same time

| Condition | Correct | Median ms | 95th percentile ms | Slowest ms |
| --- | --- | --- | --- | --- |
| Fast (2 ms) | 150 of 150 | 414 | 745 | 834 |
| WiFi-like (15 ms) | 150 of 150 | 437 | 748 | 2,060 |
| Cellular-like (60 ms) | 150 of 150 | 405 | 705 | 807 |

## E6: Fake replies

| Attack | Lookups | Result | Fake replies rejected | Reason in log |
| --- | --- | --- | --- | --- |
| wrong_id | 3 | SERVFAIL after 4.0 s | 6 | wrong_id |
| wrong_question | 3 | SERVFAIL after 4.0 s | 6 | wrong_question |
| malformed | 3 | SERVFAIL after 4.0 s | 6 | malformed |
| unrelated | 3 | SERVFAIL after 4.0 s | 6 | unrelated_answer |
| wrong_source | 3 | SERVFAIL after 4.0 s | 6 | wrong_source |

Total fake replies rejected: 30.
Back on Unbound afterwards: w3.lab NOERROR in 14 ms.

## E7: Stale answer during an outage (extension)

Average of the 3 runs.

| Condition | Before the outage | During the outage | Stale answers |
| --- | --- | --- | --- |
| Fast (2 ms) | 19 ms, TTL 10 | 4,021 ms, TTL 30 | 3 of 3 |
| WiFi-like (15 ms) | 32 ms, TTL 10 | 4,024 ms, TTL 30 | 3 of 3 |
| Cellular-like (60 ms) | 76 ms, TTL 10 | 4,022 ms, TTL 30 | 3 of 3 |

## Failed lookups

Normal lookups that failed: 0 of 1593.
Plain UDP queries to Unbound that needed a retry: 7 of 1071.
