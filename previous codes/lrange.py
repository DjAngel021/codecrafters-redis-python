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
            command = words[0].upper()
            if command == "LRANGE":
                if len(words) < 4:
                    conn.sendall(
                        b"-ERR not te right amount of arguments\r\n"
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

                if start < 0:
                    start += length

                if stop < 0:
                    stop += length

                start = max(start,0)
                stop = min(stop,length-1)

                if start >= length or start > stop:
                    conn.sendall(b"*0\r\n")
                    continue

                result = current_list[start:stop+1]

                response = f"*{len(result)}\r\n"

                for value in result:
                    response += f"${len(value.encode())}\r\n{value}\r\n"

                conn.sendall(response.encode())
    except(ConnectionResetError,BrokenPipeError):
        pass
    finally:
        conn.close

    















"""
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

                conn.sendall(response.encode())"""