import time
def xadd(self, conn, words):
    if len(words) < 5 or (len(words) - 3) % 2 != 0:
        conn.sendall(
            self.formats("error", "wrong number of arguments")
        )
        return

    key = words[1]
    entry_id = words[2]
    field_values = words[3:]

    try:
        # Case 1: Automatically generate the entire ID
        if entry_id == "*":
            milliseconds = int(time.time() * 1000)
            sequence = 0

            # Check the last entry in the stream
            if key in self.streams and self.streams[key]:
                last_id = self.streams[key][-1]["id"]

                last_milliseconds, last_sequence = map(
                    int, last_id.split("-")
                )

                if milliseconds == last_milliseconds:
                    sequence = last_sequence + 1

        else:
            # Case 2: Split the ID into milliseconds and sequence
            milliseconds, sequence = entry_id.split("-")
            milliseconds = int(milliseconds)

            # Auto-generate only the sequence number
            if sequence == "*":

                if key not in self.streams or not self.streams[key]:
                    sequence = 1 if milliseconds == 0 else 0

                else:
                    last_id = self.streams[key][-1]["id"]

                    last_milliseconds, last_sequence = map(
                        int, last_id.split("-")
                    )

                    if milliseconds == last_milliseconds:
                        sequence = last_sequence + 1
                    else:
                        sequence = 0

            else:
                sequence = int(sequence)

    except ValueError:
        conn.sendall(
            self.formats("error", "Invalid stream ID specified")
        )
        return

    # Construct the actual entry ID
    entry_id = f"{milliseconds}-{sequence}"

    # The ID must be greater than 0-0
    if milliseconds == 0 and sequence == 0:
        conn.sendall(
            self.formats(
                "error",
                "The ID specified in XADD must be greater than 0-0"
            )
        )
        return

    # Compare against the last entry in the stream
    if key in self.streams and self.streams[key]:
        last_id = self.streams[key][-1]["id"]

        last_milliseconds, last_sequence = map(
            int, last_id.split("-")
        )

        if (milliseconds, sequence) <= (last_milliseconds, last_sequence):
            conn.sendall(
                self.formats(
                    "error",
                    "The ID specified in XADD is equal or smaller than the target stream top item"
                )
            )
            return

    # Build the fields dictionary
    fields = {}

    for i in range(0, len(field_values), 2):
        field = field_values[i]
        value = field_values[i + 1]
        fields[field] = value

    # Create the stream if it doesn't exist
    if key not in self.streams:
        self.streams[key] = []

    # Create the entry
    entry = {
        "id": entry_id,
        "fields": fields
    }

    # Store the entry
    self.streams[key].append(entry)

    # Return the generated ID
    conn.sendall(
        self.formats("bulk", entry_id)
    )
