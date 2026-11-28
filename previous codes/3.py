import socket
import threading

def handle_connection(conn):
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                break
            data_parts = data.decode().split("\r\n")
            print(data)
            if data_parts[2].upper() == "ECHO":
                word = data_parts[4]
                answer = f"${len(word)}\r\n{word}\r\n"
                conn.sendall(answer.encode())
            else:
                conn.sendall(b"+PONG\r\n")
    except (ConnectionResetError, BrokenPipeError):
        pass
    finally:
        conn.close()


def main():
    while True:
        with socket.create_server(("localhost",6379),reuse_port=True) as server:
            conn, _ = server.accept()
            thread = threading.Thread(target=handle_connection,args=(conn,))
            thread.start()

if __name__=="__main__":
    main()