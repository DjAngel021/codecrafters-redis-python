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

    values = server.lists[key][start:end + 1]

    response = server.formats("array", values)

    for value in values:
        response += server.formats("bulk", value)

    conn.sendall(response)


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
    key = words[1]

    if key not in server.lists or not server.lists[key]:
        conn.sendall(server.formats("bulk", None))
        return

    value = server.lists[key].pop(0)

    conn.sendall(server.formats("bulk", value))


def blpop(server, conn, words):
    key = words[1]
    timeout = float(words[2])

    if key in server.lists and server.lists[key]:
        value = server.lists[key].pop(0)

        response = server.formats("array", [key, value])
        response += server.formats("bulk", key)
        response += server.formats("bulk", value)

        conn.sendall(response)
        return