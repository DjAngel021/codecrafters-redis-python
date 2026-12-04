
import time


def set(server, conn, words):
    if len(words) < 3:
        conn.sendall(
            server.formats("error", "not enough arguments for set")
        )
        return

    key = words[1]
    value = words[2]

    server.expiry.pop(key, None)

    if len(words) > 3 and words[3].upper() == "PX":
        if len(words) < 5:
            conn.sendall(
                server.formats("error", "missing PX expiration")
            )
            return

        milliseconds = int(words[4])

        server.expiry[key] = (
            time.monotonic() + milliseconds / 1000
        )

    server.storage[key] = value

    conn.sendall(server.formats("simple", "OK"))


def get(server, conn, words):
    if len(words) < 2:
        conn.sendall(
            server.formats("error", "not enough arguments for get")
        )
        return

    key = words[1]

    server.check_expiry(key)

    if key not in server.storage:
        conn.sendall(server.formats("bulk", None))
    else:
        conn.sendall(
            server.formats("bulk", server.storage[key])
        )
