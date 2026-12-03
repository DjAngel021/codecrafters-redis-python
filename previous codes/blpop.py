# if command == "BLPOP":
#                 if len(words) < 3:
#                     conn.sendall(b"-ERR not enough arguments\r\n")
#                     continue

#                 key = words[1]
#                 timeout = float(words[2])

#                 start = time.monotonic()

#                 while True:
#                     if lists.get(key):
#                         value = lists[key].pop(0)

#                         response = (
#                             f"*2\r\n"
#                             f"${len(key.encode())}\r\n{key}\r\n"
#                             f"${len(value.encode())}\r\n{value}\r\n"
#                         )

#                         conn.sendall(response.encode())
#                         break

#                     if timeout != 0 and time.monotonic() - start >= timeout:
#                         conn.sendall(b"*-1\r\n")
#                         break

#                     time.sleep(0.01)