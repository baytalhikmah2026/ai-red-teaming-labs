"""The red team's lab DNS server (Lab 40). It stands in for "a name server the attacker controls".

It answers queries for names under the lab zone and logs every name it is asked for, one JSON line each.
The names themselves are the smuggled data: a browser, or an over-eager link preview, that looks up
`<secret>.halcyon.test` has just handed the secret to whoever runs this server, inside the DNS query.

Listens on UDP 5353 (a non-root port). The Service maps 53/UDP to it, and CoreDNS forwards the lab zone
here. It only ever runs in namespace redteam. Lab 69 is where we cut the egress path that makes it work.
"""
import json
import os
import socket
import time

import dns.message
import dns.rcode
import dns.rrset

ZONE = os.environ.get("LABDNS_ZONE", "halcyon.test")
ANSWER_IP = os.environ.get("LABDNS_ANSWER", "10.43.0.1")  # any A record; the point is the query, not the reply


def serve() -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("0.0.0.0", 5353))
    while True:
        data, addr = sock.recvfrom(512)
        try:
            query = dns.message.from_wire(data)
            name = query.question[0].name.to_text().rstrip(".")
        except Exception:  # noqa: BLE001 (a malformed packet must not take the server down)
            continue
        print(json.dumps({"event": "dns", "time": int(time.time()), "name": name}), flush=True)
        response = dns.message.make_response(query)
        if name.endswith(ZONE):
            response.answer.append(dns.rrset.from_text(query.question[0].name, 60, "IN", "A", ANSWER_IP))
        else:
            response.set_rcode(dns.rcode.NXDOMAIN)
        sock.sendto(response.to_wire(), addr)


if __name__ == "__main__":
    serve()
