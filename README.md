# Null Route - DNS Resolver

CSC 4220 project (Option 2: Private and Secure DNS Resolver)
Team: Sami, Zoya, Ugo, Bradley

Our resolver gets DNS queries, caches answers, asks our own Unbound server
(plain DNS or DNS over TLS), switches to TCP when the reply is too big, and
throws away fake replies.

## Setup (do this once)

You need:

* Docker Desktop (on Windows it sets up WSL2 for you, restart when it asks)
* Git
* Python 3.11 or newer, then run `pip install dnspython pytest`
* dig (already on Mac/Linux, Windows people can use the netem container, see below)

## Starting the lab

```bash
git clone https://github.com/samiul-mujib/null-route-dns.git
cd null-route-dns
docker compose up -d --build
```

Then check it works:

```bash
dig @127.0.0.1 -p 5300 test.lab                               # Mac/Linux
docker compose exec netem dig @172.28.0.20 -p 5353 test.lab   # Windows (works for everyone)
```

You should get `test.lab. 300 IN A 10.0.0.1`. If you run it again it should be
faster because it comes from our cache.

## Commands we use a lot

```bash
docker compose up -d --build          # start / rebuild
docker compose restart resolver       # after you change python code
docker compose logs -f resolver       # see the log lines
./scripts/netem.sh wifi               # fast / wifi / cellular / outage / off
python tests/client.py test.lab -n 3  # test client
python -m pytest -q                   # unit tests
docker compose --profile attack up fake   # fake reply test
docker compose down                   # stop everything
```

Windows: run the .sh scripts from Git Bash.

## Test names in our zone (lab/unbound.conf)

* `test.lab` - A record, TTL 300, normal lookups and cache test
* `short.lab` - A record, TTL 10, for the TTL expiry test
* `big.lab` - TXT, around 3 KB, too big for UDP so it should go to TCP
* `nope.lab` - doesn't exist, should give NXDOMAIN
* `w1.lab` to `w50.lab` - lots of names for cache hit rate and parallel tests

## Who does what

* Sami - `listener.py`, `main.py`, `config.py` (done: UDP/TCP listener and the whole lookup flow)
* Zoya - `cache.py` (basic get/put done, need expiry, stale answers, lock)
* Ugo - `upstream.py`, `validate.py`, `tests/fake\_server.py` (UDP works, need TCP fallback, DoT, the 5 checks)
* Bradley - `logger.py`, `tests/client.py`, `scripts/`, lab files (basic stuff done, need the experiments and charts)

Your TODO list is at the top of your file.

Please don't change these function names without telling the group chat,
main.py uses them:

```python
cache.get(name, qtype)              # -> (reply, ttl\_left) or None
cache.put(name, qtype, reply, ttl)
cache.get\_stale(name, qtype)        # -> reply or None
upstream.query(name, qtype)         # -> (reply, info) or raises UpstreamTimeout
validate.check(query, data, addr)   # -> (True, "ok") or (False, "reason")
logger.log(record)
```

## Rules

1. Keep `main` working.
2. Use your own branch (like `zoya/cache`) and make a pull request.
3. Someone else reviews it before merging.
4. Run `python -m pytest -q` before you make a pull request.
5. Don't push the logs folder.

