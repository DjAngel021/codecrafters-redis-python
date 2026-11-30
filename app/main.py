
import socket
import threading
import time

storage = {}
expiry = {}
lists = {}
streams = {}


def parse(data):
    data_parts = data.decode().split("\r\n")
    return data_parts[2::2]


def handle_clients(conn):
    try:
        while True:
            data = conn.recv(1024)

            if not data:
                break

            words = parse(data)
            command = words[0].upper()

            if command == "PING":
                conn.sendall(b"+PONG\r\n")

            elif command == "ECHO":
                if len(words) < 2:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                value = words[1]
                answer = f"${len(value.encode())}\r\n{value}\r\n"
                conn.sendall(answer.encode())

            elif command == "SET":
                if len(words) < 3:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]
                value = words[2]

                storage[key] = value
                expiry.pop(key, None)

                if len(words) >= 5 and words[3].upper() == "PX":
                    milliseconds = int(words[4])
                    expiry[key] = (
                        time.monotonic() + milliseconds / 1000
                    )

                conn.sendall(b"+OK\r\n")

            elif command == "GET":
                if len(words) < 2:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]

                if key in expiry and time.monotonic() >= expiry[key]:
                    storage.pop(key, None)
                    expiry.pop(key, None)

                if key not in storage:
                    conn.sendall(b"$-1\r\n")
                else:
                    value = storage[key]
                    answer = f"${len(value.encode())}\r\n{value}\r\n"
                    conn.sendall(answer.encode())

            elif command == "RPUSH":
                if len(words) < 3:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]

                if key not in lists:
                    lists[key] = []

                for value in words[2:]:
                    lists[key].append(value)

                length = len(lists[key])
                answer = f":{length}\r\n"
                conn.sendall(answer.encode())

            elif command == "LRANGE":
                if len(words) < 4:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]
                start = int(words[2])
                stop = int(words[3])

                if key not in lists:
                    conn.sendall(b"*0\r\n")
                    continue

                current_list = lists[key]
                length = len(current_list)

                if start < 0:
                    start += length

                if stop < 0:
                    stop += length

                start = max(start, 0)
                stop = min(stop, length - 1)

                if start >= length or start > stop:
                    conn.sendall(b"*0\r\n")
                    continue

                result = current_list[start:stop + 1]

                response = f"*{len(result)}\r\n"

                for value in result:
                    response += (
                        f"${len(value.encode())}\r\n"
                        f"{value}\r\n"
                    )

                conn.sendall(response.encode())

            elif command == "LPUSH":
                if len(words) < 3:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]

                if key not in lists:
                    lists[key] = []

                for value in words[2:]:
                    lists[key].insert(0, value)

                length = len(lists[key])
                conn.sendall(f":{length}\r\n".encode())

            elif command == "LLEN":
                if len(words) < 2:
                    conn.sendall(b"-ERR not proper arguments\r\n")
                    continue

                key = words[1]

                if key not in lists:
                    conn.sendall(b":0\r\n")
                else:
                    length = len(lists[key])
                    conn.sendall(f":{length}\r\n".encode())

            elif command == "LPOP":
                if len(words) < 2:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]

                if key not in lists or not lists[key]:
                    if len(words) >= 3:
                        conn.sendall(b"*0\r\n")
                    else:
                        conn.sendall(b"$-1\r\n")
                    continue

                if len(words) == 2:
                    value = lists[key].pop(0)

                    answer = (
                        f"${len(value.encode())}\r\n"
                        f"{value}\r\n"
                    )

                    conn.sendall(answer.encode())

                else:
                    count = int(words[2])

                    if count <= 0:
                        conn.sendall(b"-ERR count must be positive\r\n")
                        continue

                    removed = []

                    for _ in range(min(count, len(lists[key]))):
                        removed.append(lists[key].pop(0))

                    response = f"*{len(removed)}\r\n"

                    for value in removed:
                        response += (
                            f"${len(value.encode())}\r\n"
                            f"{value}\r\n"
                        )

                    conn.sendall(response.encode())

            elif command == "BLPOP":
                if len(words) < 3:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]
                timeout = float(words[2])

                start = time.monotonic()

                while True:
                    if lists.get(key):
                        value = lists[key].pop(0)

                        response = (
                            f"*2\r\n"
                            f"${len(key.encode())}\r\n{key}\r\n"
                            f"${len(value.encode())}\r\n{value}\r\n"
                        )

                        conn.sendall(response.encode())
                        break

                    if timeout != 0 and time.monotonic() - start >= timeout:
                        conn.sendall(b"*-1\r\n")
                        break

                    time.sleep(0.01)

            elif command == "TYPE":
                if len(words) < 2:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]

                # Remove the key if its expiry has passed.
                if key in expiry and time.monotonic() >= expiry[key]:
                    storage.pop(key, None)
                    expiry.pop(key, None)

                if key in storage:
                    conn.sendall(b"+string\r\n")
                elif key in streams:
                    conn.sendall(b"+stream\r\n")
                else:
                    conn.sendall(b"+none\r\n")

            elif command == "XADD":
                if len(words) < 5 or (len(words) - 3) % 2 != 0:
                    conn.sendall(b"-ERR wrong number of arguments\r\n")
                    continue

                key = words[1]
                entry_id = words[2]
                field_values = words[3:]

                fields = {}

                for i in range(0, len(field_values), 2):
                    field = field_values[i]
                    value = field_values[i + 1]
                    fields[field] = value

                if key not in streams:
                    streams[key] = []

                entry = {
                    "id": entry_id,
                    "fields": fields
                }

                streams[key].append(entry)

                response = (
                    f"${len(entry_id.encode())}\r\n"
                    f"{entry_id}\r\n"
                )

                conn.sendall(response.encode())

    except (ConnectionResetError, BrokenPipeError):
        pass

    finally:
        conn.close()


def main():
    with socket.create_server(
        ("localhost", 6379),
        reuse_port=True
    ) as server:
        while True:
            conn, _ = server.accept()

            thread = threading.Thread(
                target=handle_clients,
                args=(conn,)
            )

            thread.start()


if __name__ == "__main__":
    main()
