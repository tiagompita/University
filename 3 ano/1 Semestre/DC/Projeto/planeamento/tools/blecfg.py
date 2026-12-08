#!/usr/bin/env python3
"""
Le ou escreve uma caracteristica de configuracao do EcoNode por BLE (precisa do bleak).

  python blecfg.py period 10          escreve "v1|10"
  python blecfg.py uri mqtt://...     escreve "v1|mqtt://..."
  python blecfg.py period             le
Mostra o erro ATT quando a escrita e recusada (0x80 validacao, 0x81 ocupado).
"""
import asyncio, sys
from bleak import BleakClient, BleakScanner

NODE = 1019
CHR = {"period": 1, "ssid": 2, "pass": 3, "uri": 4}

def uuid(idx):
    return "e0c0de%02x-0000-4000-8000-%012x" % (idx, NODE)

async def main():
    what = sys.argv[1]
    value = sys.argv[2] if len(sys.argv) > 2 else None
    dev = await BleakScanner.find_device_by_name("EcoNode-%d" % NODE, timeout=15)
    if dev is None:
        print("no nao encontrado"); return 2
    async with BleakClient(dev) as c:
        if value is None:
            print("lido:", (await c.read_gatt_char(uuid(CHR[what]))).decode("utf-8", "replace"))
            return 0
        try:
            await c.write_gatt_char(uuid(CHR[what]), ("v1|" + value).encode(), response=True)
            print("escrita aceite:", what)
        except Exception as e:
            print("escrita recusada:", what, "->", e)
            return 1
    return 0

if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
