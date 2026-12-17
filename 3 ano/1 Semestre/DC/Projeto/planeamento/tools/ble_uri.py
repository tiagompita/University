#!/usr/bin/env python3
"""
Escreve o URI de telemetria do no por BLE a partir do PC (o URI nao e segredo).
O PC tem de estar emparelhado com o no pelo Windows (a escrita exige ligacao cifrada e
autenticada); este script nao emparelha nem escreve credenciais.

  python ble_uri.py [--write <uri>] [--secs 20]

Sem --write so liga, le o URI atual e desliga (serve para ver se o bond ficou).
"""
import argparse, asyncio, sys
from bleak import BleakClient, BleakScanner

NAME = "EcoNode-1019"
URI_CHR = "e0c0de04-0000-4000-8000-0000000003fb"


async def main():
    a = argparse.ArgumentParser()
    a.add_argument("--write")
    a.add_argument("--secs", type=float, default=20.0)
    a = a.parse_args()

    # o nome no anuncio; num dispositivo emparelhado o Windows pode mostrar outro nome
    dev = await BleakScanner.find_device_by_filter(lambda d, adv: (adv.local_name or d.name or "") == NAME, timeout=a.secs)
    if dev is None:
        print("BLE_FALHOU nao encontrei", NAME); return 1
    async with BleakClient(dev, timeout=30.0) as c:
        print("ligado a", NAME)
        cur = await c.read_gatt_char(URI_CHR)
        print("URI atual:", cur.decode("utf-8", "replace"))
        if a.write:
            await c.write_gatt_char(URI_CHR, ("v1|" + a.write).encode(), response=True)
            print("escrita aceite:", a.write)
            cur = await c.read_gatt_char(URI_CHR)
            print("URI depois:", cur.decode("utf-8", "replace"))
    print("desligado")
    return 0


try:
    sys.exit(asyncio.run(main()))
except Exception as e:
    print("BLE_ERRO", type(e).__name__, e)
    sys.exit(2)
