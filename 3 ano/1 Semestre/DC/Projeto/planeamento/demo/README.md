# Demo da defesa (21/12, 11h)

Slides no browser, sincronizados com a placa. Ao avançar para um slide, o servidor executa as
ações desse slide (reset, broker, `config/set` assinado, BLE, servidores CoAP) e o painel mostra
o que foi enviado e o que a placa respondeu.

## Correr

No dia: o atalho **Demo EcoNode** no ambiente de trabalho corre `iniciar-demo.sh`. Para o mosquitto do
sistema (pede a password), arranca `server.py` com a placa, abre os slides em ecrã inteiro no projetor e
as notas no portátil (Chrome/Chromium: cada janela no seu ecrã; Firefox: os slides passam-se com
Super+Shift+seta). Ctrl+C no terminal termina. As janelas falam pelo servidor (`/api/canal`), por isso
podem ser de perfis diferentes.


```
python3 server.py --sim        # sem placa, para ensaiar os slides (selo "SIMULAÇÃO" no topo)
python3 server.py              # placa real, no portátil Ubuntu
python3 server.py --gravar     # ensaio: guarda os eventos de cada slide em gravacoes/
```

Abrir `http://localhost:8100/` em ecrã inteiro (F11).

| Tecla | |
|---|---|
| → , espaço, PageDown ou ▶ nas notas | passa ao requisito seguinte; no último, ao slide seguinte (dispara as ações só na primeira vez) |
| ← , PageUp ou ◀ nas notas | volta ao requisito anterior; no primeiro, ao slide anterior (sem disparar nada) |
| A | repete as ações do slide |
| F | passa a gravação do ensaio deste slide (selo "GRAVADO NO ENSAIO") |
| ↓ / ↑ | abre o requisito seguinte / anterior do slide, sem mudar de slide |
| P | pausa (só marca PAUSA nos ecrãs) |
| R | repõe o relógio dos 10 min |

O relógio arranca ao entrar no primeiro slide depois da capa. A barra em baixo é o tempo
previsto para o slide (fica âmbar quando passa).

## Testar com a placa (antes de ensaiar)

```
python3 testar.py               # ~3 min: série, BLE, MQTT, config/set, ws, CoAP, CoAPS
python3 testar.py --reversao    # o mesmo e a reversão de 60 s
```

Escreve OK/FALHA por peça e guarda tudo em `testar.log` (sem chaves). Deixa o nó em
`mqtt://<IP do portátil>:1883` com período de 5 s, pronto para a demo.

Emparelhar o portátil com o nó (uma vez; o bond fica):

```
bluetoothctl
  agent KeyboardOnly
  default-agent
  scan on            # esperar por EcoNode-1019 e copiar o endereço
  pair <endereço>    # escrever o PIN que aparece no TFT
  trust <endereço>
  quit
```

## Antes da defesa (pré-voo, na capa)

**Na capa o servidor prepara o nó por BLE** (URI `mqtt://<IP do portátil>:1883` e período 5 s), seja qual for
o transporte em que ficou o último ensaio, e depois larga a ligação. O portátil tem de estar emparelhado.

**A fila da placa tem de estar vazia antes de começar.** Com a placa ligada sem servidor (entre ensaios,
com período de 5 s) as leituras acumulam no cartão: 720 por hora. Ao arrancar a demo saem todas
(LED amarelo, série cheia). Abrir o atalho uns minutos antes e esperar na capa pelo ✓ "fila da placa
vazia". Entre ensaios, desligar a placa da alimentação.

1. Portátil e placa no hotspot. Parar o serviço do sistema: `sudo systemctl stop mosquitto`.
   O AppArmor do Ubuntu só deixa o mosquitto ler configurações em `/etc/mosquitto/` (uma vez):
   `sudo cp ../../econode/dashboard/mosquitto.conf /etc/mosquitto/econode-demo.conf`.
   O mesmo perfil não deixa parar o broker (slide "rede cai"); acrescentar a regra e recarregar (uma vez):
   `echo 'signal (receive) set=(term, int, kill),' | sudo tee /etc/apparmor.d/local/mosquitto`
   e `sudo apparmor_parser -r /etc/apparmor.d/mosquitto`.
2. `sudo apt install mosquitto mosquitto-clients libcoap3-bin` e `pip install bleak pyserial`
   (`--break-system-packages` ou num venv). Porta série sem sudo: `sudo usermod -aG dialout $USER` e voltar a entrar.
3. O URI do nó tem de apontar para o IP do portátil no hotspot (a capa mostra o IP).
4. Período de amostragem a 5 s.
5. O portátil tem de estar emparelhado com o nó (`bluetoothctl`: `pair`, `trust`), senão as
   escritas BLE são recusadas. O emparelhamento ao vivo faz-se com o telemóvel.
6. Chave HMAC e PSK: lidas de `../segredos/` (as de teste, por omissão; `--chave` e `--psk`
   para outras). Para esconder o nome da rede do hotspot, pô-lo em `../segredos/mascarar.txt`.

## Notas do apresentador (no ecrã do portátil)

`http://localhost:8100/notas.html` mostra, para o slide atual, os tópicos do que dizer (o do requisito
aberto fica realçado), os requisitos, a pista, o que vem a seguir e o relógio. Segue os slides
sozinha e as teclas dela comandam os slides, por isso o rato e o teclado ficam no portátil.
O texto do requisito aberto aparece em grande; o que vem a seguir fica em baixo, esbatido. No canto
há uma miniatura do projetor (`index.html?espelho`, uma cópia que não dispara ações). As frases
estão em `guiao.json`, no campo `fala` de cada slide: uma lista por requisito, prontas a dizer.
Nada avança sozinho: tudo passa à mão. O `tempo` de cada requisito (`{"r": "RF7", "tempo": 10, ...}`) é só o
tempo previsto: a soma dá o tempo do slide, que alimenta a barra de tempo em baixo.

**Foco do teclado.** Um clique dentro das notas nunca lhes tira o foco nem avança nada (só os botões ◀ ▶, no canto superior direito). Se o foco for para outra janela,
as notas ficam com um aviso vermelho (um clique resolve). Com o `xdotool` instalado
(`sudo apt install xdotool`), o atalho devolve sozinho o foco às notas sempre que outra janela o tira;
**L** nas notas liberta-o (para usar o terminal nas perguntas) e **L** outra vez prende-o.
O ficheiro `.livre` que isto cria é apagado no fim e não vai para o git.

Na defesa: Definições > Ecrãs > "Unir ecrãs" (não "Espelhar"). Os slides vão para o projetor
(arrastar a janela e F11); as notas ficam no portátil. As duas janelas têm de ser do mesmo browser.

## Requisitos e destaques

Em cada slide só um requisito está aberto (com o nome); passa-se ao seguinte à mão. Enquanto a prova
da placa não chega, a caixa mostra ⏳ e as notas dizem "à espera da placa". O ✓ aparece quando chega a prova da placa; o que se vê no TFT ou no LED não tem ✓.
Os nomes e o âmbito estão em `requisitos.json`. O que se destaca está em `guiao.json`, em `prova`:
`src` (`serie`, `mqtt`, `ble` ou `coap`), `re` (o bocado da linha a marcar) e `n` (quantas linhas
ficam marcadas). `ver` diz onde confirmar; `desde` traz as provas que chegaram em slides anteriores.
Se um texto de log do firmware mudar, a expressão tem de mudar também.

## Extras

Os dois slides depois do fecho (48 s) mostram o que não é pedido no enunciado. Vêm depois do fecho de propósito:
se o tempo apertar, saltam-se sem perder nenhum requisito. As imagens de `extras/` são fotogramas
dos vídeos de evidência, alinhados entre si. A última página mostra o `prompt.md` (tecla C copia) e não
conta para o tempo (o guião soma 535 s; o limite é 600).

## Mudar o guião

Tudo em `guiao.json`: título, requisitos, tempo, imagem (`/ev/...` = `econode/docs/evidences/`)
e ações. Tipos de ação: `reset`, `broker` (start/stop), `cfgset`, `repete` (reenvia o último `cfgset`), `ble_pre` (o portátil liga por BLE logo que o telemóvel acabe de emparelhar e desligue), e `ate` (já não é usado: nada avança sozinho), `ble_read`, `ble_write`,
`proc` (processo de fundo, a saída vai para o painel), `contagem`, `nota`. `${IP}` é o IP do
portátil e `${PSK}` a PSK (nunca aparece no ecrã). `antes` é uma espera em segundos.
