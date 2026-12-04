
import socket
import threading
import time


class RedisServer:

    def __init__(self, host="localhost", port=6379):
        self.host = host
        self.port = port

        self.storage = {}
        self.expiry = {}
        self.lists = {}
        self.streams = {}

    def parse(self, data):
        data_parts = data.decode().split("\r\n")
        return data_parts[2::2]

    def formats(self, response_type, value=None):
        if response_type == "simple":
            return f"+{value}\r\n".encode()

        elif response_type == "bulk":
            if value is None:
                return b"$-1\r\n"

            return (
                f"${len(value.encode())}\r\n{value}\r\n"
            ).encode()

        elif response_type == "integer":
            return f":{value}\r\n".encode()

        elif response_type == "error":
            return f"-ERR {value}\r\n".encode()

        elif response_type == "array":
            if not value:
                return b"*0\r\n"

            return f"*{len(value)}\r\n".encode()

        elif response_type == "null_array":
            return b"*-1\r\n"

    def check_expiry(self, key):
        if key in self.expiry:
            if time.monotonic() >= self.expiry[key]:
                self.storage.pop(key, None)
                self.expiry.pop(key, None)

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

    def set(self, conn, words):
        if len(words) < 3:
            conn.sendall(
                self.formats("error", "not enough arguments for set")
            )
            return

        key = words[1]
        value = words[2]

        self.expiry.pop(key, None)

        if len(words) > 3 and words[3].upper() == "PX":
            if len(words) < 5:
                conn.sendall(
                    self.formats("error", "missing PX expiration")
                )
                return

            milliseconds = int(words[4])

            self.expiry[key] = (
                time.monotonic() + milliseconds / 1000
            )

        self.storage[key] = value

        conn.sendall(self.formats("simple", "OK"))

    def get(self, conn, words):
        if len(words) < 2:
            conn.sendall(
                self.formats("error", "not enough arguments for get")
            )
            return

        key = words[1]

        self.check_expiry(key)

        if key not in self.storage:
            conn.sendall(self.formats("bulk", None))
        else:
            conn.sendall(
                self.formats("bulk", self.storage[key])
            )

    def rpush(self, conn, words):
        if len(words) < 3:
            conn.sendall(
                self.formats("error", "not enough arguments for rpush")
            )
            return

        key = words[1]

        if key not in self.lists:
            self.lists[key] = []

        for value in words[2:]:
            self.lists[key].append(value)

        conn.sendall(
            self.formats("integer", len(self.lists[key]))
        )

    def lrange(self, conn, words):
        if len(words) < 4:
            conn.sendall(
                self.formats("error", "not proper arguments for lrange")
            )
            return

        key = words[1]
        start = int(words[2])
        stop = int(words[3])

        if key not in self.lists:
            conn.sendall(self.formats("array", []))
            return

        current_lists = self.lists[key]
        length = len(current_lists)

        if start < 0:
            start += length

        if stop < 0:
            stop += length

        start = max(start, 0)
        stop = min(stop, length - 1)

        if start > stop:
            conn.sendall(self.formats("array", []))
            return

        result = current_lists[start:stop + 1]

        response = self.formats("array", result)

        for value in result:
            response += self.formats("bulk", value)

        conn.sendall(response)

    def lpush(self, conn, words):
        if len(words) < 3:
            conn.sendall(
                self.formats("error", "not enough arguments for lpush")
            )
            return

        key = words[1]

        if key not in self.lists:
            self.lists[key] = []

        for value in words[2:]:
            self.lists[key].insert(0, value)

        conn.sendall(
            self.formats("integer", len(self.lists[key]))
        )

    def llen(self, conn, words):
        if len(words) < 2:
            conn.sendall(
                self.formats("error", "not enough arguments for llen")
            )
            return

        key = words[1]

        if key not in self.lists:
            conn.sendall(self.formats("integer", 0))
            return

        conn.sendall(
            self.formats("integer", len(self.lists[key]))
        )

    def lpop(self, conn, words):
        if len(words) < 2:
            conn.sendall(
                self.formats("error", "not enough arguments for lpop")
            )
            return

        key = words[1]

        if key not in self.lists or not self.lists[key]:
            if len(words) >= 3:
                conn.sendall(self.formats("array", []))
            else:
                conn.sendall(self.formats("bulk", None))
            return

        if len(words) == 2:
            value = self.lists[key].pop(0)

            conn.sendall(
                self.formats("bulk", value)
            )

        else:
            count = int(words[2])

            if count < 0:
                conn.sendall(
                    self.formats(
                        "error",
                        "count must not be less than 0"
                    )
                )
                return

            removed = []

            for _ in range(min(count, len(self.lists[key]))):
                removed.append(self.lists[key].pop(0))

            response = self.formats("array", removed)

            for value in removed:
                response += self.formats("bulk", value)

            conn.sendall(response)

    def blpop(self, conn, words):
        if len(words) < 3:
            conn.sendall(
                self.formats("error", "not enough arguments")
            )
            return

        key = words[1]
        timeout = float(words[2])
        start = time.monotonic()

        while True:
            if self.lists.get(key):
                value = self.lists[key].pop(0)

                response = self.formats("array", [key, value])

                for item in [key, value]:
                    response += self.formats("bulk", item)

                conn.sendall(response)
                return

            if timeout != 0 and time.monotonic() - start >= timeout:
                conn.sendall(self.formats("null_array"))
                return

            time.sleep(0.01)

    def type(self, conn, words):
        if len(words) < 2:
            conn.sendall(
                self.formats("error", "not enough arguments")
            )
            return

        key = words[1]

        self.check_expiry(key)

        if key in self.storage:
            response = "string"

        elif key in self.lists:
            response = "list"

        elif key in self.streams:
            response = "stream"

        else:
            response = "none"

        conn.sendall(self.formats("simple", response))
       
    def xadd(self, conn, words):
        if len(words) < 5 or (len(words) - 3) % 2 != 0:
            conn.sendall(
                self.formats("error", "wrong number of arguments")
            )
            return

        key = words[1]
        entry_id = words[2]
        field_values = words[3:]

        try:
            # Case 1: Automatically generate the entire ID
            if entry_id == "*":
                milliseconds = int(time.time() * 1000)
                sequence = 0

                # Check the last entry in the stream
                if key in self.streams and self.streams[key]:
                    last_id = self.streams[key][-1]["id"]

                    last_milliseconds, last_sequence = map(
                        int, last_id.split("-")
                    )

                    if milliseconds == last_milliseconds:
                        sequence = last_sequence + 1

            else:
                # Case 2: Split the ID into milliseconds and sequence
                milliseconds, sequence = entry_id.split("-")
                milliseconds = int(milliseconds)

                # Auto-generate only the sequence number
                if sequence == "*":

                    if key not in self.streams or not self.streams[key]:
                        sequence = 1 if milliseconds == 0 else 0

                    else:
                        last_id = self.streams[key][-1]["id"]

                        last_milliseconds, last_sequence = map(
                            int, last_id.split("-")
                        )

                        if milliseconds == last_milliseconds:
                            sequence = last_sequence + 1
                        else:
                            sequence = 0

                else:
                    sequence = int(sequence)

        except ValueError:
            conn.sendall(
                self.formats("error", "Invalid stream ID specified")
            )
            return

        # Construct the actual entry ID
        entry_id = f"{milliseconds}-{sequence}"

        # The ID must be greater than 0-0
        if milliseconds == 0 and sequence == 0:
            conn.sendall(
                self.formats(
                    "error",
                    "The ID specified in XADD must be greater than 0-0"
                )
            )
            return

        # Compare against the last entry in the stream
        if key in self.streams and self.streams[key]:
            last_id = self.streams[key][-1]["id"]

            last_milliseconds, last_sequence = map(
                int, last_id.split("-")
            )

            if (milliseconds, sequence) <= (last_milliseconds, last_sequence):
                conn.sendall(
                    self.formats(
                        "error",
                        "The ID specified in XADD is equal or smaller than the target stream top item"
                    )
                )
                return

        # Build the fields dictionary
        fields = {}

        for i in range(0, len(field_values), 2):
            field = field_values[i]
            value = field_values[i + 1]
            fields[field] = value

        # Create the stream if it doesn't exist
        if key not in self.streams:
            self.streams[key] = []

        # Create the entry
        entry = {
            "id": entry_id,
            "fields": fields
        }

        # Store the entry
        self.streams[key].append(entry)

        # Return the generated ID
        conn.sendall(
            self.formats("bulk", entry_id)
        )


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
                    self.set(conn, words)

                elif command == "GET":
                    self.get(conn, words)

                elif command == "RPUSH":
                    self.rpush(conn, words)

                elif command == "LRANGE":
                    self.lrange(conn, words)

                elif command == "LPUSH":
                    self.lpush(conn, words)

                elif command == "LLEN":
                    self.llen(conn, words)

                elif command == "LPOP":
                    self.lpop(conn, words)

                elif command == "BLPOP":
                    self.blpop(conn, words)

                elif command == "TYPE":
                    self.type(conn, words)

                elif command == "XADD":
                    self.xadd(conn, words)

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


if __name__ == "__main__":
    redis = RedisServer()
    redis.start()
