# Null Route: Test Log

Nov 26-29, 2026 · Sami

We tested `main` after everyone's pull requests were merged, up to the final
run and the demo. All issues below are fixed or closed.

**Final status:** `check_all.py` 7 of 7, `pytest` 26 of 26, all 7 experiments
done (`results/1128-0035/`).

## Issues Found

### 1. Fake server was still a placeholder (Ugo)

- **Problem:** `tests/fake_server.py` only printed "fake_server.py not done yet".
- **Why it matters:** without it we couldn't run E6 or prove that
  `validate.py` rejects fake replies.
- **Fix (Nov 28):** Ugo pushed `fake_server.py`. Sami fixed the
  `wrong_question` mode (`dns.message.Question` doesn't exist) and added E6
  to `run_all.sh`.

### 2. PyCharm settings committed (whoever uses PyCharm)

- **Problem:** the `.idea/` folder was committed with the cache changes.
- **Why it matters:** harmless, but it's personal editor settings.
- **Fix (Nov 26):** deleted the folder and added `.idea/` to `.gitignore`.

### 3. `tc qdisc add` errors on Docker Desktop (Bradley)

- **Problem:** on Windows, `tc qdisc add` fails with "Exclusivity flag on" and
  `tc qdisc del` sometimes fails with "handle of zero".
- **Why it matters:** if network conditions silently don't apply, every
  experiment number would be wrong.
- **Closed:** `netem.sh` already clears old rules first, so it works. The
  error only happens when typing `add` by hand; use `replace` for manual
  commands.

### 4. dig from the netem container is affected by the outage (testing note)

- **Problem:** `dig` inside `netem` goes through the same shaped link, so
  during an outage the query itself is dropped.
- **Why it matters:** not a code bug, but it makes the outage test look broken.
- **Note:** during outage tests, query from the laptop with
  `python tests/client.py`.

### 5. E7 broke netem for later runs (Bradley)

- **Problem:** E7 stopped and started the `unbound` container. `netem` shares
  Unbound's network, so after the restart `netem.sh` stopped working.
- **Why it matters:** every run after the first E7 would be measured without
  the network condition.
- **Fix (Nov 26):** E7 uses `netem.sh outage`, then puts the condition back.
  Tested: stale answer in 4.0 s, TTL 30, netem still works afterwards.

### 6. E4 missing and everything ran over DoT (Bradley, Ugo)

- **Problem:** `run_all.sh` skipped E4, and all experiments used DoT because
  `TRANSPORT: dot` was fixed in `docker-compose.yml`.
- **Why it matters:** E4 (plain vs encrypted) is required.
- **Fix (Nov 26):** `TRANSPORT: ${TRANSPORT:-dot}`; `run_all.sh` picks udp or
  dot per experiment, E4 added, E3 runs over udp.

### 7. One timeout stopped the whole run (Bradley)

- **Problem:** `set -e` stopped `run_all.sh` if one lookup timed out, and E2
  lookup times drifted because each Python start takes time.
- **Why it matters:** a timeout during E7 could stop all later runs.
- **Fix (Nov 26):** removed `set -e`, `client.py` saves TIMEOUT rows, E2 waits
  by the clock (0, 5, 8, 12 s), CSVs get condition/run columns, each run gets
  its own results folder.

### 8. Port 5353 taken on Windows (setup)

- **Problem:** mDNS on Windows already uses port 5353, so the resolver wasn't
  reachable from the laptop.
- **Fix:** the laptop side uses port 5300 (still 5353 inside Docker).

### 9. CRLF line endings broke the scripts (setup)

- **Problem:** `.sh` files edited on Windows got CRLF line endings and failed
  to run.
- **Fix:** added `.gitattributes` with `* text=auto eol=lf`.

### 10. Reject counts lost on timeout (Ugo, Sami)

- **Problem:** when every reply was fake, the resolver timed out and the log
  lost how many fakes were rejected and why.
- **Fix (Nov 28):** `upstream.py` attaches the reject info to the timeout
  error, and `main.py` adds it to the log line.

### 11-13. Demo script problems (Sami)

- `/tmp` paths didn't work the same way from Git Bash, so temporary files now
  go in `logs/`.
- The encryption check searched for just "w7", which could match random
  encrypted bytes, so it now searches for "w7.lab".
- dig's query time included Docker overhead on Windows, so the demo shows the
  resolver's own time from the log instead.

## Tests Run

All on `main` on Sami's laptop, after a fresh `docker compose up -d --build`.

| Date   |                  Test                                    | Result                                              | Part tested |
| -----  | -------------------------------------------------------- | --------------------------------------------------  | ----------- |
| Nov 26 | `check_all.py`: test.lab answers 10.0.0.1                | Pass                                                | Sami        |
| Nov 26 | `check_all.py`: second lookup from cache (TTL 299 → 298) | Pass                                                | Sami, Zoya  |
| Nov 26 | `check_all.py`: nope.lab gives NXDOMAIN                  | Pass                                                | Sami        |
| Nov 26 | `check_all.py`: w1.lab over TCP                          | Pass                                                | Sami        |
| Nov 26 | `check_all.py`: 50 lookups at the same time              |Pass (50 of 50)                                      | Sami, Zoya  |
| Nov 26 | `check_all.py`: big.lab, 12 TXT records over TCP         | Pass                                                | Ugo         |
| Nov 26 | `check_all.py`: short.lab expires after 10 s             | Pass (TTL 10 again after 11 s)                      | Zoya        |
| Nov 26 | `pytest`: cache unit tests                               | Pass (16 of 16)                                     | Zoya        |
| Nov 26 | `test_validate.py`: real and forged replies              | Pass (10 of 10)                                     | Ugo         |
| Nov 26 | DNS over TLS: short.lab and big.lab                      | Pass, cache miss 49-68 ms (TLS handshake per lookup)| Ugo         |
| Nov 26 | Outage: short.lab expired, then 100% loss                | Pass, stale answer with TTL 30 after 4.0 s          | Zoya        |
| Nov 26 | Outage after the 5-minute grace window                   | Pass, SERVFAIL after 4.0 s as expected              | Zoya        |
| Nov 26 | `netem.sh` off / wifi / cellular                         | Pass, right delay, loss and rate in `tc qdisc show` | Bradley     |
| Nov 26 | Uncached lookup over DoT: off vs cellular                | Pass, 64 ms vs 371 ms                               | Bradley, Ugo|
| Nov 26 | Uncached lookup over plain DNS: off vs cellular          | Pass, 16 ms vs 139 ms                               | Ugo, Bradley|
| Nov 26 | Quick run of fixed `run_all.sh` (wifi, 1 run)            | Pass, E2/E3/E7 correct, lab reset at the end        | Everyone    |
| Nov 28 | E6 check before the final run                            | Pass, `check_all` 6 of 6, `pytest` 26 of 26         | Ugo, Sami   |
| Nov 28 | Final full run (`results/1128-0035/`)                    | Pass, all 7 experiments (see below)                 | Everyone    |

**Final run highlights:** E2 refreshed at 12 s in all 9 runs; E3 took about
29 / 72 / 207 ms (fast / wifi / cellular); E7 gave a stale answer (TTL 30) in
all 9 runs; E6 rejected all 5 attack types (15 lookups, all SERVFAIL, none
accepted), and a normal lookup afterwards worked in 14 ms.

## Checklist

- [x] Outage: stale answer when Unbound is unreachable (Zoya)
- [x] DNS over TLS works with `TRANSPORT=dot` (Ugo)
- [x] Plain DNS works with `TRANSPORT=udp`
- [x] Fake replies rejected and logged (Ugo)
- [x] Network conditions slow down uncached lookups (Bradley)
- [x] Full `run_all.sh` run fills `results/` (Bradley)
- [x] `.idea/` removed (Issue 2)
