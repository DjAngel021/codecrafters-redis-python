import time
def rpush(server, conn, words):
    key = words[1]
    values = words[2:]

    if key not in server.lists:
        server.lists[key] = []

    server.lists[key].extend(values)

    conn.sendall(server.formats("integer", len(server.lists[key])))



def lrange(server, conn, words):
    key = words[1]
    start = int(words[2])
    end = int(words[3])

    if key not in server.lists:
        conn.sendall(server.formats("array", []))
        return

    items = server.lists[key]
    length = len(items)

    # Convert negative indexes into positive indexes
    if start < 0:
        start = max(length + start, 0)

    if end < 0:
        end = length + end

    # Check whether the requested range is valid
    if start >= length or end < 0 or start > end:
        values = []
    else:
        values = items[start:end + 1]

    conn.sendall(server.formats("array", values))



def lpush(server, conn, words):
    key = words[1]
    values = words[2:]

    if key not in server.lists:
        server.lists[key] = []

    for value in values:
        server.lists[key].insert(0, value)

    conn.sendall(server.formats("integer", len(server.lists[key])))


def llen(server, conn, words):
    key = words[1]

    if key not in server.lists:
        conn.sendall(server.formats("integer", 0))
        return

    conn.sendall(server.formats("integer", len(server.lists[key])))



def lpop(server, conn, words):
    if len(words) not in (2, 3):
        conn.sendall(
            server.formats("error", "wrong number of arguments")
        )
        return

    key = words[1]

    # Original LPOP: remove one element
    if len(words) == 2:

        if key not in server.lists or not server.lists[key]:
            conn.sendall(server.formats("bulk", None))
            return

        value = server.lists[key].pop(0)

        conn.sendall(server.formats("bulk", value))
        return

    # LPOP with count: remove multiple elements
    count = int(words[2])

    if key not in server.lists or not server.lists[key]:
        conn.sendall(server.formats("array", []))
        return

    values = []

    for _ in range(min(count, len(server.lists[key]))):
        values.append(server.lists[key].pop(0))

    conn.sendall(server.formats("array", values))



def blpop(server, conn, words):
    if len(words) < 3:
        conn.sendall(
            server.formats("error", "wrong number of arguments")
        )
        return

    keys = words[1:-1]
    timeout = float(words[-1])

    start_time = time.monotonic()

    while True:

        for key in keys:
            if key in server.lists and server.lists[key]:

                value = server.lists[key].pop(0)

                conn.sendall(
                    server.formats("array", [key, value])
                )
                return

        # Check whether the timeout has expired
        if timeout != 0:
            elapsed = time.monotonic() - start_time

            if elapsed >= timeout:
                conn.sendall(
                    server.formats("null_array")
                )
                return

        time.sleep(0.01)