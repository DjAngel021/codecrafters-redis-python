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
            if command == "RPUSH":
                if len(words) < 3:
                    conn.sendall(b"-ERR not enough arguments\r\n")
                    continue

                key = words[1]
                value = words[2]

                if key not in lists:
                    lists[key] = []

                for value in words[2:]:
                    lists[key].append(value)

                length = len(lists[key])
                answer = f":{length}\r\n"
                conn.sendall(answer.encode())
    except (ConnectionResetError,BrokenPipeError):
        pass
    finally:
        conn.close()

def main():
    with socket.create_server(("localhost",6379),reuse_port=True) as server:
        while True:
            conn, _ = server.accept()
            threading.Thread(target=handle_clients,args=(conn,)).start()

if __name__ == "__main__":
    main()