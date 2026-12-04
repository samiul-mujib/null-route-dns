# Null Route - DNS Resolver

CSC 4220 project (Option 2: Private and Secure DNS Resolver)
Team: Sami, Zoya, Ugo, Bradley

Our resolver gets DNS queries over UDP and TCP, caches answers until their TTL
runs out, asks our own Unbound server (plain DNS or DNS over TLS), switches to
TCP when a reply is too big, and throws away fake replies. If Unbound is down,
it can answer with a recently expired answer instead of failing (our extension).

## Software we used

Tested on Windows 11 with Docker Desktop (WSL2) and Git Bash. Python versions are
pinned in `requirements.txt`. We didn't copy any code samples, datasets or images;
the only packet captures are our own, recorded inside the lab during the demo.

| Name | Version | License | Used for |
| --- | --- | --- | --- |
| Python (container image) | 3.12-slim | PSF | resolver and fake server containers |
| dnspython | 2.7.0 | ISC | building/parsing DNS messages, TCP and DoT queries |
| pytest | 8.3.3 | MIT | unit tests |
| matplotlib | any recent | PSF-based | graphs (`make_graphs.py`) |
| Unbound + OpenSSL | from Alpine 3.20 | BSD-3-Clause / Apache-2.0 | lab DNS server, DoT certificate |
| nicolaka/netshoot | latest | Apache-2.0 | tc/netem, dig, tcpdump |

## Setup (do this once)

You need:

* Docker Desktop (on Windows it sets up WSL2 for you, restart when it asks)
* Git
* Python 3.11 or newer, then run `pip install dnspython pytest matplotlib`
* dig (already on Mac/Linux, Windows people can use the netem container, see below)

## Starting the lab

```bash
git clone https://github.com/samiul-mujib/null-route-dns.git
cd null-route-dns
./scripts/make_cert.sh          # makes the lab's DoT certificate (once)
docker compose up -d --build
```
Then check it works:

```bash
dig @127.0.0.1 -p 5300 test.lab                               # Mac/Linux
docker compose exec netem dig @172.28.0.20 -p 5353 test.lab   # Windows (works for everyone)
```

You should get `test.lab. 300 IN A 10.0.0.1`. If you run it again the TTL is
below 300, which means the answer came from our cache.

Ports: on your laptop the resolver is on **5300** (5353 is often taken by mDNS
on Windows). Inside the Docker network it's still 5353.

## The lab

| Container | IP | What it does |
| --- | --- | --- |
| `unbound` | 172.28.0.10 | our DNS server for the zone `lab.` (port 53, DoT on 853) |
| `resolver` | 172.28.0.20 | our Python resolver (port 5353, 5300 on the laptop) |
| `netem` | shares unbound's network | adds delay / loss to Unbound's traffic |
| `fake` | 172.28.0.30 | fake DNS server for the security test (only with `--profile attack`) |

Settings you can change when starting the resolver (defaults in brackets):

* `TRANSPORT` - `udp` or `dot` [dot]
* `UPSTREAM_IP` - which server the resolver asks [172.28.0.10 = Unbound]
* `FAKE_MODE` - attack the fake server uses: `wrong_id`, `wrong_question`,
  `malformed`, `unrelated`, `wrong_source` [wrong_id]

Example: `TRANSPORT=udp docker compose up -d resolver`

## Commands we use a lot

```bash
docker compose up -d --build          # start / rebuild
docker compose restart resolver       # after you change python code
docker compose logs -f resolver       # see the log lines
./scripts/netem.sh wifi               # fast / wifi / cellular / outage / off
python tests/client.py test.lab -n 3  # test client
python tests/check_all.py             # quick health check (7 checks)
python -m pytest -q                   # unit tests (26)
docker compose down                   # stop everything
```

Windows: run the .sh scripts from Git Bash.

## Testing

* `python tests/check_all.py` - 7 checks against the running lab (normal lookup,
  cache, NXDOMAIN, TCP, 50 at once, big.lab over TCP, TTL expiry). Add `--quick`
  to skip the 11 s expiry wait. Should say **7 of 7 passed**.
* `python -m pytest -q` - 26 unit tests: cache (`tests/test_cache.py`) and the
  reply checks fed with fake replies (`tests/test_validate.py`).

## Running the experiments

```bash
./scripts/run_all.sh              # everything, about 15-25 min
./scripts/run_all.sh wifi 1       # one condition, one run (quick try)
```

It runs E1-E5 and E7 three times under each network condition (fast, wifi,
cellular), then E6 (fake replies) once at the end. Results go to a new folder
`results/<date-time>/` with one CSV per experiment and the resolver logs.

| | Experiment | What it shows |
| --- | --- | --- |
| E1 | Cache | 50 names asked twice: miss vs hit, hit rate |
| E2 | TTL expiry | short.lab (TTL 10) asked at 0, 5, 8, 12 s |
| E3 | TCP fallback | big.lab (~3 KB) retried over TCP |
| E4 | Plain vs DoT | 10 uncached names over udp and over dot |
| E5 | Concurrency | 50 lookups at the same time |
| E6 | Fake replies | all 5 attack types rejected (resolver pointed at the fake server) |
| E7 | Outage | stale answer while Unbound is unreachable |

Our final results are in `results/1128-0035/`.

Tip: TTL 300 in a result means the answer came from Unbound (cache miss), a lower TTL means it came from our cache.

## Making the graphs and tables

```bash
python scripts/make_graphs.py results/1128-0035
```

This reads the CSVs and logs of one run and saves to `results/1128-0035/graphs/`:

* `e1_cache.png` - cache miss vs hit under each network condition
* `e4_udp_vs_dot.png` - plain DNS vs DNS over TLS
* `summary.md` - every table and number from the Results section of our report

Run it on a new results folder to make graphs for your own run.


## Demo

```bash
./scripts/demo.sh        # all 6 steps, press Enter to go on
./scripts/demo.sh 4      # only one step
```

Shows the cache, TCP fallback, DNS over TLS, fake replies rejected, plain vs
DoT timing on a WiFi-like link, and the stale answer during an outage.

## Other files

* `report/` - our final report (PDF)
* `TEST_LOG.md` - issues we found while testing and how we fixed them
* `AI_USE.md` - how we used AI in this project and how we checked it

## Test names in our zone (lab/unbound.conf)

* `test.lab` - A record, TTL 300, normal lookups and cache test
* `short.lab` - A record, TTL 10, for the TTL expiry test
* `big.lab` - TXT, around 3 KB, too big for UDP so it should go to TCP
* `nope.lab` - doesn't exist, should give NXDOMAIN
* `w1.lab` to `w50.lab` - lots of names for cache hit rate and parallel tests

## Who did what

* Sami - `listener.py`, `main.py`, `config.py` (UDP/TCP listener, the lookup flow,
  putting everything together), repo and lab setup, `check_all.py`,
  `test_validate.py`, fixes to `run_all.sh` / `client.py`, E6 setup, test log,
  final experiment runs, demo (`demo.sh` and the video)
* Zoya - `cache.py` (TTL expiry, thread lock, stale answers for the extension),
  `test_cache.py`
* Ugo - `upstream.py` (UDP, TCP fallback, DNS over TLS with certificate check),
  `validate.py` (the 5 reply checks), `fake_server.py`
* Bradley - `logger.py`, `client.py` (name lists, parallel queries), `scripts/`
  (`netem.sh`, `run_all.sh`), DoT certificate setup in the lab

These function names connect our modules (`main.py` uses them):

```python
cache.get(name, qtype)              # -> (reply, ttl_left) or None
cache.put(name, qtype, reply, ttl)
cache.get_stale(name, qtype)        # -> reply or None
upstream.query(name, qtype)         # -> (reply, info) or raises UpstreamTimeout
validate.check(query, data, addr)   # -> (True, "ok") or (False, "reason")
logger.log(record)
```

## Rules we used

1. Keep `main` working.
2. Use your own branch (like `zoya/cache`) and make a pull request.
3. Someone else reviews it before merging.
4. Run `python tests/check_all.py` and `python -m pytest -q` before you push.
5. Don't push the logs folder.
