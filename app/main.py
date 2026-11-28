import socket  # noqa: F401
import threading

storage = {}


def parse(data):
    data_parts = data.decode().split("\r\n")
    return data_parts[2::2]


def handle_client(connection):
    while True:
        data = connection.recv(1024)
        if not data:
            break
        words = parse(data)
        command = words[0].upper()
        if command == "SET":
            storage[words[1]] = words[2]
            answer = "+OK\r\n"
            connection.sendall(answer.encode())
        elif command == "GET":
            if words[1] not in storage:
                connection.sendall(b"$-1\r\n")
            else:
                answer = (
                    f"${len(storage[words[1]].encode())}\r\n{storage[words[1]]}\r\n"
                )
                connection.sendall(answer.encode())
        elif command == "ECHO":
            answer = f"${len(words[1].encode())}\r\n{words[1]}\r\n"
            connection.sendall(answer.encode())
        elif command == "PING":
            connection.sendall(b"+PONG\r\n")
    connection.close()


def main():
    with socket.create_server(("localhost",6379),reuse_port=True) as server:
        while True:
            conn, _ = server.accept()
            threading.Thread(target=handle_client,args=(conn,)).start()

if __name__ == "__main__":
    main()
