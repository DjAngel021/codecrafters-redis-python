import time


def type(server, conn, words):
    key = words[1]

    if key in server.streams:
        conn.sendall(server.formats("simple", "stream"))
    elif key in server.lists:
        conn.sendall(server.formats("simple", "list"))
    elif key in server.storage:
        conn.sendall(server.formats("simple", "string"))
    else:
        conn.sendall(server.formats("simple", "none"))


def xadd(server, conn, words):
    if len(words) < 5 or (len(words) - 3) % 2 != 0:
        conn.sendall(
            server.formats("error", "wrong number of arguments")
        )
        return

    key = words[1]
    entry_id = words[2]
    field_values = words[3:]

    if key not in server.streams:
        server.streams[key] = []

    # Generate an ID automatically
    if entry_id == "*":
        milliseconds = int(time.time() * 1000)

        if server.streams[key]:
            last_id = server.streams[key][-1]["id"]
            last_milliseconds, last_sequence = map(int, last_id.split("-"))

            if milliseconds == last_milliseconds:
                sequence = last_sequence + 1
            else:
                sequence = 0
        else:
            sequence = 0

        entry_id = f"{milliseconds}-{sequence}"

    elif entry_id.endswith("-*"):
        milliseconds = int(entry_id[:-2])

        if not server.streams[key]:
            sequence = 1 if milliseconds == 0 else 0
        else:
            last_id = server.streams[key][-1]["id"]
            last_milliseconds, last_sequence = map(int, last_id.split("-"))

            if milliseconds == last_milliseconds:
                sequence = last_sequence + 1
            else:
                sequence = 0

        entry_id = f"{milliseconds}-{sequence}"

    # Validate the generated or explicitly supplied ID
    milliseconds, sequence = map(int, entry_id.split("-"))

    if milliseconds == 0 and sequence == 0:
        conn.sendall(
            server.formats("error", "The ID specified in XADD must be greater than 0-0")
        )
        return

    if server.streams[key]:
        last_id = server.streams[key][-1]["id"]
        last_milliseconds, last_sequence = map(int, last_id.split("-"))

        if (milliseconds, sequence) <= (last_milliseconds, last_sequence):
            conn.sendall(
                server.formats("error", "The ID specified in XADD is equal or smaller than the target stream top item")
            )
            return

    fields = {}

    for i in range(0, len(field_values), 2):
        field = field_values[i]
        value = field_values[i + 1]
        fields[field] = value

    entry = {
        "id": entry_id,
        "fields": fields
    }

    server.streams[key].append(entry)

    conn.sendall(server.formats("bulk", entry_id))
    

def xrange(server, conn, words):
    if len(words) != 4:
        conn.sendall(
            server.formats("error", "wrong number of arguments")
        )
        return

    key = words[1]
    start = words[2]
    end = words[3]

    if key not in server.streams:
        conn.sendall(server.formats("array", []))
        return

    # Convert IDs into comparable tuples
    def parse_id(entry_id, is_end=False):
        if "-" in entry_id:
            milliseconds, sequence = entry_id.split("-")
            return int(milliseconds), int(sequence)

        milliseconds = int(entry_id)

        if is_end:
            return milliseconds, float("inf")

        return milliseconds, 0

    start_id = parse_id(start)
    end_id = parse_id(end, is_end=True)

    results = []

    for entry in server.streams[key]:
        current_id = parse_id(entry["id"])

        if start_id <= current_id <= end_id:
            results.append(entry)

    # Build the nested RESP response
    response = []

    for entry in results:
        fields = []

        for field, value in entry["fields"].items():
            fields.append(field)
            fields.append(value)

        response.append([
            entry["id"],
            fields
        ])

    conn.sendall(server.formats("array", response))

            
    