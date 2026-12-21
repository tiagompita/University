#!/usr/bin/env python3
"""
Apresentacao sincronizada com a placa (defesa do EcoNode).

  python3 server.py                 placa real (portatil Ubuntu, /dev/ttyUSB0)
  python3 server.py --sim           sem placa: eventos simulados, para ensaiar os slides
  python3 server.py --gravar        guarda os eventos de cada slide em gravacoes/ (reserva)

Abre http://localhost:8100/ . Cada slide do guiao.json tem uma lista de acoes; ao avancar
para o slide o browser pede /api/act e este servidor executa-as. Tudo o que e enviado e
recebido (serie, MQTT, BLE, comandos) sai por /events (SSE) para o painel do slide.

So biblioteca padrao, mais: pyserial (serie), bleak (BLE), mosquitto, mosquitto_pub e
mosquitto_sub (MQTT). Segredos: a chave HMAC e a PSK leem-se de ../segredos/ e nunca saem
para o ecra; cada linha de ../segredos/mascarar.txt e trocada por *** em todos os eventos.
"""
import argparse, asyncio, hashlib, hmac, json, os, queue, random, re, shutil, socket
import signal, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", "econode"))
SEG = os.path.normpath(os.path.join(HERE, "..", "segredos"))
NODE = 1019
BASE = "econode/%d/" % NODE
ANSI = re.compile(r"\x1b\[[0-9;]*m")

p = argparse.ArgumentParser()
p.add_argument("--sim", action="store_true")
p.add_argument("--gravar", action="store_true")
p.add_argument("--porta", type=int, default=8100)
p.add_argument("--diario", help="ficheiro onde fica tudo o que aconteceu (eventos, acoes, slides), para analisar depois")
p.add_argument("--serie", default="/dev/ttyUSB0")
p.add_argument("--ip", help="IP do portatil na rede da placa (por omissao, detetado)")
p.add_argument("--chave", default=os.path.join(SEG, "hmac_key_teste.txt"))
p.add_argument("--psk", default=os.path.join(SEG, "dtls_psk_teste.txt"))
ARGS = p.parse_args()


def my_ip():
    if ARGS.ip:
        return ARGS.ip
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def read_secret(path):
    try:
        return open(path, encoding="utf-8").read().strip()
    except OSError:
        return ""


MASK = [l.strip() for l in read_secret(os.path.join(SEG, "mascarar.txt")).splitlines() if l.strip()]
for _f in (ARGS.chave, ARGS.psk):
    if read_secret(_f):
        MASK.append(read_secret(_f))

# ------------------------------------------------------------------ eventos
EVENTS = []                 # todos os eventos desta sessao
SUBS = []                   # uma queue por browser ligado
LOCK = threading.Lock()
STATE = {"slide": "capa", "broker": False}


def uri_demo():
    return "mqtt://%s:1883" % my_ip()


def emit(src, text, d="", **extra):
    """src: cmd | mqtt | ble | serie | coap | nota | sis ; d: '>' enviado, '<' recebido"""
    text = ANSI.sub("", str(text)).rstrip()
    for m in MASK:
        text = text.replace(m, "***")
    ev = dict(id=len(EVENTS), t=time.time(), src=src, d=d, text=text, slide=STATE["slide"], **extra)
    with LOCK:
        EVENTS.append(ev)
        for q in SUBS:
            q.put(ev)
    if src == "serie" and not extra.get("gravado"):
        pre_ligacao(text)
    # leituras por entregar na placa, para a capa dizer quando a fila esvaziou
    if not extra.get("gravado"):
        m = re.search(r"pendentes=(\d+)", text) if src == "serie" else re.search(r'"pending":(\d+)', text) if src == "mqtt" else None
        if m:
            STATE["pend"] = int(m.group(1))
        # leituras a chegar a este broker de ~5 em 5 s: o no ja esta em mqtt para aqui com 5 s,
        # mesmo sem eco config/status (o no so o publica depois de uma alteracao)
        if src == "mqtt" and text.startswith("telemetry"):
            agora = time.time(); antes = STATE.get("tel_t")
            STATE["tel_t"] = agora
            if antes and 3.0 < agora - antes < 8.0:
                STATE["prep"] = "ok"
        # o eco config/status diz em que transporte e periodo o no esta (chega a cada janela do Wi-Fi)
        if src == "mqtt" and text.startswith("config/status"):
            try:
                cfg = json.loads(text[text.index("{"):]).get("config") or {}
                STATE["cfg"] = cfg
                if cfg.get("telemetry_uri") == uri_demo() and cfg.get("sample_period_s") == 5:
                    STATE["prep"] = "ok"
            except ValueError:
                pass
    diario(ev)
    if ARGS.gravar and not extra.get("gravado"):
        os.makedirs(os.path.join(HERE, "gravacoes"), exist_ok=True)
        with open(os.path.join(HERE, "gravacoes", ev["slide"] + ".jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(ev, ensure_ascii=False) + "\n")


DIARIO_LOCK = threading.Lock()


def diario(o):
    """uma linha JSON por acontecimento, com a hora; os segredos ja vem trocados por ***"""
    if not ARGS.diario:
        return
    o = dict(o, t=o.get("t", time.time()))
    with DIARIO_LOCK, open(ARGS.diario, "a", encoding="utf-8") as f:
        f.write(json.dumps(o, ensure_ascii=False) + "\n")


def canal(msg):
    """recado entre as janelas (slides, notas, miniatura); passa pelo servidor para funcionar entre
    perfis e browsers diferentes. Nao fica nos eventos nem nas gravacoes."""
    # o ultimo estado dos slides: se a janela dos slides for recarregada (F5), volta ao mesmo sitio
    if isinstance(msg, dict) and "cur" in msg:
        STATE["ultimo"] = msg
    with LOCK:
        for q in SUBS:
            q.put({"canal": msg})
    # o script do atalho prende o foco do teclado nas janelas da demo, salvo se existir este ficheiro
    if isinstance(msg, dict) and "livre" in msg:
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".livre")
        if msg["livre"]:
            open(f, "w").close()
        elif os.path.exists(f):
            os.remove(f)


def replay(slide):
    path = os.path.join(HERE, "gravacoes", slide + ".jsonl")
    if not os.path.exists(path):
        emit("sis", "sem gravacao para este slide")
        return
    evs = [json.loads(l) for l in open(path, encoding="utf-8")]
    t0 = evs[0]["t"] if evs else 0
    start = time.time()
    for e in evs:
        time.sleep(max(0, (e["t"] - t0) - (time.time() - start)))
        extra = {k: e[k] for k in ("contagem", "rotulo") if k in e}
        emit(e["src"], e["text"], e["d"], gravado=True, **extra)


# ------------------------------------------------------------------ serie
class Serie:
    def __init__(self):
        self.ser = None

    def start(self):
        import serial
        s = serial.Serial()
        s.port, s.baudrate, s.timeout = ARGS.serie, 115200, 0.2
        # DTR e RTS ativas ao abrir, senao a placa reinicia (ver tools/capture.py)
        s.dtr = True
        s.rts = True
        s.open()
        self.ser = s
        threading.Thread(target=self.loop, daemon=True).start()

    def loop(self):
        buf = b""
        while True:
            try:
                buf += self.ser.read(4096)
            except Exception as e:
                emit("sis", "porta serie: %s" % e)
                return
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                line = line.decode("utf-8", "replace").strip()
                if line:
                    emit("serie", line)

    def reset(self):
        # so RTS ativo = EN em baixo; o BOOT fica alto e a placa arranca normal
        self.ser.dtr = False
        time.sleep(0.2)
        self.ser.dtr = True


SERIE = Serie()

# ------------------------------------------------------------------ MQTT
PROCS = {}


# O perfil AppArmor do mosquitto no Ubuntu so o deixa ler configuracoes em /etc/mosquitto/.
# Copia do dashboard/mosquitto.conf: sudo cp ../../econode/dashboard/mosquitto.conf /etc/mosquitto/econode-demo.conf
CONF_ETC = "/etc/mosquitto/econode-demo.conf"


def broker_conf():
    return CONF_ETC if os.path.exists(CONF_ETC) else os.path.join(REPO, "dashboard", "mosquitto.conf")


def broker(op):
    if op == "start" and "broker" not in PROCS:
        PROCS["broker"] = subprocess.Popen(
            ["mosquitto", "-c", broker_conf()],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        STATE["broker"] = True
        emit("cmd", "broker MQTT a correr (1883 e ws 9001)", ">")
    elif op == "stop" and "broker" in PROCS:
        try:
            PROCS["broker"].terminate()
        except PermissionError:
            # sem a regra de signal no AppArmor o broker nao pode ser parado (ver README)
            emit("sis", "o AppArmor nao deixa parar o mosquitto: falta /etc/apparmor.d/local/mosquitto", erro=True)
            return
        PROCS.pop("broker")
        STATE["broker"] = False
        emit("cmd", "broker MQTT parado", ">")


def mqtt_watch():
    """mosquitto_sub em ciclo: quando o broker cai, volta a tentar"""
    while True:
        if not STATE["broker"]:
            time.sleep(0.5)
            continue
        pr = subprocess.Popen(["mosquitto_sub", "-h", "127.0.0.1", "-v", "-t", BASE + "#"],
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for line in pr.stdout:
            topic, _, payload = line.strip().partition(" ")
            emit("mqtt", topic.replace(BASE, "") + "  " + payload, "<")
        time.sleep(0.5)


def subst(v):
    if isinstance(v, str):
        return v.replace("${IP}", my_ip()).replace("${PSK}", read_secret(ARGS.psk))
    if isinstance(v, dict):
        return {k: subst(x) for k, x in v.items()}
    return v


PEDIDO = {}      # ultimo config/set aceitavel que foi enviado, para o slide do pedido repetido


def repete():
    """reenvia, byte a byte, um pedido antigo: quem o tivesse copiado da rede fazia o mesmo"""
    if not PEDIDO:
        raise RuntimeError("ainda não foi enviado nenhum config/set")
    emit("mqtt", "config/set  %s  hmac %s…  (copiado)" % (PEDIDO["shown"], PEDIDO["mac"][:8]), ">")
    subprocess.run(["mosquitto_pub", "-h", "127.0.0.1", "-t", BASE + "config/set", "-q", "1", "-m", PEDIDO["msg"]], check=False)


def cfgset(fields, bad_hmac=False):
    fields = subst(fields)
    key = bytes(32) if bad_hmac else bytes.fromhex(read_secret(ARGS.chave))
    cmd = json.dumps({"counter": int(time.time() * 1000), "set": fields}, separators=(",", ":"))
    mac = hmac.new(key, cmd.encode(), hashlib.sha256).hexdigest()
    shown = {k: ("***" if k in ("wifi_password", "dtls_psk") else v) for k, v in fields.items()}
    emit("mqtt", "config/set  %s  hmac %s…%s" % (json.dumps(shown), mac[:8], " (chave errada)" if bad_hmac else ""), ">")
    msg = json.dumps({"cmd": cmd, "hmac": mac})
    if not bad_hmac and "wifi_ssid" not in fields:
        PEDIDO.update(msg=msg, mac=mac, shown=json.dumps(shown))
    subprocess.run(["mosquitto_pub", "-h", "127.0.0.1", "-t", BASE + "config/set", "-q", "1", "-m", msg], check=False)


# ------------------------------------------------------------------ BLE
def cfg_uuid(i):
    return "e0c0de%02x-0000-4000-8000-%012x" % (i, NODE)


def sig(u):
    return "0000%04x-0000-1000-8000-00805f9b34fb" % u


BLE_CHR = {
    "temp": (sig(0x2A6E), "Temperature 0x2A6E", lambda b: "%.2f °C" % (int.from_bytes(b[:2], "little", signed=True) / 100)),
    "hum": (sig(0x2A6F), "Humidity 0x2A6F", lambda b: "%.2f %%" % (int.from_bytes(b[:2], "little") / 100)),
    "bat": (sig(0x2A19), "Battery Level 0x2A19", lambda b: "%d %%" % b[0]),
    "period": (cfg_uuid(1), "config: período", lambda b: b.decode("utf-8", "replace")),
    "ssid": (cfg_uuid(2), "config: SSID", lambda b: b.decode("utf-8", "replace")),
    "pass": (cfg_uuid(3), "config: password", lambda b: b.decode("utf-8", "replace")),
    "uri": (cfg_uuid(4), "config: URI", lambda b: b.decode("utf-8", "replace")),
}


def liberta_bluez():
    """desliga no BlueZ qualquer ligacao ao no que tenha ficado de um servidor anterior"""
    try:
        out = subprocess.run(["bluetoothctl", "devices"], capture_output=True, text=True, timeout=5).stdout
        for linha in out.splitlines():
            p = linha.split()
            if len(p) >= 3 and p[0] == "Device" and ("EcoNode-%d" % NODE) in linha:
                subprocess.run(["bluetoothctl", "disconnect", p[1]], capture_output=True, timeout=6)
    except Exception:
        pass


class Ble:
    """uma ligacao que fica aberta entre slides (ligar demora alguns segundos)"""
    def __init__(self):
        self.loop = asyncio.new_event_loop()
        self.client = None
        self.dev = None
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        asyncio.run_coroutine_threadsafe(self.prepara(), self.loop)

    async def prepara(self):
        """
        Na capa, antes de tudo: poe o no em mqtt://<este portatil>:1883 com periodo de 5 s, por BLE
        (funciona seja qual for o transporte em que ficou o ultimo ensaio). Depois larga a ligacao,
        para o telemovel conseguir emparelhar mais tarde. Fica tambem guardado o endereco do no.
        Tenta ate conseguir: um ensaio anterior pode ter deixado o no ligado por BLE (e enquanto
        esta ligado o no nao se anuncia).
        """
        STATE["prep"] = None
        # uma ligacao BLE deixada pelo servidor anterior (fechado a meio) prende o no
        liberta_bluez()
        # se o no ja esta em mqtt para este portatil, o eco config/status chega em poucos segundos
        # e nao e preciso BLE nenhum
        for _ in range(30):
            if STATE.get("prep") == "ok":
                emit("ble", "nó já em %s, 5 s: não é preciso BLE" % uri_demo(), "<")
                return
            await asyncio.sleep(0.5)
        for tentativa in range(1, 9):
            # ja esta bem, ou a apresentacao ja comecou: nao prender o BLE que os slides vao usar
            if STATE.get("prep") == "ok" or (STATE.get("ultimo") or {}).get("cur", 0) > 0:
                return
            cfg = STATE.get("cfg") or {}
            try:
                ok = True
                # o periodo primeiro: mudar o URI abre a janela de 60 s em teste, e durante ela o no
                # recusa outras alteracoes (ESP_ERR_INVALID_STATE)
                if cfg.get("sample_period_s") != 5:
                    ok = await self.write("period", "5")
                if ok and cfg.get("telemetry_uri") != uri_demo():
                    ok = await self.write("uri", uri_demo())
                if ok:
                    if STATE.get("prep") != "ok":
                        STATE["prep"] = "escrito por BLE, à espera do 1.º eco por MQTT…"
                    break
                STATE["prep"] = "escrita recusada (tentativa %d)" % tentativa
            except Exception as e:
                m = motivo(e)
                if "não encontrado" in m:
                    m = "o nó não aparece por BLE: o telemóvel (nRF Connect) está ligado a ele? Desliga-o"
                STATE["prep"] = "%s (tentativa %d)" % (m, tentativa)
                emit("ble", STATE["prep"], "<", erro=True)
            finally:
                try:
                    if self.client:
                        await asyncio.wait_for(self.client.disconnect(), 5)
                except Exception:
                    pass
                self.client = None
            liberta_bluez()
            for _ in range(16):
                if STATE.get("prep") == "ok":
                    return
                await asyncio.sleep(0.5)

    async def larga(self):
        try:
            if self.client:
                await asyncio.wait_for(self.client.disconnect(), 4)
        except Exception:
            pass
        self.client = None

    def run(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop).result(75)

    async def conn(self):
        # a ligacao antecipada (slide da passkey) e as leituras do slide Ler podem cruzar-se:
        # quem chega depois espera pela que ja esta a ligar, em vez de abrir outra
        if getattr(self, "lock", None) is None:
            self.lock = asyncio.Lock()
        async with self.lock:
            return await self._conn()

    async def _conn(self):
        from bleak import BleakClient, BleakScanner
        if self.client and self.client.is_connected:
            return self.client
        # a ligacao as vezes fica pendurada depois de cifrada; enquanto dura, o no nao se anuncia.
        # prazo curto, larga-se a ligacao e tenta-se outra vez
        for tentativa in (1, 2):
            if tentativa == 1 and self.dev is not None:
                emit("ble", "a ligar a EcoNode-%d" % NODE, ">")
                dev = self.dev
            else:
                emit("ble", "a procurar EcoNode-%d%s" % (NODE, "" if tentativa == 1 else " (2.ª tentativa)"), ">")
                # o proprio scan ja ficou pendurado no BlueZ (sem devolver nada): prazo por fora
                try:
                    dev = await asyncio.wait_for(BleakScanner.find_device_by_name("EcoNode-%d" % NODE, timeout=12), 16)
                except asyncio.TimeoutError:
                    dev = None
            if dev is None:
                raise RuntimeError("nó não encontrado (há outro aparelho ligado por BLE?)")
            self.dev = dev
            self.client = BleakClient(dev)
            try:
                await asyncio.wait_for(self.client.connect(), 14)
                break
            except Exception:
                try:
                    await asyncio.wait_for(self.client.disconnect(), 5)
                except Exception:
                    pass
                self.client = None
                if tentativa == 2:
                    raise
                await asyncio.sleep(1)
        emit("ble", "ligado", "<")
        return self.client

    async def pede(self, faz):
        """faz(c): uma leitura ou escrita. Se a ligacao caiu, liga outra vez e repete uma vez."""
        for tentativa in (1, 2):
            c = await self.conn()
            try:
                return await faz(c)
            except Exception as e:
                # recusado pelo no (sem permissao, valor invalido): e a resposta, nao uma falha
                if tentativa == 2 or not ligacao_caiu(e):
                    raise
                self.client = None

    async def read(self, car):
        u, name, dec = BLE_CHR[car]
        await self.conn()       # primeiro a ligacao: a linha "a ligar" fica completa antes do pedido
        emit("ble", "read  " + name, ">")
        try:
            emit("ble", dec(bytes(await self.pede(lambda c: c.read_gatt_char(u)))), "<")
        except Exception as e:
            emit("ble", "recusado: %s" % curto(e) if not ligacao_caiu(e) else motivo(e), "<", erro=True)

    async def write(self, car, valor):
        u, name, _ = BLE_CHR[car]
        await self.conn()
        emit("ble", 'write %s  "v1|%s"' % (name, valor), ">")
        try:
            await self.pede(lambda c: c.write_gatt_char(u, ("v1|" + valor).encode(), response=True))
            emit("ble", "aceite", "<")
            return True
        except Exception as e:
            emit("ble", "recusado: %s" % curto(e) if not ligacao_caiu(e) else motivo(e), "<", erro=True)
            return False


def curto(e):
    """'[org.bluez.Error.NotPermitted] Read not permitted' -> 'Read not permitted'"""
    return re.sub(r"\[org\.bluez\.Error\.\w+\]\s*", "", str(e)) or type(e).__name__


def ligacao_caiu(e):
    """a ligacao BLE nao existe ou caiu; o contrario e o no recusar o pedido (Not Permitted, etc.)"""
    t = (str(e) + type(e).__name__).lower()
    return not any(x in t for x in ("not permitted", "notpermitted", "not authorized", "insufficient", "invalid",
                                    "not supported", "att error"))


def motivo(e):
    """o erro da ligacao numa frase curta, para o painel"""
    t = str(e) + type(e).__name__
    for chave, frase in (("InProgress", "já havia uma ligação a ser feita"), ("Timeout", "o nó não respondeu a tempo"),
                         ("não encontrado", "o nó não se está a anunciar (o telemóvel ainda está ligado?)"),
                         ("NotConnected", "a ligação caiu"), ("not connected", "a ligação caiu")):
        if chave in t:
            return "sem ligação BLE: " + frase
    return "sem ligação BLE: " + (str(e) or type(e).__name__)[:80]


BLE = None


def pre_ligacao(text):
    """
    slide da passkey: depois de o telemovel emparelhar (ligacao cifrada) e desligar, o portatil
    liga-se logo, para o slide "Ler" nao esperar pela ligacao. Antes disso nao: o no so aceita
    uma ligacao e o telemovel ficava sem conseguir emparelhar.
    """
    fase = STATE.get("ble_pre")
    if fase == "armado" and "Ligação BLE cifrada" in text:
        STATE["ble_pre"] = "emparelhado"
    elif fase == "emparelhado" and "Cliente BLE desligado" in text and BLE is not None:
        STATE["ble_pre"] = None

        async def liga():
            try:
                await BLE.conn()
            except Exception:
                pass    # o slide Ler volta a tentar; o painel ja mostrou "a ligar"
        asyncio.run_coroutine_threadsafe(liga(), BLE.loop)

# ------------------------------------------------------------------ processos de fundo (servidores CoAP)
def proc(nome, cmd=None, op="start", filtro=None):
    if op == "stop":
        if nome in PROCS:
            PROCS.pop(nome).terminate()
            emit("cmd", nome + " parado", ">")
        return
    if nome in PROCS:
        return
    cmd = [subst(c).replace("${REPO}", REPO) for c in cmd]
    shown = " ".join(os.path.basename(c) if "/" in c else c for c in cmd)
    emit("cmd", shown, ">")
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    PROCS[nome] = pr

    filtro = re.compile(filtro) if filtro else None

    def pump():
        for line in pr.stdout:
            if filtro and not filtro.search(line):
                continue
            # tira a data e o nivel do libcoap ("Dec 17 12:10:09.180 DEBG ***127.0.0.1:5684 <-> ... DTLS: ")
            line = re.sub(r"^\w{3} \d+ [\d:.]+ \w{4} [* ]*", "", line)
            line = re.sub(r"\S+ <-> \S+ \(if\d+\) DTLS: ", "", line)
            line = re.sub(r" \[ Uri-Path:telemetry, Request-Tag:\w+ \]", " /telemetry", line)
            m = re.search(r'"seq":(\d+)', line)
            if m and "c:POST" in line:
                line = re.sub(r"::.*", ":: seq %s" % m.group(1), line)
            line = re.sub(r"^v:1 ", "", line)
            emit("coap", line.strip(), "<", erro="retransmit timeout" in line)
    threading.Thread(target=pump, daemon=True).start()


# ------------------------------------------------------------------ simulacao
SIM = {"seq": 92400, "pending": 0, "period": 5, "uri": "mqtt", "boot": 41}


def sim_log(nivel, tag, texto):
    """linha de log com o formato e os textos do firmware v2.0, para os destaques baterem certo"""
    emit("serie", "%s (%d) %s: %s" % (nivel, (time.time() - SIM.setdefault("t0", time.time())) * 1000 + 567, tag, texto))


def sim_loop():
    while True:
        time.sleep(SIM["period"])
        SIM["seq"] += 1
        coap = SIM["uri"].startswith("coap")
        if SIM.get("fora") or (not coap and not STATE["broker"]):
            SIM["pending"] += 1
            if not SIM.get("fora"):
                sim_log("W", "TELEMETRY", "Erro no transporte MQTT/WS (type=1)")
                sim_log("W", "TELEMETRY", "Desligado do broker MQTT/WS")
            continue
        n = SIM["pending"] + 1
        SIM["pending"] = 0
        for s in range(SIM["seq"] - n + 1, SIM["seq"] + 1):
            falta = SIM["seq"] - s
            if coap:
                emit("coap", ("t:CON c:POST i:%04x /telemetry :: seq %d" if SIM["uri"] == "coaps" else
                              "12:00:00.000 192.168.50.20:5683 CON 0.02 mid=%d token=9f3a61c27be40d18 path=/econode/1019/telemetry seq=%d fv=2 bat=100") % (s % 65536, s), "<")
            else:
                emit("mqtt", 'telemetry  {"format_version":2,"seq":%d,"boot_id":%d,"utc":"%s","temperature_c":%.2f,"humidity_pct":%.2f,"battery_pct":100,"pending":%d}'
                     % (s, SIM["boot"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), 21 + random.random(), 48 + random.random(), falta), "<")
            sim_log("I", "TELEMETRY", "Amostra seq=%d confirmada (%s, cartao, pendentes=%d)" % (s, "CoAP ACK" if coap else "MQTT PUBACK", falta))
            time.sleep(0.15)
        if not coap:
            sim_log("I", "TELEMETRY", "Janela Wi-Fi fechada (fim da escuta), 2410 ms aberta")


def sim_uri(uri):
    """mudanca de transporte: fica em teste e so se grava quando liga ao servidor"""
    esquema = uri.split(":")[0]
    sim_log("W", "CONFIG", "alteracao de rede em teste durante 60 s")
    time.sleep(0.6)
    if esquema in ("mqtt", "ws"):
        sim_log("I", "TELEMETRY", "Cliente MQTT/WS iniciado: " + uri)
        sim_log("I", "TELEMETRY", "Ligado ao broker MQTT/WS")
    else:
        sim_log("I", "TELEMETRY", "Servidor CoAP do no em coap://<ip>:5683 (/telemetry e /config, observaveis)")
        sim_log("I", "TELEMETRY", "Cliente %s iniciado: %s (path=/econode/1019/telemetry)" % ("CoAPS/DTLS" if esquema == "coaps" else "CoAP", uri))
        if esquema == "coaps":
            emit("coap", "got psk_identity: 'econode-1019'", "<")
            emit("coap", "session connected", "<")
            sim_log("I", "TELEMETRY", "Sessao DTLS estabelecida")
    sim_log("I", "CONFIG", "alteracao de rede confirmada e gravada")
    SIM["uri"] = esquema


def sim_revert():
    sim_log("W", "CONFIG", "alteracao de rede sem ligacao em 60 s, revertida")
    sim_log("I", "WIFI_MGR", "Ligação Wi-Fi estabelecida. IP: 192.168.50.20")
    emit("mqtt", 'config/status  {"counter":1797862000000,"result":"reverted","fields":["wifi_ssid","wifi_password"]}', "<")
    SIM["fora"] = False


def sim_act(a):
    t = a["tipo"]
    if t == "reset":
        SIM["boot"] += 1
        SIM["seq"] += 37
        SIM["t0"] = time.time()
        emit("serie", "ESP-ROM:esp32c6-20220919")
        emit("serie", "rst:0x1 (POWERON),boot:0xc (SPI_FAST_FLASH_BOOT)")
        for i in range(40):
            emit("serie", "I (%d) boot: linha %d do bootloader (simulada)" % (27 + i * 4, i))
        for n, tag, l in (("W", "MAIN", "reset: POWERON"), ("I", "SD_CARD", "cartao montado em /sdcard"),
                          ("I", "SD_DATALOG", "fila: %d por entregar, cursor no byte 918273" % SIM["pending"]),
                          ("W", "MAIN", "arranque %d: reset POWERON, cartao ESP_OK, config lido" % SIM["boot"]),
                          ("I", "SAMPLE_BUS_LOG", "Distribuidor iniciado: buffer de 221 bytes, 2 clientes"),
                          ("I", "SENSOR_LOG", "seq comeca em %d" % SIM["seq"]),
                          ("I", "BLE_SERVICE", "BLE inicializado como 'EcoNode-1019'"),
                          ("I", "WIFI_MGR", "Ligação Wi-Fi estabelecida. IP: 192.168.50.20")):
            sim_log(n, tag, l)
            time.sleep(0.15)
    elif t == "broker":
        STATE["broker"] = a["op"] == "start"
        emit("cmd", "broker MQTT " + ("a correr" if STATE["broker"] else "parado"), ">")
    elif t == "cfgset":
        f = subst(a["set"])
        shown = {k: ("***" if k in ("wifi_password", "dtls_psk") else v) for k, v in f.items()}
        emit("mqtt", "config/set  %s  hmac 52df9edd…%s" % (json.dumps(shown), " (chave errada)" if a.get("bad_hmac") else ""), ">")
        time.sleep(0.8)
        net = "wifi_ssid" in f
        res = "err_auth" if a.get("bad_hmac") else ("pending" if net or "telemetry_uri" in f else "ok")
        if res == "ok" and "sample_period_s" in f:
            SIM["period"] = f["sample_period_s"]
        emit("mqtt", 'config/status  {"counter":1797862000000,"result":"%s","config":{"sample_period_s":%d,"telemetry_uri":"%s"}}'
             % (res, SIM["period"], f.get("telemetry_uri", SIM["uri"] + "://" + my_ip())), "<", erro=res.startswith("err"))
        if net:
            SIM["fora"] = True
            sim_log("W", "CONFIG", "alteracao de rede em teste durante 60 s")
            threading.Timer(a.get("sim_revert", 60), sim_revert).start()
        elif res == "pending":
            sim_uri(f["telemetry_uri"])
    elif t == "repete":
        emit("mqtt", 'config/set  {"telemetry_uri": "coap://%s:5683"}  hmac 52df9edd…  (copiado)' % my_ip(), ">")
        time.sleep(1.5)
        emit("mqtt", 'config/status  {"counter":1797862000000,"result":"err_replay"}', "<", erro=True)
    elif t == "ble_read":
        _, name, _ = BLE_CHR[a["car"]]
        emit("ble", "read  " + name, ">")
        time.sleep(0.5)
        val = {"temp": "21.46 °C", "hum": "48.20 %", "bat": "100 %", "period": "v1|%d" % SIM["period"], "uri": "v1|mqtt://…"}.get(a["car"])
        if val:
            emit("ble", val, "<")
        else:
            emit("ble", "recusado: Read Not Permitted (0x02)", "<", erro=True)
    elif t == "ble_write":
        _, name, _ = BLE_CHR[a["car"]]
        v = subst(a["valor"])
        emit("ble", 'write %s  "v1|%s"' % (name, v), ">")
        time.sleep(0.5)
        emit("ble", "aceite", "<")
        sim_log("I", "BLE_SERVICE", "Parâmetro %d recebido via BLE (%d bytes)" % (0 if a["car"] == "period" else 3, len(v)))
        if a["car"] == "period":
            SIM["period"] = int(v)
        if a["car"] == "uri":
            sim_uri(v)
    elif t == "proc":
        emit("cmd", a["nome"] + (" parado" if a.get("op") == "stop" else " a correr"), ">")


# ------------------------------------------------------------------ acoes
def run_actions(acts):
    for a in acts:
        try:
            t = a["tipo"]
            if a.get("antes"):
                time.sleep(a["antes"])
            if t == "nota":
                emit("nota", a["texto"])
            elif t == "contagem":
                emit("sis", a.get("rotulo", ""), contagem=a["segundos"], rotulo=a.get("rotulo", ""))
            elif ARGS.sim:
                sim_act(a)
            elif t == "reset":
                emit("cmd", "reset da placa (EN)", ">")
                SERIE.reset()
            elif t == "broker":
                broker(a["op"])
            elif t == "cfgset":
                cfgset(a["set"], a.get("bad_hmac", False))
            elif t == "repete":
                repete()
            elif t == "ble_pre":
                STATE["ble_pre"] = "armado"
            elif t == "ble_read":
                BLE.run(BLE.read(a["car"]))
            elif t == "ble_write":
                BLE.run(BLE.write(a["car"], subst(a["valor"])))
            elif t == "proc":
                proc(a["nome"], a.get("cmd"), a.get("op", "start"), a.get("filtro"))
        except Exception as e:
            if a.get("tipo", "").startswith("ble"):
                emit("ble", motivo(e), "<", erro=True)
            else:
                emit("sis", "ação %s falhou: %s" % (a.get("tipo"), str(e) or type(e).__name__), erro=True)


def preflight():
    if ARGS.sim:
        return [["modo", False, "SIMULAÇÃO: sem placa"]]
    r = []
    r.append(["porta série", os.path.exists(ARGS.serie), ARGS.serie])
    for b in ("mosquitto", "mosquitto_pub", "mosquitto_sub", "coap-server-openssl"):
        r.append([b, shutil.which(b) is not None, ""])
    try:
        import bleak  # noqa
        r.append(["bleak", True, ""])
    except ImportError:
        r.append(["bleak", False, "pip install bleak"])
    r.append(["chave HMAC", bool(read_secret(ARGS.chave)), ""])
    r.append(["PSK", bool(read_secret(ARGS.psk)), ""])
    ip = my_ip()
    r.append(["IP do portátil", not ip.startswith("127."), ip])
    r.append(["conf do broker", os.path.exists(CONF_ETC), "" if os.path.exists(CONF_ETC) else "sudo cp ../../econode/dashboard/mosquitto.conf " + CONF_ETC])
    r.append(["broker", STATE["broker"], ""])
    p = STATE.get("prep")
    r.append(["nó em mqtt, 5 s", p == "ok", "a preparar…" if p is None else "" if p == "ok" else p])
    # uma fila cheia de outros ensaios entrega-se toda no arranque da demo (LED amarelo, serie cheia)
    p = STATE.get("pend")
    r.append(["fila da placa vazia", p is not None and p <= 1,
              "à espera da 1.ª leitura" if p is None else "%d leituras por entregar, espera" % p if p > 1 else "0 por entregar"])
    return r


# ------------------------------------------------------------------ HTTP
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
        ".png": "image/png", ".jpg": "image/jpeg", ".mp4": "video/mp4", ".gif": "image/gif", ".svg": "image/svg+xml"}
ROOTS = {"/ev/": os.path.join(REPO, "docs", "evidences"), "/dash/": os.path.join(REPO, "dashboard"), "/": HERE}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/events":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            q = queue.Queue()
            with LOCK:
                SUBS.append(q)
            try:
                while True:
                    try:
                        ev = q.get(timeout=10)
                        self.wfile.write(("data: %s\n\n" % json.dumps(ev, ensure_ascii=False)).encode())
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except OSError:
                pass
            finally:
                with LOCK:
                    SUBS.remove(q)
            return
        if path == "/api/info":
            return self.send(200, json.dumps({"sim": ARGS.sim, "ip": my_ip(), "preflight": preflight(), "ultimo": STATE.get("ultimo")}).encode())
        if path == "/":
            path = "/index.html"
        for prefix, root in ROOTS.items():
            if path.startswith(prefix):
                full = os.path.normpath(os.path.join(root, path[len(prefix):]))
                if full.startswith(root) and os.path.isfile(full) and "segredos" not in full:
                    return self.send(200, open(full, "rb").read(), MIME.get(os.path.splitext(full)[1], "application/octet-stream"))
                break
        self.send(404, b"{}")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        if self.path == "/api/act":
            STATE["slide"] = body.get("slide", STATE["slide"])
            diario({"src": "act", "slide": STATE["slide"], "acoes": [a.get("tipo") for a in body.get("acoes", [])]})
            threading.Thread(target=run_actions, args=(body.get("acoes", []),), daemon=True).start()
        elif self.path == "/api/canal":
            canal(body)
            diario({"src": "canal", "msg": body})
        elif self.path == "/api/replay":
            STATE["slide"] = body["slide"]
            threading.Thread(target=replay, args=(body["slide"],), daemon=True).start()
        self.send(200, b"{}")


def main():
    global BLE
    if ARGS.sim:
        STATE["broker"] = True
        threading.Thread(target=sim_loop, daemon=True).start()
    else:
        BLE = Ble()
        try:
            SERIE.start()
        except Exception as e:
            print("porta serie:", e)
        broker("start")
        threading.Thread(target=mqtt_watch, daemon=True).start()
    print("http://localhost:%d/  %s  IP %s" % (ARGS.porta, "(SIMULACAO)" if ARGS.sim else "", my_ip()))
    # o atalho fecha o servidor com SIGTERM: tratado como Ctrl+C, para largar o BLE antes de sair
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    signal.signal(signal.SIGHUP, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        ThreadingHTTPServer(("127.0.0.1", ARGS.porta), H).serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if BLE is not None:
            try:
                asyncio.run_coroutine_threadsafe(BLE.larga(), BLE.loop).result(5)
            except Exception:
                pass
            liberta_bluez()
        for pr in PROCS.values():
            try:
                pr.terminate()
            except PermissionError:
                print("o AppArmor nao deixou parar o mosquitto")


if __name__ == "__main__":
    main()
