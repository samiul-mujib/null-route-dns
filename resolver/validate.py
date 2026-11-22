# validate.py - Ugo
# Decides if a reply from upstream is real. Returns (True, "ok") or (False, reason).
# Right now it only checks that the packet can be parsed.
#
# TODO Ugo - our 5 checks:
#   1. it came from Unbound's IP and port
#   2. same ID as our query
#   3. same question (name, type, class)   (query.is_response(reply) does 2 and 3)
#   4. it parses and has the QR flag (it's a response)
#   5. all answer records are for the name we asked
import dns.message
import dns.flags
import dns.rdatatype
from resolver import config

def check(query, data, addr):
    # query = what we sent, data = reply bytes, addr = (ip, port) it came from
    try:
        reply = dns.message.from_wire(data)
    except Exception:
        return False, "malformed"

    expected_addr= (config.UPSTREAM_IP, config.UPSTREAM_PORT)
    #checking the response source
    if addr != expected_addr:
        return False, "wrong_source"
    #checking the transaction ID
    if reply.id != queary.id:
        return False, "wrong_id"
    #checking that the response contains the opriginal DNS question
    if len(reply.question) != len(queary.question):
        return False, "wrong_question"
    for expected, actual in zip(query.question, reply.question):
        if (expected.name != actual.name or
           expexted.rdtype != actual.rdtype or
           expected.rdclass != actual.rdclass):
               return False, "wrong_question"

        if not (reply.flags & dns.flags.QR):
            return False, "not_response"
            
        #check that the answer records belong to therequested domain 
        if len(query.question) != 1:
            return False, "invalid_question_count"
        question = query.question[0]
        # empty answers are valid for no data responses
        if not reply.answer:
            return True, "ok"
        # Track the original domain and any legitimate CNAME targets
        reachable = {question.name}
        cname_rrsets = [
            rrset for rrset in reply.answer
            if rrset.rdtype == dns.rdatatype.CNAME
            ]
        processed = set()

        # Follow the CNAME chain
        while True:
            progress = False
            for rrset in cname_rrsets:
                if rrset.name in reachable and rrset.name not in processed:
        
                    if rrset.rdclass != question.rdclass:
                        return False, "wrong_answer_class"
        
                    if len(rrset) != 1:
                        return False, "invalid_cname"
        
                    target = next(iter(rrset)).target
        
                    if target in reachable:
                        return False, "cname_loop"
        
                    reachable.add(target)
                    processed.add(rrset.name)
                    progress = True
            
            if not progress:
                    break
                
         # Check every answer record
        for rrset in reply.answer:
                
            if rrset.rdclass != question.rdclass:
                return False, "wrong_answer_class"
                
             if rrset.rdtype == dns.rdatatype.CNAME:
                if rrset.name not in processed:
                     return False, "unrelated_answer"
                
             elif (rrset.name not in reachable or
                    rrset.rdtype != question.rdtype):
                 return False, "unrelated_answer"

    return True, "ok"
    
