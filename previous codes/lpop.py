"""import socket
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
            if command == "LPOP":
                if len(words) < 2:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue
                key = words[1]
                if key not in lists or not lists[key]:
                    if len(words) >=3:
                        conn.sendall(b"*0\r\n")
                    else:
                        conn.sendall(b"$-1\r\n")
                    continue
                if len(words)==2:
                    value = lists[key].pop(0)
                    answer = (
                        f"${len(value.encode())}\r\n{value}"
                    )
                    conn.sendall(answer.encode())
                else:
                    count = int(words[2])
                    length = len(lists[key])
                    removed = []
                    value = lists[key].pop(0)
                    for _ in range(min(count,length)):
                        removed.append(value)
                    response = f"*{len(removed)}\r\n"
                    for value in removed():
                        response += f"${len(value.encode())}\r\n{value}\r\n"

                    conn.sendall(response.encode())

"""     
"""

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
            if command == "LPOP":
                if len(words)<2:
                    conn.sendall(
                        b"-ERR not enough arguments\r\n"
                    )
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
                        f"{len(value.encode())}\r\n"
                        f"{value}\r\n"
                    )
                    conn.sendall(answer.encode())

                else:
                    count = int(words[2])

                    if count <= 0:
                        conn.sendall(b"-ERR count must be positive")
                        continue

                    removed = []

                    for _ in range(min(count,len(lists[key]))):
                        removed.append(lists[key].pop())


                    response = f"*{len(removed)}\r\n"
                    
                    for value in removed:
                        response += (
                            f"${len(value.encode())}\r\n"
                            f"{value}\r\n"
                            )                    
                    conn.sendall(response.encode())"""