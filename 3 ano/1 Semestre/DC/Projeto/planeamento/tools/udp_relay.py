#!/usr/bin/env python3
"""
Reencaminha UDP de uma porta do Windows para um servidor no WSL (a rede do WSL e NAT e o
portproxy do Windows nao faz UDP). Um cliente de cada vez.

  python udp_relay.py 5684 172.27.142.189 5684

Cada porta de origem do cliente fica com um socket proprio para o servidor. Sem isso o
servidor via sempre o mesmo par e tomava um handshake DTLS novo por dados da sessao antiga.
"""
import select, socket, sys

def main():
    port, dst = int(sys.argv[1]), (sys.argv[2], int(sys.argv[3]))
    front = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    front.bind(("0.0.0.0", port))
    back = None
    client = None
    print("relay UDP %d -> %s:%d" % (port, dst[0], dst[1]), flush=True)
    while True:
        r, _, _ = select.select([front] + ([back] if back else []), [], [])
        for s in r:
            try:
                data, addr = s.recvfrom(4096)
            except ConnectionResetError:
                continue
            if s is front:
                if addr != client:
                    if back:
                        back.close()
                    back = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                    back.bind(("0.0.0.0", 0))
                    client = addr
                back.sendto(data, dst)
            elif client is not None:
                front.sendto(data, client)

if __name__ == "__main__":
    main()
