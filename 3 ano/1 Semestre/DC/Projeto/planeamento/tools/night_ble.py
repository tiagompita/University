#!/usr/bin/env python3
"""Procura o anuncio BLE do no a partir do PC e conta os anuncios recebidos.
Imprime BLE_OK <nome> <rssi> <n anuncios> ou BLE_FALHOU.  python night_ble.py [segundos]"""
import asyncio, sys
from bleak import BleakScanner

async def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
    found = {}
    def cb(dev, adv):
        name = adv.local_name or dev.name or ""
        if name.startswith("EcoNode"):
            n = found.get(name, (0, 0))[1]
            found[name] = (adv.rssi, n + 1)
    s = BleakScanner(cb)
    await s.start(); await asyncio.sleep(secs); await s.stop()
    if found:
        for n, (r, c) in found.items():
            print("BLE_OK", n, r, "anuncios=%d em %.0f s" % (c, secs))
    else:
        print("BLE_FALHOU em %.0f s" % secs)

asyncio.run(main())
