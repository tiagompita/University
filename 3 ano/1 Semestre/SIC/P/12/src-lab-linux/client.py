import socket
import sys

if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 client.py FILENAME")
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.settimeout(2)
    sock.connect(("127.0.0.1", 1234))
    sock.send(sys.argv[1].encode("utf-8"))
    try:
        data = sock.recv(2048)
    except (TimeoutError, OSError) as exc:
        raise SystemExit(f"Transport failure: {exc}")
    print(repr(data))
