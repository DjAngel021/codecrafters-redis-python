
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
        if not value:
            return b"*0\r\n"

        return f"*{len(value)}\r\n".encode()

    elif response_type == "null_array":
        return b"*-1\r\n"
