
def parse(data):
    data_parts = data.decode().split("\r\n")
    return data_parts[2::2]


def formats(response_type, value=None):
    if response_type == "simple":
        return f"+{value}\r\n".encode()

    elif response_type == "bulk":
        if value is None:
            return b"$-1\r\n"

        return (
            f"${len(value.encode())}\r\n{value}\r\n"
        ).encode()

    elif response_type == "integer":
        return f":{value}\r\n".encode()

    elif response_type == "error":
        return f"-ERR {value}\r\n".encode()

    elif response_type == "array":
        def encode_array(items):
            response = [f"*{len(items)}\r\n".encode()]

            for item in items:
                if isinstance(item, list):
                    response.append(encode_array(item))

                elif item is None:
                    response.append(b"$-1\r\n")

                else:
                    item = str(item).encode()

                    response.append(
                        f"${len(item)}\r\n".encode()
                    )
                    response.append(item + b"\r\n")

            return b"".join(response)

        return encode_array(value)

    elif response_type == "null_array":
        return b"*-1\r\n"
