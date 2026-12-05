
import socket
import threading
import time

from app.server import protocol
from app.commands import strings, lists, streams


class RedisServer:

    def __init__(self, host="localhost", port=6379):
        self.host = host
        self.port = port

        self.storage = {}
        self.expiry = {}
        self.lists = {}
        self.streams = {}

    # Protocol methods
    def parse(self, data):
        return protocol.parse(data)

    def formats(self, response_type, value=None):
        return protocol.formats(response_type, value)

    # Expiry management
    def check_expiry(self, key):
        if key in self.expiry:
            if time.monotonic() >= self.expiry[key]:
                self.storage.pop(key, None)
                self.expiry.pop(key, None)

    # Existing command methods
    def ping(self, conn):
        conn.sendall(self.formats("simple", "PONG"))

    def echo(self, conn, words):
        if len(words) < 2:
            conn.sendall(
                self.formats("error", "not enough arguments for echo")
            )
            return

        value = words[1]
        conn.sendall(self.formats("bulk", value))

    # KEEP YOUR EXISTING LIST AND STREAM METHODS HERE:
    # rpush, lrange, lpush, llen, lpop, blpop, type, xadd

    # Client handling
    def handle_clients(self, conn):
        try:
            while True:
                data = conn.recv(1024)

                if not data:
                    break

                words = self.parse(data)
                command = words[0].upper()

                if command == "PING":
                    self.ping(conn)

                elif command == "ECHO":
                    self.echo(conn, words)

                elif command == "SET":
                    strings.set(self, conn, words)

                elif command == "GET":
                    strings.get(self, conn, words)

                elif command == "RPUSH":
                    lists.rpush(self,conn, words)

                elif command == "LRANGE":
                    lists.lrange(self,conn, words)

                elif command == "LPUSH":
                    lists.lpush(self,conn, words)

                elif command == "LLEN":
                    lists.llen(self,conn, words)

                elif command == "LPOP":
                    lists.lpop(self,conn, words)

                elif command == "BLPOP":
                    lists.blpop(self,conn, words)

                elif command == "TYPE":
                    streams.type(self,conn, words)

                elif command == "XADD":
                    streams.xadd(self,conn, words)

                elif command == "XRANGE":
                    streams.xrange(self,conn,words)

        except (ConnectionResetError, BrokenPipeError):
            pass

        finally:
            conn.close()

    def start(self):
        with socket.create_server(
            (self.host, self.port),
            reuse_port=True
        ) as server:

            while True:
                conn, _ = server.accept()

                thread = threading.Thread(
                    target=self.handle_clients,
                    args=(conn,)
                )

                thread.start()
