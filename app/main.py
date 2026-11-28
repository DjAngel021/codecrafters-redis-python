import socket
import threading
import time

storage = {}
expiry = {}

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
            if command == "SET":
                key = words[1]
                value = words[2]
                storage[key] = value
                expiry.pop(key,None)
                if len(words) >=5 and words[3].upper() == "PX":
                    milliseconds = int(words[4])
                    expiry[key] = time.monotonic + milliseconds/1000
                conn.sendall(b"+OK\r\n")
            
            elif command == "GET":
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

            elif command == "ECHO":
                answer = f"${len(words[1])}\r\n{words[1]}"
                conn.sendall(answer.encode())
            elif command == "PING":
                conn.sendall(b"+PONG\r\n")
    except(ConnectionResetError,BrokenPipeError):
        pass
    finally:
        conn.close()

def main():
    with socket.create_server(("localhost",6379),reuse_port=True) as server:
        while True:
            conn, _ = server.accept()
            threading.Thread(target=handle_clients,args=(conn,)).start()

if __name__=="__main__":
    main()