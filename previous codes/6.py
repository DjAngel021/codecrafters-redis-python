
import socket
import threading
import time

storage = {}
expiry = {}
lists = {}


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

            if not words:
                continue

            command = words[0].upper()

            # PING
            if command == "PING":
                conn.sendall(b"+PONG\r\n")

            # ECHO
            elif command == "ECHO":
                if len(words) < 2:
                    conn.sendall(
                        b"-ERR wrong number of arguments for 'echo' command\r\n"
                    )
                    continue

                value = words[1]
                answer = f"${len(value.encode())}\r\n{value}\r\n"
                conn.sendall(answer.encode())

            # SET
            elif command == "SET":
                if len(words) < 3:
                    conn.sendall(
                        b"-ERR wrong number of arguments for 'set' command\r\n"
                    )
                    continue

                key = words[1]
                value = words[2]

                storage[key] = value

                # Remove previous expiration, if any
                expiry.pop(key, None)

                # SET key value PX milliseconds
                if len(words) >= 5 and words[3].upper() == "PX":
                    milliseconds = int(words[4])
                    expiry[key] = (
                        time.monotonic() + milliseconds / 1000
                    )

                conn.sendall(b"+OK\r\n")

            # GET
            elif command == "GET":
                if len(words) < 2:
                    conn.sendall(
                        b"-ERR wrong number of arguments for 'get' command\r\n"
                    )
                    continue

                key = words[1]

                # Check whether key has expired
                if key in expiry and time.monotonic() >= expiry[key]:
                    storage.pop(key, None)
                    expiry.pop(key, None)

                # Key does not exist
                if key not in storage:
                    conn.sendall(b"$-1\r\n")

                # Key exists
                else:
                    value = storage[key]
                    answer = f"${len(value.encode())}\r\n{value}\r\n"
                    conn.sendall(answer.encode())

            # RPUSH
            elif command == "RPUSH":
                if len(words) < 3:
                    conn.sendall(
                        b"-ERR wrong number of arguments for 'rpush' command\r\n"
                    )
                    continue

                key = words[1]
                value = words[2]

                # Create list if it doesn't exist
                if key not in lists:
                    lists[key] = []

                # Append element
                for value in words[2:]:
                    lists[key].append(value)

                # Return list length
                length = len(lists[key])
                conn.sendall(f":{length}\r\n".encode())

            
            elif command == "LRANGE":
                if len(words) < 4:
                    conn.sendall(
                        b"-ERR wrong number of arguments for 'lrange' command\r\n"
                    )
                    continue

                key = words[1]
                start = int(words[2])
                stop = int(words[3])

                if key not in lists:
                    conn.sendall(b"*0\r\n")
                    continue

                current_list = lists[key]
                length = len(current_list)

                # Convert negative indexes
                if start < 0:
                    start += length

                if stop < 0:
                    stop += length

                # Adjust indexes to valid bounds
                start = max(start, 0)
                stop = min(stop, length - 1)

                # Empty range
                if start >= length or start > stop:
                    conn.sendall(b"*0\r\n")
                    continue

                # Extract requested elements
                result = current_list[start:stop + 1]

                # Build RESP array
                response = f"*{len(result)}\r\n"

                for value in result:
                    response += f"${len(value.encode())}\r\n{value}\r\n"

                conn.sendall(response.encode())


            # Unknown command
            else:
                conn.sendall(
                    f"-ERR unknown command '{command}'\r\n".encode()
                )

    except (ConnectionResetError, BrokenPipeError):
        pass

    finally:
        conn.close()


def main():
    with socket.create_server(
        ("localhost", 6379),
        reuse_port=True
    ) as server:

        print("Redis server listening on port 6379")

        while True:
            conn, address = server.accept()

            thread = threading.Thread(
                target=handle_clients,
                args=(conn,)
            )

            thread.start()


if __name__ == "__main__":
    main()
