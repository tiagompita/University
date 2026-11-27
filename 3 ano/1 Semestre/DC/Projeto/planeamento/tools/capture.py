#!/usr/bin/env python3
"""
Captura o log serie da placa durante N segundos para um ficheiro.

Uso (no WSL, com o venv do IDF):
  python capture.py <porta> <segundos> <ficheiro> [--reset]

--reset faz reset a placa pelas linhas DTR/RTS (como o idf.py monitor)
antes de capturar, para apanhar o arranque desde o inicio.
"""
import sys
import time

import serial


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 1

    port, seconds, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]
    reset = "--reset" in sys.argv[4:]

    ser = serial.Serial()
    ser.port = port
    ser.baudrate = 115200
    ser.timeout = 0.2
    """
    o Linux ativa DTR e RTS ao abrir a porta; com as duas ativas o circuito
    de auto-reset da placa deixa o EN e o BOOT em alto. Se o pyserial as
    desligasse ao abrir, desligava o DTR primeiro e, nesse instante, so o
    RTS ativo puxa o EN a baixo e a placa reinicia. Por isso ficam ativas.
    """
    ser.dtr = True
    ser.rts = True
    ser.open()

    if reset:
        # so RTS ativo = EN em baixo (reset); BOOT fica alto para arrancar normal
        ser.dtr = False
        time.sleep(0.2)
        ser.dtr = True

    end = time.monotonic() + seconds
    with open(out, "wb") as f:
        while time.monotonic() < end:
            data = ser.read(4096)
            if data:
                f.write(data)
                f.flush()

    ser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
