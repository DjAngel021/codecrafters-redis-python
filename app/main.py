import socket 
import threading

def handle_connection(conn):
    buf = b""
    try:
        while True:
            chunk = conn.recv(1024)
            if not chunk:
                break
            conn.sendall(b"+PONG\r\n")

    except (ConnectionResetError,BrokenPipeError):\
        pass
    finally:
        conn.close()

def main():
    with socket.create_server(("localhost",6379),reuse_port=True) as server:
        while True:
            conn , _ = server.accept()
            threading.Thread(target=handle_connection,args=(conn,)).start()

if __name__ =="__main__":
    main()