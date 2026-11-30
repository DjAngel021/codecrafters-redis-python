
import socket
import threading
import time


class RedisServer:
    def __init__(self, host="localhost", port=6379):
        # Server configuration
        self.host = host
        self.port = port

        # Shared storage
        self.storage = {}
        self.expiry = {}
        self.lists = {}

        # Command dispatch table
        self.commands = {
            "PING": self._ping,
            "ECHO": self._echo,
            "SET": self._set,
            "GET": self._get,
            "RPUSH": self._rpush,
            "LRANGE": self._lrange,
            "LPUSH": self._lpush,
            "LLEN": self._llen,
            "LPOP": self._lpop,
            "BLPOP": self._blpop,
        }

    # -------------------------
    # RESP parsing
    # -------------------------

    def _parse(self, data):
        data_parts = data.decode("utf-8").split("\r\n")
        return data_parts[2::2]

    # -------------------------
    # RESP response builders
    # -------------------------

    def _bulk_string(self, value):
        encoded = value.encode("utf-8")

        return (
            f"${len(encoded)}\r\n".encode()
            + encoded
            + b"\r\n"
        )

    def _array_response(self, items):
        response = f"*{len(items)}\r\n".encode()

        for item in items:
            response += self._bulk_string(item)

        return response

    def _integer_response(self, value):
        return f":{value}\r\n".encode()

    def _simple_error(self, message):
        return f"-ERR {message}\r\n".encode()

    # -------------------------
    # Error handling
    # -------------------------

    def _error_response(self, command, error_type="wrong_args"):
        errors = {
            "wrong_args": {
                "SET": "wrong number of arguments for 'set' command",
                "GET": "wrong number of arguments for 'get' command",
                "ECHO": "wrong number of arguments for 'echo' command",
                "RPUSH": "wrong number of arguments for 'rpush' command",
                "LPUSH": "wrong number of arguments for 'lpush' command",
                "LRANGE": "wrong number of arguments for 'lrange' command",
                "LLEN": "wrong number of arguments for 'llen' command",
                "LPOP": "wrong number of arguments for 'lpop' command",
                "BLPOP": "wrong number of arguments for 'blpop' command",
            },
            "syntax": {
                "SET": "syntax error",
            },
            "invalid_count": {
                "LPOP": "count must be positive",
            },
        }

        message = errors.get(error_type, {}).get(
            command,
            "invalid command arguments"
        )

        return self._simple_error(message)

    # -------------------------
    # Client handling
    # -------------------------

    def _handle_client(self, conn):
        try:
            while True:
                data = conn.recv(1024)

                if not data:
                    break

                words = self._parse(data)

                if not words:
                    continue

                # Extract command only once
                command = words[0].upper()

                # Pass command and arguments to dispatcher
                response = self._execute_command(command, words)

                conn.sendall(response)

        except (ConnectionResetError, BrokenPipeError):
            pass

        finally:
            conn.close()

    # -------------------------
    # Command dispatcher
    # -------------------------

    def _execute_command(self, command, words):
        handler = self.commands.get(command)

        if handler is None:
            return self._simple_error("unknown command")

        return handler(command, words)

    # -------------------------
    # String commands
    # -------------------------

    def _ping(self, command, words):
        return b"+PONG\r\n"

    def _echo(self, command, words):
        if len(words) < 2:
            return self._error_response(command)

        value = words[1]

        return self._bulk_string(value)

    def _set(self, command, words):
        if len(words) < 3:
            return self._error_response(command)

        key = words[1]
        value = words[2]

        expiry_type = None
        expiry_value = None

        # Validate optional expiry arguments first
        if len(words) > 3:
            if len(words) != 5:
                return self._error_response(command, "syntax")

            expiry_type = words[3].upper()

            if expiry_type != "PX":
                return self._error_response(command, "syntax")

            try:
                expiry_value = int(words[4])
            except ValueError:
                return self._error_response(command, "syntax")

            if expiry_value <= 0:
                return self._error_response(command, "syntax")

        # Store value after validation
        self.storage[key] = value

        # Remove previous expiry
        self.expiry.pop(key, None)

        if expiry_type == "PX":
            self.expiry[key] = (
                time.monotonic() + expiry_value / 1000
            )

        return b"+OK\r\n"

    def _get(self, command, words):
        if len(words) < 2:
            return self._error_response(command)

        key = words[1]

        # Check key expiry
        if (
            key in self.expiry
            and time.monotonic() >= self.expiry[key]
        ):
            self.storage.pop(key, None)
            self.expiry.pop(key, None)

        if key not in self.storage:
            return b"$-1\r\n"

        value = self.storage[key]

        return self._bulk_string(value)

    # -------------------------
    # List commands
    # -------------------------

    def _rpush(self, command, words):
        if len(words) < 3:
            return self._error_response(command)

        key = words[1]

        if key not in self.lists:
            self.lists[key] = []

        self.lists[key].extend(words[2:])

        return self._integer_response(len(self.lists[key]))

    def _lpush(self, command, words):
        if len(words) < 3:
            return self._error_response(command)

        key = words[1]

        if key not in self.lists:
            self.lists[key] = []

        for value in words[2:]:
            self.lists[key].insert(0, value)

        return self._integer_response(len(self.lists[key]))

    def _lrange(self, command, words):
        if len(words) < 4:
            return self._error_response(command)

        key = words[1]

        try:
            start = int(words[2])
            stop = int(words[3])
        except ValueError:
            return self._simple_error("value is not an integer")

        if key not in self.lists:
            return b"*0\r\n"

        current_list = self.lists[key]
        length = len(current_list)

        # Convert negative indexes
        if start < 0:
            start += length

        if stop < 0:
            stop += length

        start = max(start, 0)
        stop = min(stop, length - 1)

        if start >= length or start > stop:
            return b"*0\r\n"

        result = current_list[start:stop + 1]

        return self._array_response(result)

    def _llen(self, command, words):
        if len(words) < 2:
            return self._error_response(command)

        key = words[1]

        length = len(self.lists.get(key, []))

        return self._integer_response(length)

    def _lpop(self, command, words):
        if len(words) < 2:
            return self._error_response(command)

        key = words[1]

        if key not in self.lists or not self.lists[key]:
            if len(words) >= 3:
                return b"*0\r\n"

            return b"$-1\r\n"

        # LPOP key
        if len(words) == 2:
            value = self.lists[key].pop(0)

            return self._bulk_string(value)

        # LPOP key count
        try:
            count = int(words[2])
        except ValueError:
            return self._simple_error("value is not an integer")

        if count <= 0:
            return self._error_response(
                command,
                "invalid_count"
            )

        removed = []

        for _ in range(min(count, len(self.lists[key]))):
            removed.append(self.lists[key].pop(0))

        return self._array_response(removed)

    def _blpop(self, command, words):
        if len(words) < 3:
            return self._error_response(command)

        key = words[1]

        try:
            timeout = float(words[2])
        except ValueError:
            return self._simple_error("timeout is not a number")

        if timeout < 0:
            return self._simple_error("timeout must be non-negative")

        start = time.monotonic()

        while True:
            # Return an item if the list has data
            if self.lists.get(key):
                value = self.lists[key].pop(0)

                return self._array_response([key, value])

            # Timeout of 0 means wait indefinitely
            if (
                timeout != 0
                and time.monotonic() - start >= timeout
            ):
                return b"*-1\r\n"

            time.sleep(0.01)

    # -------------------------
    # Server startup
    # -------------------------

    def start(self):
        with socket.create_server(
            (self.host, self.port),
            reuse_port=True
        ) as server_socket:

            print(
                f"Redis server listening on "
                f"{self.host}:{self.port}"
            )

            while True:
                conn, addr = server_socket.accept()

                print(f"Connected to {addr}")

                client_thread = threading.Thread(
                    target=self._handle_client,
                    args=(conn,)
                )

                client_thread.start()


if __name__ == "__main__":
    redis_server = RedisServer()
    redis_server.start()
