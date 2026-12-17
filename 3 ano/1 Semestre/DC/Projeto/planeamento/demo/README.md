# Demo da defesa (21/12, 11h)

Slides no browser, sincronizados com a placa. Ao avançar para um slide, o servidor executa as
ações desse slide (reset, broker, `config/set` assinado, BLE, servidores CoAP) e o painel mostra
o que foi enviado e o que a placa respondeu.

## Correr

```
python3 server.py --sim        # sem placa, para ensaiar os slides (selo "SIMULAÇÃO" no topo)
python3 server.py              # placa real, no portátil Ubuntu
python3 server.py --gravar     # ensaio: guarda os eventos de cada slide em gravacoes/
```

Abrir `http://localhost:8100/` em ecrã inteiro (F11).

| Tecla | |
|---|---|
| → ou espaço | avança e dispara as ações do slide (só na primeira vez) |
| ← | recua, sem disparar nada |
| A | repete as ações do slide |
| F | passa a gravação do ensaio deste slide (selo "GRAVADO NO ENSAIO") |
| R | repõe o relógio dos 10 min |

O relógio arranca ao entrar no primeiro slide depois da capa. A barra em baixo é o tempo
previsto para o slide (fica âmbar quando passa).

## Antes da defesa (pré-voo, na capa)

1. Portátil e placa no hotspot. Parar o serviço do sistema: `sudo systemctl stop mosquitto`.
2. `sudo apt install mosquitto mosquitto-clients libcoap3-bin` e `pip install bleak pyserial`.
3. O URI do nó tem de apontar para o IP do portátil no hotspot (a capa mostra o IP).
4. Período de amostragem a 5 s.
5. O portátil tem de estar emparelhado com o nó (`bluetoothctl`: `pair`, `trust`), senão as
   escritas BLE são recusadas. O emparelhamento ao vivo faz-se com o telemóvel.
6. Chave HMAC e PSK: lidas de `../segredos/` (as de teste, por omissão; `--chave` e `--psk`
   para outras). Para esconder o nome da rede do hotspot, pô-lo em `../segredos/mascarar.txt`.

## Mudar o guião

Tudo em `guiao.json`: título, requisitos, tempo, imagem (`/ev/...` = `econode/docs/evidences/`)
e ações. Tipos de ação: `reset`, `broker` (start/stop), `cfgset`, `ble_read`, `ble_write`,
`proc` (processo de fundo, a saída vai para o painel), `contagem`, `nota`. `${IP}` é o IP do
portátil e `${PSK}` a PSK (nunca aparece no ecrã). `antes` é uma espera em segundos.
