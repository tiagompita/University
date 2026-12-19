#!/usr/bin/env python3
"""
Testa, peca a peca, tudo o que a demo usa na placa real. Correr no portatil da apresentacao,
com a placa ligada e o portatil e a placa na mesma rede (hotspot):

  python3 testar.py               serie, broker, BLE, config/set, CoAP e CoAPS (~3 min)
  python3 testar.py --reversao    o mesmo e, no fim, a reversao de 60 s (~+2 min)

Nao mexe no firmware nem no cartao. Deixa o no em mqtt://<IP deste portatil>:1883 com periodo 5 s.
O resultado vai para o ecra e para testar.log (sem chaves nem nome da rede).
"""
import asyncio, hashlib, hmac, json, os, re, shutil, socket, subprocess, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "econode"))
SEG = os.path.normpath(os.path.join(HERE, "..", "segredos"))
NODE, BASE, PORTA = 1019, "econode/1019/", "/dev/ttyUSB0"
REVERSAO = "--reversao" in sys.argv
LOG = open(os.path.join(HERE, "testar.log"), "w", encoding="utf-8")


def segredo(nome):
    try:
        return open(os.path.join(SEG, nome), encoding="utf-8").read().strip()
    except OSError:
        return ""


CHAVE, PSK = segredo("hmac_key_teste.txt"), segredo("dtls_psk_teste.txt")
MASK = [x for x in [CHAVE, PSK] + segredo("mascarar.txt").splitlines() if x.strip()]
RES = []


def out(s):
    for m in MASK:
        s = s.replace(m, "***")
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def res(nome, ok, info=""):
    RES.append((nome, ok))
    out("%-30s %s  %s" % (nome, "OK   " if ok else "FALHA", info))


def ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    finally:
        s.close()


IP = ip()

# ---------------------------------------------------------------- 1. ferramentas
out("== 1. ferramentas  (IP deste portatil: %s)" % IP)
falta = [b for b in ("mosquitto", "mosquitto_pub", "mosquitto_sub", "coap-server-openssl") if not shutil.which(b)]
res("programas", not falta, "faltam: " + " ".join(falta) if falta else "")
mods = []
for m in ("serial", "bleak"):
    try:
        __import__(m)
    except ImportError:
        mods.append(m)
res("modulos python", not mods, "pip install " + " ".join("pyserial" if m == "serial" else m for m in mods) if mods else "")
res("chave HMAC e PSK de teste", bool(CHAVE and PSK), "" if CHAVE and PSK else "faltam ficheiros em planeamento/segredos/")
ocupadas = [p for p in (1883, 9001, 5683, 5684, 8100)
            if subprocess.run(["bash", "-c", "ss -lntu | grep -q ':%d '" % p]).returncode == 0]
res("portas livres", not ocupadas, "ocupadas: %s (sudo systemctl stop mosquitto?)" % ocupadas if ocupadas else "")
res("IP na rede local", not IP.startswith("127."), IP)
if falta or mods or not (CHAVE and PSK):
    out("\nResolve o que falta e volta a correr.")
    sys.exit(1)

# ---------------------------------------------------------------- 2. porta serie (com reset)
import serial

SERIE = []


def ler_serie(ser):
    buf = b""
    while ser.is_open:
        try:
            buf += ser.read(4096)
        except Exception:
            return
        while b"\n" in buf:
            l, buf = buf.split(b"\n", 1)
            l = re.sub(r"\x1b\[[0-9;]*m", "", l.decode("utf-8", "replace")).strip()
            if l:
                SERIE.append((time.time(), l))


out("\n== 2. porta serie (reset da placa)")
try:
    ser = serial.Serial()
    ser.port, ser.baudrate, ser.timeout = PORTA, 115200, 0.2
    ser.dtr = True
    ser.rts = True
    ser.open()
    threading.Thread(target=ler_serie, args=(ser,), daemon=True).start()
    ser.dtr = False
    time.sleep(0.2)
    ser.dtr = True
    time.sleep(12)
    n = len(SERIE)
    res("serie a receber", n > 5, "%d linhas em 12 s" % n)
    for marca in ("SD_CARD", "CONFIG", "SENSOR", "BLE_SERVICE"):
        linhas = [l for _, l in SERIE if re.search(r"\) %s\w*:" % marca, l)]
        out("   %-8s %s" % (marca, linhas[0][:110] if linhas else "(nada)"))
    erros = [l for _, l in SERIE if l.startswith("E ")]
    if erros:
        out("   erros no arranque: %d, o 1.o: %s" % (len(erros), erros[0][:110]))
except Exception as e:
    res("serie a receber", False, str(e) + "  (permissao? sudo usermod -aG dialout $USER e voltar a entrar)")
    ser = None

# ---------------------------------------------------------------- 3. BLE
out("\n== 3. BLE")


def cuuid(i):
    return "e0c0de%02x-0000-4000-8000-%012x" % (i, NODE)


def suuid(u):
    return "0000%04x-0000-1000-8000-00805f9b34fb" % u


class Ligacao:
    """BleakClient com um disconnect que nao rebenta: com o BlueZ, o disconnect da as vezes EOFError
    no D-Bus depois de as leituras e escritas ja terem corrido bem"""
    def __init__(self, dev):
        from bleak import BleakClient
        self.c = BleakClient(dev)

    async def __aenter__(self):
        await self.c.connect()
        return self.c

    async def __aexit__(self, *exc):
        try:
            await self.c.disconnect()
        except Exception as e:
            out("   (BLE: disconnect deu %s, ignorado)" % type(e).__name__)
        return False


async def ble():
    from bleak import BleakClient, BleakScanner
    dev = await BleakScanner.find_device_by_name("EcoNode-%d" % NODE, timeout=20)
    res("anuncio EcoNode-1019", dev is not None, dev.address if dev else "nao encontrado em 20 s")
    if dev is not None:
        ENDERECO.append(dev.address)
    if dev is None:
        return False
    async with Ligacao(dev) as c:
        b = bytes(await c.read_gatt_char(suuid(0x2A6E)))
        res("ler temperatura (ESS)", True, "%.2f C" % (int.from_bytes(b[:2], "little", signed=True) / 100))
        b = bytes(await c.read_gatt_char(suuid(0x2A19)))
        res("ler bateria (0x180F)", True, "%d %%" % b[0])
        try:
            await c.read_gatt_char(cuuid(2))
            res("SSID ilegivel (RNF6')", False, "conseguiu ler o SSID!")
        except Exception as e:
            res("SSID ilegivel (RNF6')", True, type(e).__name__)
        ok = True
        for i, v in ((4, "mqtt://%s:1883" % IP), (1, "5")):
            try:
                await c.write_gatt_char(cuuid(i), ("v1|" + v).encode(), response=True)
                res("escrever %s" % ("URI" if i == 4 else "periodo"), True, v)
            except Exception as e:
                res("escrever %s" % ("URI" if i == 4 else "periodo"), False, "%s  (portatil emparelhado com o no?)" % e)
                ok = False
        return ok


ENDERECO = []   # o endereco visto no passo 3, para quando o scan nao encontra o no


def ble_uri(v):
    """muda o URI por BLE. Tenta 3 vezes: o scan as vezes nao ve o no logo a seguir a outra
    ligacao, e com a janela de confirmacao do pedido anterior aberta o no responde BUSY (0x81)"""
    async def go():
        from bleak import BleakScanner
        dev = await BleakScanner.find_device_by_name("EcoNode-%d" % NODE, timeout=20)
        if dev is None and ENDERECO:
            dev = await BleakScanner.find_device_by_address(ENDERECO[0], timeout=10)
        if dev is None:
            raise RuntimeError("no nao encontrado no scan")
        async with Ligacao(dev) as c:
            await c.write_gatt_char(cuuid(4), ("v1|" + v).encode(), response=True)
    for tentativa in range(3):
        try:
            asyncio.run(go())
            return True
        except Exception as e:
            ocupado = "0x81" in str(e)
            out("   escrita BLE falhou (%d/3): %s" % (tentativa + 1, "no ocupado (janela do pedido anterior aberta)" if ocupado else e))
            time.sleep(10)
    return False


try:
    ble_ok = asyncio.run(ble())
except Exception as e:
    res("BLE", False, "%s %s" % (type(e).__name__, e))
    ble_ok = False

# ---------------------------------------------------------------- 4. MQTT
out("\n== 4. MQTT (broker proprio)")
PROCS = []
# o perfil AppArmor do mosquitto no Ubuntu so o deixa ler configuracoes em /etc/mosquitto/
CONF_ETC = "/etc/mosquitto/econode-demo.conf"
conf = CONF_ETC if os.path.exists(CONF_ETC) else os.path.join(REPO, "dashboard", "mosquitto.conf")
broker = subprocess.Popen(["mosquitto", "-c", conf],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
PROCS.append(broker)
time.sleep(1)
res("broker a correr", broker.poll() is None, "" if broker.poll() is None else
    "o mosquitto saiu (porta ocupada?%s)" % ("" if conf == CONF_ETC else " falta: sudo cp ../../econode/dashboard/mosquitto.conf " + CONF_ETC))
MSG = []


def sub():
    p = subprocess.Popen(["mosquitto_sub", "-h", "127.0.0.1", "-v", "-t", BASE + "#"], stdout=subprocess.PIPE, text=True)
    PROCS.append(p)
    for l in p.stdout:
        t, _, pl = l.strip().partition(" ")
        MSG.append((time.time(), t.replace(BASE, ""), pl))


threading.Thread(target=sub, daemon=True).start()


def esperar(cond, seg):
    t0 = time.time()
    while time.time() - t0 < seg:
        r = cond()
        if r:
            return r
        time.sleep(0.2)
    return None


def tele(desde):
    return [json.loads(p) for t, tp, p in MSG if t >= desde and tp == "telemetry"]


import ipaddress


def rede_do_no():
    for _, l in reversed(SERIE):
        m = re.search(r"sta ip: ([\d.]+), mask: ([\d.]+)", l)
        if m:
            return ipaddress.ip_network("%s/%s" % m.groups(), strict=False), m.group(1)
    return None, None


rede, ip_no = esperar(lambda: rede_do_no()[0] and rede_do_no(), 20) or (None, None)
if rede:
    junto = ipaddress.ip_address(IP) in rede
    res("no e portatil na mesma rede", junto, "no %s, portatil %s" % (ip_no, IP) +
        ("" if junto else "  (liga o portatil ao hotspot do no)"))
else:
    out("   (nao vi o IP do no na serie)")
t0 = time.time()
if not ble_ok:
    out("   (sem BLE: o no fica com o URI que tiver; se nao for mqtt://%s:1883 nao chega nada)" % IP)
r = esperar(lambda: len(tele(t0)) >= 3, 45)
ts = tele(t0)
res("telemetria a chegar", bool(ts), "%d mensagens em %.0f s" % (len(ts), time.time() - t0))
if ts:
    j = ts[-1]
    faltam = [k for k in ("seq", "boot_id", "battery_pct", "pending") if k not in j]
    res("campos do payload", not faltam, "faltam %s" % faltam if faltam else "seq %s, pending %s" % (j["seq"], j["pending"]))
    # o utc so vem nas leituras com hora conhecida: as da fila, de antes da hora, podem nao o ter
    com_utc = esperar(lambda: [x for x in tele(t0) if "utc" in x], 30)
    res("utc nas leituras novas", bool(com_utc), com_utc[-1]["utc"] if com_utc else "nenhuma leitura com utc em 30 s")
    seqs = [x["seq"] for x in ts]
    res("seq seguidos", all(b == a + 1 for a, b in zip(seqs, seqs[1:])), str(seqs))
    tc = [t for t, tp, _ in MSG if t >= t0 and tp == "telemetry"]
    if len(tc) > 2:
        out("   intervalo entre leituras: %.1f s (periodo pedido: 5 s)" % ((tc[-1] - tc[1]) / (len(tc) - 2)))


def cfgset(campos, chave_errada=False):
    key = bytes(32) if chave_errada else bytes.fromhex(CHAVE)
    cmd = json.dumps({"counter": int(time.time() * 1000), "set": campos}, separators=(",", ":"))
    mac = hmac.new(key, cmd.encode(), hashlib.sha256).hexdigest()
    t = time.time()
    subprocess.run(["mosquitto_pub", "-h", "127.0.0.1", "-t", BASE + "config/set", "-q", "1",
                    "-m", json.dumps({"cmd": cmd, "hmac": mac})], check=False)
    return t


def ecos(desde):
    return [json.loads(p).get("result") for t, tp, p in MSG if t >= desde and tp == "config/status"]


out("\n== 5. config/set assinado")
t = cfgset({"sample_period_s": 5}, chave_errada=True)
r = esperar(lambda: ecos(t), 20)
res("chave errada recusada", r == ["err_auth"], str(r))
t = cfgset({"sample_period_s": 5, "dtls_psk_id": "econode-1019", "dtls_psk": PSK})
# dtls_psk e um campo de rede: abre a janela de confirmacao, o 1.o eco e "pending" e depois "ok"
r = esperar(lambda: [e for e in ecos(t) if e != "pending"], 60)
r = ecos(t)
res("pedido certo aceite", "ok" in r, str(r) if "ok" in r else "%s  (err_auth = a chave da placa nao e a de teste)" % r)

out("\n== 6. mqtt -> ws")
t = cfgset({"telemetry_uri": "ws://%s:9001/" % IP})
esperar(lambda: ecos(t), 20)
time.sleep(2)
t1 = time.time()
r = esperar(lambda: len(tele(t1)) >= 2, 30)
res("telemetria por ws://", bool(r), "%d mensagens" % len(tele(t1)))


def servidor(cmd, filtro=None):
    linhas = []
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    PROCS.append(p)

    def bomba():
        for l in p.stdout:
            if not filtro or re.search(filtro, l):
                linhas.append(l.strip())
    threading.Thread(target=bomba, daemon=True).start()
    return p, linhas


out("\n== 7. ws -> coap")
coap, lc = servidor(["python3", "-u", os.path.join(REPO, "tools", "coap_tool.py"), "server", "--port", "5683"], "CON|RETX|DUP")
time.sleep(1)
t = cfgset({"telemetry_uri": "coap://%s:5683" % IP})
# so conta telemetria: um CON vazio para path=/ e um CoAP ping, nao uma leitura
r = esperar(lambda: [l for l in lc if "/telemetry" in l and re.search(r"seq=\d", l)], 40)
res("CON a chegar ao servidor CoAP", bool(r), r[-1][:110] if r else "nada em 40 s")
time.sleep(8)
cons = [l for l in lc if "CON" in l]
res("sem retransmissoes", not [l for l in cons if "RETX" in l], "%d CON" % len(cons))

out("\n== 8. coap -> coaps (por BLE)")
coap.terminate()
time.sleep(0.5)
dtls, ld = servidor(["coap-server-openssl", "-A", "0.0.0.0", "-p", "5683", "-k", PSK, "-h", "econode", "-d", "10", "-v", "7"],
                    "psk_identity|session connected|c:POST|t:ACK|retransmit timeout")
time.sleep(1)
if ble_ok and ble_uri("coaps://%s:5684" % IP):
    r = esperar(lambda: [l for l in ld if "session connected" in l], 40)
    res("handshake DTLS", bool(r), "")
    r = esperar(lambda: [l for l in ld if "t:ACK c:2." in l], 30)
    res("POST com ACK 2.xx", bool(r), r[-1][-60:] if r else "nada (4.04 = servidor sem -d)")
else:
    res("handshake DTLS", False, "sem BLE nao da para mudar o URI")

out("\n== 9. de volta a mqtt (por BLE)")
dtls.terminate()
if ble_ok and ble_uri("mqtt://%s:1883" % IP):
    t1 = time.time()
    r = esperar(lambda: len(tele(t1)) >= 2, 45)
    seqs = sorted(x["seq"] for x in tele(t0))
    buracos = [b for a, b in zip(seqs, seqs[1:]) if b != a + 1]
    res("telemetria por mqtt de novo", bool(r), "")
    out("   seq recebidos em MQTT/WS de %s a %s (os de CoAP foram para o servidor CoAP)" % (seqs[0] if seqs else "-", seqs[-1] if seqs else "-"))

if REVERSAO:
    out("\n== 10. reversao (SSID que nao existe, 60 s)")
    t = cfgset({"wifi_ssid": "rede-que-nao-existe", "wifi_password": "12345678"})
    r = esperar(lambda: "pending" in ecos(t) and "pending", 20)
    res("eco pending", bool(r), str(ecos(t)) if r else "%s  (firmware: o Wi-Fi muda 50 ms depois e o eco QoS 0 fica adiado e e substituido pelo reverted)" % ecos(t))
    r = esperar(lambda: "reverted" in ecos(t) and "reverted", 120)
    res("eco reverted", bool(r), "%.0f s depois do pedido" % (time.time() - t))

# o slide "rede cai" precisa de parar o broker: com o AppArmor sem regra de signal, nao da
try:
    broker.terminate()
    broker.wait(5)
    res("broker parado (slide rede cai)", True)
except (PermissionError, subprocess.TimeoutExpired) as e:
    res("broker parado (slide rede cai)", False, "%s: falta a regra de signal do AppArmor (ver README)" % type(e).__name__)
for p in PROCS[1:]:
    p.terminate()
if ser:
    ser.close()
out("\n== resumo: %d OK, %d FALHA" % (sum(1 for _, o in RES if o), sum(1 for _, o in RES if not o)))
for n, o in RES:
    if not o:
        out("   FALHA: " + n)
