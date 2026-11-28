# main.py - Sami
# Connects everyone's parts. Steps for every query:
#   1. parse the query
#   2. check the cache          -> cache.get()       (Zoya)
#   3. if not cached, ask Unbound -> upstream.query() (Ugo, it calls validate.check())
#   4. save the answer          -> cache.put()       (Zoya)
#   5. if Unbound is down, try an old answer -> cache.get_stale() (Zoya, extension)
#   6. build the reply for the client
#   7. log it                   -> logger.log()      (Bradley)
#
# run: python -m resolver.main
import time

import dns.exception
import dns.flags
import dns.message
import dns.rcode
import dns.rdatatype
import dns.rrset

from resolver import cache, config, listener, logger, upstream


def answer_ttl(reply):
    # how long we can cache this reply
    # normal answer -> smallest TTL in the answer
    # NXDOMAIN -> the SOA minimum value
    if reply.answer:
        return min(rrset.ttl for rrset in reply.answer)
    for rrset in reply.authority:
        if rrset.rdtype == dns.rdatatype.SOA:
            return min(rrset.ttl, rrset[0].minimum)
    return 0  # no TTL found so don't cache it


def copy_with_ttl(rrsets, ttl):
    # copy the records but with the TTL we want the client to see
    return [dns.rrset.from_rdata_list(r.name, ttl, list(r)) for r in rrsets]


def build_response(query, source, ttl):
    # make the reply for this client using an answer we got from cache or upstream
    response = dns.message.make_response(query)  # keeps the client's ID and question
    response.flags |= dns.flags.RA
    response.set_rcode(source.rcode())
    response.answer = copy_with_ttl(source.answer, ttl)
    response.authority = copy_with_ttl(source.authority, ttl)
    return response


def to_client_wire(response, query, client_transport):
    # if the reply is too big for UDP we send it empty with the TC flag,
    # then the client knows to ask again using TCP
    if client_transport == "tcp":
        return response.to_wire()
    max_size = query.payload if query.edns >= 0 else 512
    try:
        return response.to_wire(max_size=max_size)
    except dns.exception.TooBig:
        response.answer = []
        response.authority = []
        response.flags |= dns.flags.TC
        return response.to_wire()


def handle_query(data, client_transport):
    # listener.py calls this for every query, returns the reply bytes
    start = time.time()
    record = {"client_transport": client_transport, "bytes_in": len(data)}

    # 1. Parse
    try:
        query = dns.message.from_wire(data)
        question = query.question[0]
    except Exception as err:
        record.update(result="malformed_query", error=str(err))
        logger.log(record)
        return None  # can't read the ID so we can't reply

    name = question.name.to_text()
    qtype = dns.rdatatype.to_text(question.rdtype)
    record.update(name=name, qtype=qtype)

    # 2. Cache
    cached = cache.get(name, qtype)
    if cached is not None:
        source, remaining_ttl = cached
        response = build_response(query, source, remaining_ttl)
        record.update(cache="hit")
    else:
        record.update(cache="miss")
        try:
            # 3. Upstream (the checks happen inside upstream.query)
            reply, info = upstream.query(name, qtype)
            record.update(info)
            # 4. Store
            ttl = answer_ttl(reply)
            if ttl > 0:
                cache.put(name, qtype, reply, ttl)
            response = build_response(query, reply, ttl)
        except upstream.UpstreamTimeout as err:
            record.update(getattr(err, "info", {}))
            record.update(upstream_error=str(err))
            # 5. Stale answer (extension)
            stale = cache.get_stale(name, qtype)
            if stale is not None:
                response = build_response(query, stale, config.STALE_TTL)
                record.update(cache="stale")
            else:
                response = dns.message.make_response(query)
                response.set_rcode(dns.rcode.SERVFAIL)

    # 6. Reply
    wire = to_client_wire(response, query, client_transport)

    # 7. Log
    record.update(
        rcode=dns.rcode.to_text(response.rcode()),
        truncated_to_client=bool(response.flags & dns.flags.TC),
        bytes_out=len(wire),
        delay_ms=round((time.time() - start) * 1000, 2),
    )
    logger.log(record)
    return wire


if __name__ == "__main__":
    listener.start(config.LISTEN_HOST, config.LISTEN_PORT, handle_query)
