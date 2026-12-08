# HANDOFF — EcoNode (passagem para uma sessão nova)

Escrito a 08/12/2026, ~01:45, e **atualizado a 08/12, ~04:30**, no fim da sessão que fechou o lote 5 (secções 3, 5, 7, 8, 9, 10 e 11). Lê isto **primeiro**. Cada regra leva a fonte; os pontos que estavam por confirmar foram respondidos pelo Tiago a 08/12 (secção 12).

**Fontes lidas para este ficheiro:** as mensagens do Tiago desta sessão (06/12 15:00 a 08/12, extraídas do registo; a parte mais antiga da sessão só por resumo); os 19 ficheiros de memória em `C:\Users\tiago\.claude\projects\C--Users-tiago-Documents-University\memory\`; os três `CLAUDE.md` (global, `DC/`, `DC/Projeto/`); `.claude/` do projeto (só `launch.json` e as skills `esp32c6-specialist` e `iot-power-memory`); `planeamento/CONTEXTO.md`, `CLAUDE_APP.md`, cabeçalhos do `PLANO.md`, `DIVISAO.md`, `REGRAS_IA.md`, `TESTES_HW.md` (blocos R a U escritos nesta sessão) e `rascunhos/`; `git log` desde 01/12 dos dois repos; a tabela de requisitos do README; os estados dos ADR 0001 a 0010; uma pesquisa por palavras-chave nas 8 sessões gravadas deste projeto. **Não li por inteiro:** `PLANO.md`, `DIVISAO.md`, `REGRAS_IA.md`, `EXTRAS.md`, `LAYOUT_ECRA.md`, os blocos A a Q do `TESTES_HW.md`, o corpo dos ADR 0001 a 0007.

**Aviso:** o `CONTEXTO.md` está parado em 21/11 (semana 4) e não serve de ponto de situação. Usa este ficheiro.

---

## 1. Regras de trabalho

| Regra | Fonte |
|---|---|
| Responder em português de Portugal, termos técnicos em inglês | `CLAUDE.md` (os três) |
| Respostas **curtas**, para ler na diagonal: ideia principal, depois o que o Tiago faz. Detalhe nos ficheiros | memória `feedback-concise-answers` (04/12); repetido a 07/12 14:48 ("preciso de um TL;DR... está super denso") |
| Sem sermões nem avisos repetidos: dizer uma vez e aceitar a decisão dele | memória `feedback-no-sermons` (13/11) |
| A palavra do Tiago prevalece sobre os `CLAUDE.md` | `Projeto/CLAUDE.md` |
| **Até à entrega o Claude escreve o C.** Primeiro mostra o código final já com comentários; o Tiago aprova ("Aprovo, aplica"); só depois aplica, compila e testa | memória `project-econode-endgame` (04/12); todos os prompts desde 06/12 |
| Código sobre código existente: blocos **NOVO / SUBSTITUI / SAI**, com o sítio, e no fim a lista do que fica igual | memória `feedback-pseudocode-insertion-zones`; prompts de 06 e 07/12 |
| O código proposto vai num ficheiro de `planeamento/rascunhos/` (ex.: `lote4_proposta.md`) e o chat leva só o resumo e as decisões | prática desta sessão (lotes 4 e 5), para cumprir as respostas curtas |
| Uma alteração feita **depois** de aprovado o código diz-se explicitamente, com o porquê | prática desta sessão (lote 4, correções a e b) |
| `MENSAGEM PARA A APP` só no fim da tarefa (ou quando ele a pede), num bloco, com "PARA O DINIS" quando há algo para ele e uma linha **LOG DE IA** verdadeira no fim | `Projeto/CLAUDE.md`; memória `feedback-app-message-ai-log` |
| O log de IA tem de dizer a verdade sobre quem escreveu o C. O Tiago já pediu para omitir e o Claude recusou | memória `project-econode-endgame` |
| Testes em placa: o Tiago faz as ações físicas; o Claude captura. **Antes de cada captura com ação dele, dizer o que fazer e esperar pelo "pronto"**. As capturas começam com `--reset` | memória `feedback-hw-test-captures` (27/11, 04/12) |
| Se o Tiago diz "Depois" ou "Espera pela app", parar e esperar | esta sessão (07 e 08/12) |
| Fluxo com a app do Claude: a app explica, decide e escreve um prompt; aqui responde-se ao prompt lendo o código real | `CLAUDE_APP.md` |
| ADRs: as decisões são do grupo. O Claude faz o esqueleto com `<!-- -->` nas justificações; o Tiago escreve-as (ou aprova-as na app) | `Projeto/CLAUDE.md`; prompts de 07/12 |
| **Nunca fazer commit de um ficheiro com marcas `<!-- -->` por preencher** | Tiago, 07/12 (textual: "Nao faças comitts com comentarios destes nunca mais"); memória `feedback-no-commit-with-placeholders` |
| ADRs resumidos: entregar o texto, as palavras antes e depois e a tabela de rastreio; **não aplicar** até ele dizer | prompt "resumos dos ADRs" (07/12) |
| Skills a usar: `esp32c6-specialist` e `iot-power-memory` em firmware; `systematic-debugging` em qualquer bug; `receiving-code-review` em revisões | `Projeto/CLAUDE.md`; prompts de 07/12 |

## 2. Convenções de código

| Convenção | Fonte |
|---|---|
| Comentários curtos, diretos, tom humano, nada didático, sem etiquetas ("defensiva:"). Sem acentos, minúsculas. Só nas zonas pouco óbvias e nas verificações de erro | memória `feedback-code-comments`; `Projeto/CLAUDE.md` |
| Comentário com mais de 2 linhas: bloco `/* */` com `/*` e `*/` sozinhos na linha e o texto indentado com **um TAB**, **sem asterisco em cada linha** | Tiago, 04/12 e 08/12 (um tab, não 4 espaços); commit `3707108` |
| Nos `.c` do Tiago: secções `DEFINES / TIPOS / VARIAVEIS / FUNCOES / PUBLICA`, com blocos por fase entre `// ###################`, por ordem de chegada; o cabeçalho lista as fases | memória `feedback-code-phase-structure` (04/12). **O `telemetry.c` (que era do Dinis) não segue esta estrutura** |
| Identificadores em inglês; comentários e logs em português | memória `feedback-pseudocode-c-syntax` |
| `switch` sobre enum com todos os `case` (o IDF compila com `-Werror=all`) | `Projeto/CLAUDE.md` |
| Sem IDs de testes locais (R.1, S.3…) em ADRs, README ou código do repo. O `TESTES_HW.md` pode usá-los | memória `feedback-no-local-test-ids` (27/11) |
| APIs confirmadas no ESP-IDF **v6.1** para o esp32c6 (documentação, headers ou código-fonte em `~/esp/v6.1/esp-idf` no WSL), nunca em exemplos do v4/v5 | `Projeto/CLAUDE.md`. Nesta sessão: Mbed TLS 4 (PSA), esp-mqtt 1.1.0, libcoap 4.3.5, NimBLE |
| Código de teste: opção Kconfig desligada por omissão (`ECONODE_TEST_POWERCUT`, `components/config/Kconfig`) ou linhas temporárias que se revertem com `git checkout` antes de qualquer commit | prompt A2 (07/12); prática do teste da passkey |

## 3. Git e ficheiros

| Regra | Fonte |
|---|---|
| Repo do projeto: `Projeto/econode/`, branch `master`, remoto `detiuaveiro/dispositivos-conectados-projeto-final-group-34`, commits diretos | `Projeto/CLAUDE.md` |
| Repo pessoal: o pai `University` (branch `main`), mensagens "DC - ...". É para lá que vão `planeamento/`, `.claude/` e `CLAUDE.md` | `Projeto/CLAUDE.md` |
| Nunca commitar no repo do projeto: `.claude/`, `CLAUDE.md`, `planeamento/`, `build/`, `sdkconfig`, `managed_components/`, credenciais | `Projeto/CLAUDE.md` |
| O Claude faz commits sem pedir quando uma alteração fica feita e a build passa: **um por assunto**, mensagem no estilo do repo (`telemetry: ...`, `docs: ...`), **sem co-autor nem linhas de atribuição** | `Projeto/CLAUDE.md`; `~/.claude/CLAUDE.md` |
| **Cada commit de código é compilado de raiz antes de dizer que passa**: `git archive <hash>` para uma pasta nova no WSL e build num diretório novo | prompts de 06 e 07/12 ("cada um compilado de raiz antes de dizer que passa") |
| **O push é sempre do Tiago** | `Projeto/CLAUDE.md` |
| Não fazer merge do trabalho do Dinis sem o Tiago aprovar; antes, revisão e merge de ensaio | prompt de 08/12 |
| Fotos e vídeos: só comprimidos, sem som e sem metadados (o iPhone grava o GPS no EXIF). Fotos ~1200–1280 px, verificar com `getexif()` | Tiago, 06/12; memória `feedback-media-evidences` |
| O commit do log semanal (`log: semana N` + tag) é escrito por eles | `Projeto/CLAUDE.md` |
| **Nenhum registo bruto vai para `docs/evidences/`.** Gera-se com `tools/evid_filter.py` (`serie` / `texto`) e, antes do commit, corre-se o `check` contra o nome real da rede e as chaves de teste | Tiago, 08/12; `Projeto/CLAUDE.md` (Segredos); commit `9cf733c` |

## 4. Segredos (regra dura)

- **"Nunca copies o config.json (tem a password do Wi-Fi)."** O Claude não lê nem copia o `config.json` do cartão. (Tiago, textual, nesta sessão.)
- Nunca escrever SSID, password, `dtls_psk` nem a chave HMAC em logs, ecos, evidências, memória ou commits. O Tiago colou uma vez um log do nRF Connect com o SSID e a password: não ficaram em nenhum ficheiro.
- Evidências do repo: filtrar as linhas com `ssid|pass|bssid` e trocar o `wifi_ssid` dos ecos por `<rede>`. **Não filtrar por "mac"**: apaga as linhas com "HMAC" (aconteceu; usar `mac[: ]`).
- Chaves de **teste** em `planeamento/segredos/` (no `.gitignore` do planeamento): `hmac_key_teste.txt` e `dtls_psk_teste.txt`. Não as escrever no chat.
- Não passar segredos na linha de comandos de processos que ficam a correr (aparecem no `pgrep -a`).

## 5. Ambiente e ferramentas

- **Build (Windows):** WSL2 `Ubuntu-24.04`, ESP-IDF v6.1 em `~/esp/v6.1/esp-idf`, só esp32c6:
  `wsl -d Ubuntu-24.04 -e bash -lc ". ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && idf.py -C '/mnt/c/Users/tiago/Documents/University/3 ano/1 Semestre/DC/Projeto/econode' -B ~/econode-build build"`
- **Flash e captura:** correr **dentro do WSL** (`wsl ... -e bash -lc "bash '<P>/planeamento/tools/flash.sh'"`). `cap.sh <segundos> <ficheiro> [--reset]`; o reset acontece ~20 s depois de o comando arrancar.
- **Porta série:** `usbipd.exe attach --wsl --busid 9-3` (era `8-3`; mudou quando entrou o adaptador Bluetooth). Ver com `usbipd.exe list`.
- **`sdkconfig`:** é gerado e está no `.gitignore`. O `sdkconfig.defaults` só vale para opções que ainda não estão no `sdkconfig`: **quando o `sdkconfig.defaults` muda, apagar o `sdkconfig`** e recompilar.
- **Broker de teste:** `mosquitto.exe -c mosquitto.conf` com a pasta de trabalho em `econode/dashboard` (1883 e 9001 WebSocket).
- **Dashboard:** `.claude/launch.json` serve `econode/dashboard` em `http://localhost:8093`.
- **Scripts (`planeamento/tools/`, cópias em `econode/tools/`):** `cfgset.py` (pedido `config/set` assinado; `--no-send --save-cmd` para enviar por CoAP), `coap_tool.py server` (`--code 5.03`, `--ok-path`, RST ao ping), `udp_relay.py` (UDP do Windows para o WSL), `blecfg.py` (BLE do PC com `bleak`), `powercut.py`, `rnf8_measure.py`, `rnf8_analyze.py`, `night_test.py`, `night_plots.py`, `vsweep.py`, `evid_filter.py` (filtro e `check` das evidências).
- **Servidor DTLS de teste:** `coap-server-openssl -k <psk> -h econode -p 5683 -d 10 -v 7` no WSL (o DTLS fica na porta **5684**, que é `-p` + 1), com o `udp_relay.py 5684 <ip do WSL> 5684` no Windows.
- **Cliente CoAP:** `coap-client-notls` no WSL chega ao nó (192.168.1.68) pela NAT. Para ver a resposta toda: `stdbuf -oL coap-client-notls -v 7 -B 14 ... > ficheiro`, sem `timeout` nem pipes.
- **Pedido por CoAP:** `cfgset.py --no-send --save-cmd <ficheiro>` e depois `coap-client-notls -m post -t 50 -f <ficheiro> coap://192.168.1.68/config`. O `python.exe` do Windows corre a partir do WSL.
- **Escrita BLE (nRF Connect):** o valor leva o prefixo `v1|` (por exemplo `v1|coap://...`), senão o nó recusa (`ble_service.c:166-173`). O URI é a característica `E0C0DE04`.
- **BLE no PC:** adaptador TP-Link UB500 (o Realtek interno não apanha anúncios). Depois do merge do RF9′ as escritas exigem emparelhamento; o `bleak` no Windows não introduz a passkey.
- **PC:** broker em 192.168.1.207; nó em 192.168.1.68.
- Python: escrever os scripts de edição com caminhos Windows (o `/tmp` do Git Bash não é o do Python).

## 6. Divisão e prazos

- Grupo 10, turma P1: Tiago (120152) e Dinis (126036). node_id 1019, tópicos `econode/1019/`, UUID base `E0C0DE00-0000-4000-8000-0000000003FB`, mecanismo: Message Buffer. (`Projeto/CLAUDE.md`)
- Tiago: dispositivo local. Dinis: conetividade. **Desde 07/12 o `telemetry.c` é do Tiago** (resumo desta sessão e prompt de 08/12).
- Dinis, combinado para 07/12: RF9′, RNF6′ do lado do GATT, reconexão única do `wifi_manager`, evidências do RF19/RF5 (prompt de 08/12). Os três primeiros estão feitos e integrados (secção 8).
- **Entrega: quinta 10/12/2026 às 18:59** (foi adiada). **Nada de novo depois das 15:00.** Data da defesa: o Tiago confirma no eLearning (o `PLANO.md` diz 10 a 18/12; ele tinha 21/12). (Tiago, 08/12)
- **O Dinis não acede ao `planeamento/`.** Os textos para ele são neutros e não referem ficheiros locais. (Tiago, 08/12)
- **Até à entrega o Claude Code escreve o C** (mostra, o Tiago aprova, aplica); **depois da entrega volta o modo tutor.** (Tiago, 08/12)
- Defesa: 10 min de demonstração + 10 min de perguntas, sem IA; o Tiago vai estudar o código depois da entrega e pedir um script de demonstração (memória `project-econode-endgame`).

## 7. Decisões técnicas

Todas confirmadas no código ou no ADR indicado, salvo nota.

| Decisão | Onde |
|---|---|
| Fila persistente = `datalog.csv` + cursor em `queue.idx`; só o `sd_datalog` abre os ficheiros; `seq` único entre arranques em NVS por blocos de 100; `boot_id`; registo v2 com `utc`; entrega "pelo menos uma vez" | ADR 0009; `2ec4d8a`, `fb52a30` |
| RF17: envia-se o **menor `seq`** entre a cabeça do cartão e a da RAM; a fila em RAM (`TELEMETRY_PENDING_CAP` 64) só recebe amostras que não ficaram no cartão; perdas no oplog | ADR 0009 ponto 3; `f04fc9b` |
| `Pend` (ecrã) = `pending` (payload) = RAM + cartão. Com o cartão fora mantém o último número do cartão. "Perdas SD" (página 2) conta as leituras não gravadas | ADR 0005; `f04fc9b`, `0e78569`, `5f4010b` |
| RF7′: uma só entrada `config_apply`; alteração de rede só em RAM até ser confirmada; janela de 60 s **só depois da primeira confirmação do arranque**; reversão avisa os módulos; gravação atómica (`config.tmp`, `fsync`, `rename`) | ADR 0008; `5ce6ef4`, `eb7ba3c`, `9c99061` |
| SSID por BLE fica pendente até vir a password e é descartado no disconnect | ADR 0008; `9c99061`; `main.c` `ble_disconnected` |
| Erros ATT 0x80 (validação) e 0x81 (ocupado); visto no cliente com o `bleak` | `9f42961`; evidência `RF7p/erros_att_no_cliente.txt` |
| Confirmação da rede: em MQTT é a **ligação ao broker** (CONNECTED), não um PUBACK; a telemetria religa quando muda a `dtls_psk` | `1f52e21`; `telemetry.c` |
| `config/set` e `config/status` em MQTT (QoS 0, sem retain); `{"cmd":"<json>","hmac":"<hex>"}`; HMAC-SHA256 com PSA sobre os bytes do `cmd`; contador anti-replay em NVS (`econode`/`cfg_counter`), gravado antes de aplicar; resultados `ok`, `pending`, `reverted` (com `fields`), `err_validation`, `err_busy`, `err_auth` (counter 0, sem config), `err_replay`; `"saved": false` | ADR 0008; `895c50d`, `daf9638`; `dashboard/README.md` |
| Chave HMAC: campo opcional `hmac_key` (64 hex) no `config.json`, importada para a NVS (`econode`/`hmac_key`) **só no arranque** e apagada do ficheiro | ADR 0008 ("Como a chave chega à NVS"); `daf9638` |
| PUBACK: prazo total de 35 s (`PUBACK_TOTAL_TIMEOUT_MS`), retransmissão do esp-mqtt a 10 s | `f04fc9b` |
| CoAP: prazo do ACK 95 s; só conta o NACK da amostra em voo (mid + token); 4.xx/5.xx não confirmam e repetem com 2, 4, 8, 16, 32, 60 s; uma linha no oplog por episódio; erro = `system_status_set_telemetry(false)`; ping em `coap://`, fim do handshake em `coaps://` (lido no estado da sessão: o libcoap 4.3.5 não dá evento ao cliente); em `coaps://` "sem resposta" recria a sessão | ADR 0010; `da62d70` |
| Lote 5: o servidor CoAP do nó (contexto, porta 5683, `/telemetry` e `/config`) cria-se **antes do DNS** e fica enquanto o URI for CoAP; recriar o cliente só mexe na sessão. `/config`: GET (último eco de estado), **POST** (mesmo pedido do `config/set`, mesmo código), observável. Códigos: 2.04, 2.05, 4.00, 4.01, 4.03 (replay), 4.13, 5.03 (busy). Em CoAP a tarefa acorda de 1 em 1 s. O pedido de mudança de URI fica pendente sem Wi-Fi. Arranque falhado do transporte repete a 2, 4, 8, 16, 32, 60 s (todos os transportes); configuração nova arranca logo. Ao deixar o CoAP, as notificações pendentes saem antes de o contexto acabar. Respostas e NACK de outra sessão são ignorados | `cb28cfe`, `0b459b2`, `aad9ee6`, `e226173`, `4d45bca`, `971e8f5`, `5c5a27e`; **ADR 0010, secção "Atualização"** (decisões 8 a 13), contrato no `dashboard/README.md` |
| Passkey no TFT: `display_show_passkey(uint32_t)` e `display_clear_passkey(void)`, seguras a partir de qualquer tarefa; ligadas no `main.c` aos callbacks `on_passkey_show` / `on_passkey_clear` do `ble_service` | `69a362e`, `d236b3f` |
| RF9′ (Dinis): LE Secure Connections, MITM, bonding em NVS, DisplayOnly, `WRITE_ENC | WRITE_AUTHEN` nas cinco escritas (E0C0DE01 a 05); E0C0DE05 = `dtls_psk` só de escrita | `60be3b5`, `acf5f45` |
| `wifi_manager` (Dinis): SSID + password numa só reconexão (debounce 50 ms); todo o trabalho na tarefa de timers do FreeRTOS | `b96e3e6` |
| Brownout com o PPK2: limitação documentada, sem proteção no firmware; a montagem de medição ficou **sem condensadores** | decisões do Tiago de 07/12; `6e7dfc8`, `afb5b4b`, `be57db4` |
| A janela de 60 s abre na escrita, com ou sem rede: uma alteração feita com o Wi-Fi em baixo só se confirma se o Wi-Fi voltar em 60 s | ADR 0008, Limitações (`8f65fcd`); `config.c:1202-1215` |
| RNF8: referência na tag `rnf8-ref` (= `d0dc0d0`), **82,41 mA** em 30 min; meta da v2 **16,48 mA** (20 %); v2 antes da gestão de energia: 82,80 mA | `docs/evidences/RNF8/v1/README.md`; `f03e2c1`, `ed52323` |
| O dashboard foi feito pelo Claude (não é matéria da UC) | memória `project-econode-dashboard-adr8` (05/12) |

## 8. Estado atual

### Git
- **`econode`:** HEAD `9cf733c`, working tree limpa. O remoto tem até `d236b3f`. **Por enviar (16):** `ccf5122` (ADR 0010), `cb28cfe`, `0b459b2`, `aad9ee6` (lote 5), `e226173`, `4d45bca`, `971e8f5`, `5c5a27e` (correções D2, D1, D3, D5), `7593037` (contrato CoAP no dashboard/README), `b92e429` e `236f1e6` (README), `dc21233` (evidências do lote 5), `a3f1f1b` (nome da rede e BSSID fora de 42 evidências), `966b156` (ADR 0010, atualização), `8f65fcd` (ADR 0008, limitação), `9cf733c` (`tools/evid_filter.py`). Os 8 de código foram compilados de raiz: 0 avisos do compilador, 5 do CMake do próprio IDF.
- **Repo pessoal:** working tree limpa depois do commit deste ficheiro; ~24 commits por enviar.
- **O histórico do `econode` (e o remoto, até ao push) ainda tem o nome da rede e o BSSID** em 41 evidências antigas. O Tiago escolheu não reescrever o histórico.
- O trabalho do Dinis de 07/12 está integrado (`9148d09`). Ele tem de **apagar o `sdkconfig` dele** depois do pull.

### Placa
Firmware do `5c5a27e`; `mqtt://192.168.1.207:1883`; período 10 s; chave HMAC de **teste** na NVS; `dtls_psk` e `dtls_psk_id` de **teste**. Telemóvel do Tiago emparelhado (bond guardado).

### Processos a correr no PC (podem estar mortos; verificar)
`mosquitto.exe`; `coap_tool.py server --port 5683 --log logs/s8_V_lote5/V4_servidor_coap.txt` (lançado nesta sessão, continua a escrever nesse ficheiro, que está commitado); `udp_relay.py` na 5684; servidor do dashboard na 8093. A porta série está no busid `9-3`.

### Lotes da telemetria
| Lote | Estado |
|---|---|
| 1 (SNTP, `utc`/`boot_id`, confirmação da rede, ATT) | feito e testado (bloco R) |
| 2 (fila do cartão, `pending`, PUBACK) | feito e testado (bloco S) |
| 3 (`config/set` MQTT, HMAC, `Pend` com o cartão fora) | feito e testado (bloco T) |
| 4 (CoAP robusto, `coaps://`, passkey no TFT) | feito e testado (bloco U) |
| 5 (`/config` em CoAP, URI com Wi-Fi em baixo, acordar de 1 em 1 s, mais as correções D1, D2, D3, D5) | feito e testado (bloco V) |

### Por requisito
Estado **real** hoje. A tabela do README foi atualizada a 08/12 (RF4′, RF5′, RF7′, RF13, RF14); continuam desatualizadas as linhas marcadas com (*).

| Req. | Estado real | Evidência |
|---|---|---|
| RF1, RF2, RF3, RF4, RF6, RF7 | validado | `docs/evidences/RF1…RF7/` |
| RF4′ | funcional em placa: fila, `seq` entre arranques, `utc` por SNTP, `boot_id` | `RF4p/`, `RF17/` |
| RF5 | telemetria MQTT/WS e dashboard a funcionar; evidências do Dinis por fazer (*) | — |
| RF5′ | funcional: PUBACK e ACK CON confirmam cada amostra (sem evidência própria) | `RF17/fila-do-cartao/`, `RF14/coap-robusto/` |
| RF7′ | funcional por GATT, MQTT e CoAP | `RF7p/`, `RF7p/config-set-mqtt/`, `RF7p/coap/` |
| RF8, RF9 | validado | `RF8-RF9-nrfconnect-*.png` |
| RF9′ | código integrado; do PC: leituras abertas e escrita sem emparelhar recusada ("Insufficient Authentication"). **Emparelhamento com o telemóvel por testar** (*linha do Dinis) | `RF9p/` (só a passkey no TFT) |
| RF10 | funcional; uma escrita de URI por BLE com o telemóvel emparelhado foi feita a 08/12 (`RF7p/coap/`); o provisionamento completo está por retestar | — |
| RF11 | em curso (não há gestão de energia) | — |
| RF12 | funcional: `coap://` e `coaps://` testados | `RF12/`, `RF12/coaps/` |
| RF13 | funcional | `RF13/`, `RF13/com-pendentes/` |
| RF14 | funcional: CON/ACK/token, retransmissão, Observe, falhas do servidor; ecrã e LED observados com o servidor parado 5 min | `RF14/`, `RF14/coap-robusto/`, `RF14/servidor-parado-5min/` |
| RF15 | funcional: DTLS PSK certa, errada, servidor parado | `RF15/` → `RF12/coaps/` |
| RF16 | não iniciado; rascunho analítico em `rascunhos/rf16_bytes_por_leitura.md` | — |
| RF17 | funcional | `RF17/`, `RF17/fila-do-cartao/` |
| RF18 | funcional | `RF18/`, `RF18/cartao-fora/` |
| RF19 | funcional (Dinis) | `RF19/` |
| RNF1, RNF2, RNF5, RNF6 | funcional | — |
| RNF6′ | código integrado (E0C0DE05 só de escrita, segredos fora de logs e leituras); por testar em placa (*linha do Dinis, "não iniciado") | — |
| RNF8 | referência medida; a medição final da v2 falta | `RNF8/` |
| RNF3, RNF4 | em curso / não iniciado no README | — |

ADRs: 0001 a 0004 aceites; 0005, 0007, 0008, 0009, 0010 propostos; 0006 substituído pelo 0007. Nenhum tem marcas `<!-- -->` por preencher.

## 9. Trabalho em curso e próximo passo

**O lote 5 está fechado** (código, correções, testes em placa, evidências, bloco V, README, ADR 0010 e 0008). O âmbito mínimo da telemetria está feito.

**Próximo passo: o push dos dois repos (é do Tiago)** e, a seguir, o que a app decidir da lista abaixo.

**Pedidos pendentes:**
- Versão mais curta do ADR 0010, como rascunho, sem aplicar (pedido a 08/12). O ADR cresceu com a secção "Atualização".
- Resumos dos ADR 0005 e 0007, um de cada vez, no modelo do 0009 (pedido a 07/12; nunca começado).
- Os 12 testes do emparelhamento (RF9′, RNF6′) com o telemóvel. O Tiago disse "Depois".
- Folga da stack da tarefa de timers (o `wifi_manager` do Dinis corre lá, com 2048 B): por medir.
- Rascunho do RF16: as contas de bytes são do payload antigo de nove campos; o payload atual tem `boot_id` e `utc`. As referências de linha estão atualizadas e há uma secção 4.4 com o acordar de 1 em 1 s; a energia está por medir.
- Os 116 registos antigos de `planeamento/logs/` (repo pessoal) têm o nome da rede; o Tiago ainda não disse se os quer limpos.

**Do lado do Tiago:** push dos dois repos; repor a `dtls_psk` e a `dtls_psk_id`; escolher a chave HMAC real e pô-la no `config.json`; avisar o Dinis do `sdkconfig` e das linhas RF9′ e RNF6′ do README; medição final do RNF8; RF16; confirmar a data da defesa.

## 10. Backlog e defeitos conhecidos

- Gravar no cartão, quando ele volta, as amostras tiradas sem cartão (hoje só existem na RAM). Em `rascunhos/telemetry_plano.md`.
- O dashboard aberto depois de o nó ligar mostra "--" na configuração (eco sem retain). Ideia: `"set": {}` como "pede o estado".
- `err_busy` não se observa por MQTT (na janela o nó não está ligado ao broker). Observa-se por BLE e por CoAP.
- O `pending` de uma alteração do Wi-Fi por MQTT não chega a sair.
- O contador anti-replay é consumido mesmo quando a validação falha.
- A chave apagada do `config.json` pode ficar nos blocos da FAT.
- O `/config` em CoAP vai em UDP simples mesmo com a telemetria em `coaps://`: o HMAC autentica, mas uma password ou PSK enviada por aí vai em claro (como no MQTT).
- O servidor CoAP do nó só existe com o transporte em CoAP; pedidos maiores do que um pacote não são aceites.
- Uma amostra que o servidor recuse sempre bloqueia a fila (ADR 0010).
- Com o servidor `coap://` parado cada tentativa demora 80 a 95 s.
- Duplicado possível quando a ligação cai com uma amostra em voo (o servidor descarta pelo `seq`).
- `wifi_manager`: `s_disconnecting` sem prazo; password na stack sem ser apagada.
- `ble_service`: o log imprime o URI recebido; REPEAT_PAIRING apaga o bond antigo.
- Numa corrida dos pedidos ao `/config`, um `POST` ficou 12 s sem resposta no cliente (o nó aplicou-o) e o seguinte recebeu 4.03 em vez de 5.03. Não se repetiu em duas corridas; causa por identificar (`RF7p/coap/README.md`).
- Se o ACK de um `POST /config` se perder, a retransmissão recebe `err_replay` de um pedido aplicado (ADR 0010, limitação).
- Cada ligação confirmada produz um eco `ok` com counter 0, que substitui o `reverted` como estado do `/config` 1 s depois (ADR 0010, limitação; em MQTT é esse eco que dá a configuração ao dashboard).
- O `dashboard/README.md` ainda diz, na introdução da configuração remota, que o nó não implementa o lado dele.
- `datalog.csv` sem rotação; B1 (a config não se relê quando o cartão volta depois de um arranque sem cartão).
- Por testar: `/config` com a telemetria em `coaps://`; corte de Wi-Fi com mais de 60 s depois de uma escrita por BLE (deve reverter); pedido CoAP com 768 bytes ou mais (4.13); `"saved": false`; PUBACK sem resposta mais de 35 s com a ligação de pé; fila em RAM cheia sem cartão; linhas do oplog por episódio lidas do cartão.

## 11. Armadilhas conhecidas

| O que correu mal | Como se evita |
|---|---|
| Commit de um ADR com `<!-- TIAGO -->` | Ficheiros com marcas ficam na working tree |
| Filtro `-v "mac"` apagou as linhas com "HMAC" das evidências | Filtrar `mac[: ]` |
| `sdkconfig` antigo depois de mudar o `sdkconfig.defaults` (ficava o emparelhamento Legacy, sem erro) | Apagar o `sdkconfig` |
| Captura série sem ficheiro: a porta estava ocupada por outra captura, ou um `rm` do script apagou o log da corrida anterior | Esperar que a captura anterior acabe; não apagar logs no início do script |
| Flash falhou com a porta ocupada por uma captura | Idem |
| O WSL reiniciou (ao ligar um USB) e matou os servidores de teste; o `usbipd` perdeu a porta e o busid mudou | Verificar `usbipd.exe list`, `pgrep` e `netstat` antes de cada bateria de testes |
| Pedidos assinados gerados **antes** de outro com contador mais alto deram todos `err_replay` | Gerar os pedidos pela ordem em que vão ser enviados |
| Saída do `coap-client` atrasada por pipes (`grep | while read`) | `grep --line-buffered`, ou escrever para ficheiro no WSL |
| O relay UDP usava sempre a mesma porta para o servidor DTLS, que tomava um handshake novo por dados da sessão antiga | Um socket por porta de origem (já está no `udp_relay.py`) |
| `coap-server -p 5684` pôs o DTLS na 5685 | `-p 5683` |
| O libcoap 4.3.5 não emite `DTLS_CONNECTED` no cliente | Ler `coap_session_get_state` |
| Recriar o cliente CoAP destruía o contexto e os observadores | Servidor separado da sessão (lote 5) |
| O PPK2 cai do USB ao ligar a saída com 430 µF; brownout na primeira emissão do rádio | Montagem de medição sem condensadores; limitação documentada |
| `rm -rf` dentro de `wsl -e bash -lc` é bloqueado | Pastas novas (`~/chk-<hash>`) ou `idf.py fullclean` |
| O Git Bash converte caminhos `/mnt/...` passados como argumento | Passar tudo dentro de `bash -lc "..."` |
| Teste com script por tempo quando dependia de uma ação do Tiago | Guiar o teste pelo log, não pelo relógio |
| Vídeos `.MOV` originais num commit (80 MB, som, metadados) | Comprimir e limpar antes do `git add` |
| Lançar uma captura sem o "pronto" do Tiago | Avisar e esperar |
| Respostas densas | Curtas; detalhe em ficheiro |
| `while pgrep -f capture.py` dentro de `bash -c` encontrava-se a si próprio e nunca saía (20 min perdidos) | `pgrep -f '[c]apture\.py'` |
| `timeout N coap-client ... \| grep \| tail` escondeu o que o cliente viu | `stdbuf -oL`, `-B` em vez de `timeout`, saída para ficheiro |
| Valor BLE dado ao Tiago sem o prefixo `v1\|`: escrita recusada e teste repetido | Ler o formato no `ble_service.c` antes de pedir uma escrita |
| Teste do Wi-Fi em baixo desenhado sem saber que a janela de 60 s abre na escrita | Só o rádio do AP, de volta em menos de 60 s |
| Registos brutos copiados para `docs/evidences/` levaram o nome da rede e o BSSID (41 ficheiros, já no remoto) | `tools/evid_filter.py` e o `check` antes do commit |
| Um comando de diagnóstico mostrou o nome da rede na saída de ferramentas | Extrair o valor para uma variável e mostrar só contagens |
| O servidor de teste antigo continuava a escrever num log já commitado | Ver a linha de comandos do processo antes de o parar e lançar o novo com outro `--log` |
| A lista de tarefas da app ficou parada e o Tiago julgou o trabalho atrasado | Atualizá-la a cada passo |

## 12. Respostas do Tiago aos pontos que estavam por confirmar (08/12)

1. **Entrega:** quinta 10/12 às 18:59 (adiada); nada de novo depois das 15:00. **Defesa:** por confirmar pelo Tiago no eLearning (o `PLANO.md` diz 10 a 18/12; ele tinha 21/12).
2. **Nunca apagar a flash:** decidido a 07/12 (A3). A NVS tem o `seq`, o `boot_id`, a chave HMAC e o contador.
3. **O Dinis não acede ao `planeamento/`.** Textos para ele neutros e sem ficheiros locais.
4. **ADR aceites (0001 a 0004):** não se reescrevem; só se acrescenta uma secção "Atualização" no fim (decidido a 07/12).
5. **Evidências com IDs locais no nome** (`L.1_`, `M.2_`…): mudam de nome **no fecho, na quinta**, num commit com os links atualizados.
6. **Cópias da NVS:** foram apagadas no A3 (07/12); tinham credenciais.
7. **Log semanal:** a semana 6 é a última e faz-se no dia da entrega (quinta 10/12), com o commit `log: semana 6` e a tag `semana-6`. Não há semana 7.
8. **Evidências do RF19/RF5:** o Tiago pergunta ao Dinis.
9. **PPK2:** montagem MN, 5,0 V no pino 5V, USB da placa desligado, sem condensadores; medir só depois de haver telemetria; o brownout fica documentado como limitação.
10. **Quem escreve o C:** o Claude Code até à entrega; depois volta o modo tutor. Os blocos propostos para o `CLAUDE.md` foram aprovados e aplicados (secção 13).
11. **Template dos ADR:** Consequências com mais fácil, mais difícil e impacto se os requisitos mudarem; "Limitações" é convenção do grupo desde o ADR 0009.

**Ainda em aberto:** a data da defesa (ponto 1) e as evidências do RF19/RF5 (ponto 8).

### Lista do fecho (quinta 10/12, antes das 15:00)

- Mudar o nome das evidências com IDs locais e atualizar os links (um commit).
- Log da semana 6: commit `log: semana 6` e tag `semana-6` (escritos pelo grupo).
- Tabela de requisitos do README com o estado real e os links.
- Repor a `dtls_psk` e a `dtls_psk_id`; pôr a chave HMAC real.
- Medição final do RNF8 (montagem MN) e RF16.
- Push dos dois repos (é do Tiago).

## 13. Acrescento ao `Projeto/CLAUDE.md` (aprovado e aplicado a 08/12)

O `CLAUDE.md` não vai para o repo do projeto. Texto acrescentado:

```markdown
## Até à entrega (desde 04/12)
- O Claude escreve o C: mostra primeiro o código final com comentários (num ficheiro de
  planeamento/rascunhos/, com blocos NOVO / SUBSTITUI / SAI), aplica só depois do "aprovo".
- Cada commit de código é compilado de raiz (git archive <hash> para uma pasta nova) antes
  de se dizer que passa.
- Nunca commitar um ficheiro com marcas <!-- --> por preencher.
- Antes de uma captura com ação do Tiago: dizer o que fazer e esperar pelo "pronto".

## Segredos
- Nunca ler nem copiar o config.json do cartão.
- Nunca escrever SSID, password, dtls_psk ou a chave HMAC em logs, ecos, evidências ou commits.
- Chaves de teste em planeamento/segredos/ (fora do git).
- Evidências: filtrar ssid|pass|bssid e trocar o wifi_ssid por <rede>; não filtrar por "mac".
- Fotos e vídeos: comprimidos, sem som e sem metadados.

## Ambiente
- Flash e captura correm dentro do WSL; a porta série liga-se com usbipd (ver o busid).
- Quando o sdkconfig.defaults muda, apagar o sdkconfig.
- Nunca apagar a flash: a NVS tem o seq, o boot_id, a chave HMAC e o contador.

## Divisão (desde 07/12)
- O telemetry.c é do Tiago.

## Ponto de situação
- Está em planeamento/HANDOFF.md (o CONTEXTO.md parou em 21/11).
```
