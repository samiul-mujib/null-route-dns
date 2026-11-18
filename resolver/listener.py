# listener.py - Sami
# Gets DNS queries from clients (dig, client.py) over UDP and TCP on port 5353.
# It doesn't parse DNS, it just passes the raw bytes to handle_query() in main.py
# and sends back what it returns.
# UDP = one packet in, one packet out.
# TCP = each message starts with a 2 byte length, and a client can send more
#       than one query on the same connection, so we keep looping.
import socketserver
import struct
import threading


def recv_exact(conn, n):
    # recv() can give us less than n bytes, so keep reading until we have all of them
    # returns None if the client closes the connection first
    data = b""
    while len(data) < n:
        chunk = conn.recv(n - len(data))
        if not chunk:
            return None
        data += chunk
    return data


class UDPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        data, sock = self.request
        reply = self.server.handle_query(data, "udp")
        if reply:
            sock.sendto(reply, self.client_address)


class TCPHandler(socketserver.BaseRequestHandler):
    def handle(self):
        conn = self.request
        conn.settimeout(10)  # drop idle clients after 10 s
        try:
            while True:
                header = recv_exact(conn, 2)
                if header is None:
                    break
                (length,) = struct.unpack("!H", header)
                data = recv_exact(conn, length)
                if data is None:
                    break
                reply = self.server.handle_query(data, "tcp")
                if reply:
                    conn.sendall(struct.pack("!H", len(reply)) + reply)
        except OSError:
            pass  # client timed out or reset the connection


class UDPServer(socketserver.ThreadingUDPServer):
    allow_reuse_address = True
    daemon_threads = True  # one thread per request


class TCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True  # one thread per connection


def start(host, port, handle_query):
    # start UDP and TCP on the same port (TCP runs in its own thread)
    udp = UDPServer((host, port), UDPHandler)
    tcp = TCPServer((host, port), TCPHandler)
    udp.handle_query = handle_query
    tcp.handle_query = handle_query

    threading.Thread(target=tcp.serve_forever, daemon=True).start()
    print(f"Resolver listening on {host}:{port} (UDP and TCP)", flush=True)
    udp.serve_forever()
