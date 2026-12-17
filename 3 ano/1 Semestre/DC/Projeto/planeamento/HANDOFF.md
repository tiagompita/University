# HANDOFF — EcoNode (passagem para uma sessão nova)

Secções H, I, J e L atualizadas a **09/12/2026, 05:50** (noite autónoma); o resto foi escrito a **08/12/2026, 19:15**, no fim da sessão que começou a 08/12 às ~02:10. **Lê isto primeiro**, antes de fazer qualquer coisa. Substitui a versão das 04:30.

Cada regra leva a fonte e a data. Frases entre aspas são do Tiago, à letra. "INFERIDO" quer dizer que é dedução do Claude e não palavra dele.

**Cobertura:** ver a secção M. O `CONTEXTO.md` parou em 21/11 e não serve de ponto de situação.

---

## A. Comunicação

| Regra | Fonte | Data |
|---|---|---|
| Português de Portugal, termos técnicos em inglês | os três `CLAUDE.md` | — |
| Respostas **curtas**, para ler na diagonal: ideia principal, depois o que ele tem de fazer. O detalhe vai para ficheiros | memória `feedback-concise-answers`; "preciso de um TL;DR... está super denso" | 04/12, 07/12 |
| Quando a resposta sai longa ele não a lê: "Nao li a tua mensagem toda. Está muito longa. TL;DR pfv". Numa decisão urgente: 3 a 5 linhas e as opções com uma letra (A/B) | Tiago | 08/12 17:26 |
| Sem sermões nem avisos repetidos: dizer uma vez e aceitar a decisão dele. "o projeto é meu, não preciso que me estejas a dar aulas de moral" | memória `feedback-no-sermons` | 13/11 |
| Sem perguntas didáticas nem método socrático: explicar e dar a informação | `Projeto/CLAUDE.md`; memória `feedback-econode-workflow` | 06/11 |
| Um tópico de cada vez; não antecipar os seguintes | `Projeto/CLAUDE.md` | — |
| Ser crítico: apontar erros e pontos fracos, contrariar quando é preciso; verificar antes de afirmar | `~/.claude/CLAUDE.md` | — |
| Dizer os próprios erros sem rodeios (o que falhou, quanto tempo custou) | INFERIDO: nunca reclamou quando foi feito assim; reclamou de respostas longas, não de admissões | 08/12 |
| A `MENSAGEM PARA A APP` pode ser longa (é para a app ler); o texto do chat para ele é que tem de ser curto | INFERIDO da prática: as mensagens longas para a app nunca foram contestadas | 08/12 |
| Se ele diz "Depois" ou "Espera pela app", parar e esperar | sessão de 07 e 08/12 | 07/12 |

## B. Forma de trabalhar

| Regra | Fonte | Data |
|---|---|---|
| A palavra do Tiago prevalece sobre os `CLAUDE.md` | `Projeto/CLAUDE.md` | — |
| **Fluxo com a app do Claude:** a app explica, decide e escreve um prompt; ele cola-o aqui; aqui executa-se lendo o código real. As decisões tomam-se na app, não aqui | `planeamento/CLAUDE_APP.md`; `Projeto/CLAUDE.md` | — |
| Um prompt colado é a tarefa. Faz-se **pela ordem das partes**. "Se alguma já estiver feita, diz-me só o hash do commit e passa à seguinte" | prompt da app | 08/12 |
| Quando o prompt diz "SÓ ANÁLISE: não alteres nada nem faças commits", é só leitura, mesmo que se encontrem defeitos | prompts da app | 08/12 |
| Quando o prompt diz "No fim, só: ...", a resposta final é só isso | prompt da app ("No fim, só: os hashes e '0 incoerências...'") | 08/12 |
| **Até à entrega o Claude escreve o C.** Primeiro o código final com comentários num ficheiro de `planeamento/rascunhos/` (blocos NOVO / SUBSTITUI / SAI e a lista do que fica igual); só aplica depois do "aprovo" / "Aprovo, aplica" | `Projeto/CLAUDE.md`; memória `project-econode-endgame` | 04/12 |
| Uma alteração feita **depois** de aprovado o rascunho diz-se explicitamente, com o porquê | prática dos lotes 4 e 5 | 07/12 |
| **Depois da entrega volta o modo tutor** (só pseudocódigo, sintaxe C real, zonas de inserção, esperar pelo ok da implementação) | `Projeto/CLAUDE.md`; memórias `feedback-pseudocode-*`, `feedback-wait-implementation-ok` | 08/12 |
| `MENSAGEM PARA A APP` só no fim da tarefa (ou quando ele a pede), num bloco, com "PARA O DINIS" quando há algo para ele e a linha `LOG DE IA` no fim | `Projeto/CLAUDE.md`; memória `feedback-app-message-ai-log` | 04/12 |
| O log de IA diz a verdade sobre quem escreveu o quê. Ele já pediu para omitir e o Claude recusou | memória `project-econode-endgame` | 04/12 |
| Textos "PARA O DINIS": neutros, sem ficheiros locais. **O Dinis não acede ao `planeamento/`** | Tiago | 08/12 |
| **Testes em placa:** antes de cada captura com ação dele, dizer o que fazer e esperar pelo "pronto". Um "repete" não é um "pronto". As capturas série começam com `--reset` (é o sinal de partida que ele vê) | `Projeto/CLAUDE.md`; memória `feedback-hw-test-captures` | 27/11, 04/12 |
| **Ele nem sempre está ao pé da placa.** Preparar tudo para testar de uma vez, agrupar as ações físicas em poucos momentos e dizer exatamente quando é preciso. "O que é que tu já podes implementar, deixar já implementado para depois testar tudo de uma vez?" | Tiago | 08/12 16:15 |
| **Testes curtos sempre que chegam:** "correr um teste que não demora muito tempo, buscar os valores que são pretendidos e terminar o teste" | Tiago | 08/12 16:02 |
| Confirmar no código o formato de qualquer coisa antes de lhe pedir uma ação (valor BLE, pino, comando) | INFERIDO do erro do prefixo `v1\|` | 08/12 |
| Subagentes para trabalho grande e independente (ler muitos ficheiros, auditorias); edições pequenas faz-se direto. Verificar os achados principais antes de os relatar | `~/.claude/CLAUDE.md`; prática de 08/12 | 08/12 |
| Skills a usar: `esp32c6-specialist` e `iot-power-memory` ao mexer em firmware; `systematic-debugging` em qualquer bug | `Projeto/CLAUDE.md` | — |
| Decisões de segurança do PC (antivírus, instalar pacotes) são dele: pedir, não fazer | pedido do `pip install ppk2-api` ("Sim, instala"); antivírus | 08/12 |

### O que é de quem

| | Dono | Fonte |
|---|---|---|
| `config`, `sd_card`, `sd_datalog`, `sd_oplog`, `sensor`, `sample_bus`, `display`, `led`, `system_status`, dashboard, ADR, README | Tiago | `Projeto/CLAUDE.md` |
| `telemetry.c` e `remote_config.c` | Tiago, **desde 07/12** | `Projeto/CLAUDE.md` |
| `ble_service`, `wifi_manager`; linhas RF8, RF9, RF9′, RF10, RF19, RNF6′, RF11, RNF8 do README | Dinis | `Projeto/CLAUDE.md`; prompts de 08/12 |
| Mexer no código do Dinis | só com aprovação expressa do Tiago, o mínimo de linhas, e listado na mensagem "PARA O DINIS" | prompt da parte C ("O wifi_manager é do Dinis: lista exatamente o que mexes lá"), 08/12 |
| Linhas RF9′, RF19 e RNF6′ do README | **não se mexem** | prompts de 08/12 |

## C. Código e comentários

| Convenção | Fonte | Data |
|---|---|---|
| Comentários curtos, diretos, tom humano, nada didático, sem etiquetas ("defensiva:"). Sem acentos, minúsculas. Só nas zonas pouco óbvias e nas verificações de erro | memória `feedback-code-comments` | 13/11 |
| Comentário com mais de 2 linhas: bloco `/* */`, com `/*` e `*/` sozinhos na linha, o texto indentado com **um TAB**, sem asterisco em cada linha | Tiago | 04/12, 08/12 |
| Dentro de funções (bloco já indentado com espaços), o texto do bloco leva espaços, como os que já lá estão: espaço seguido de tab dá aviso do git | INFERIDO: decisão do Claude a 08/12, não contestada | 08/12 |
| Nos `.c` do Tiago: secções `DEFINES / TIPOS / VARIAVEIS / FUNCOES / PUBLICA`, blocos por fase entre `// ###################`, por ordem de chegada. **O `telemetry.c` não segue esta estrutura** (era do Dinis) | memória `feedback-code-phase-structure` | 04/12 |
| Identificadores em inglês; comentários e logs em português | memória `feedback-pseudocode-c-syntax` | 26/11 |
| `switch` sobre enum com todos os `case` (o IDF compila com `-Werror=all`) | `Projeto/CLAUDE.md` | — |
| Simples e fácil de explicar numa defesa oral vale mais do que complexo | `Projeto/CLAUDE.md` | — |
| Código de teste ou experimental: atrás de uma opção Kconfig **desligada por omissão** (`ECONODE_TEST_POWERCUT`, `ECONODE_POWER_SAVE`), com um `sdkconfig.<nome>` à parte; com a opção desligada não gera código | prompts de 07 e 08/12 | 07/12 |
| APIs confirmadas no ESP-IDF **v6.1** para o esp32c6 (código, Kconfig e docs em `~/esp/v6.1/esp-idf` no WSL), nunca em exemplos do v4/v5. Citar ficheiro:linha | `Projeto/CLAUDE.md`; prompt da parte C | 08/12 |
| Sem IDs de testes locais (R.1, V.3…) em ADR, README ou código | memória `feedback-no-local-test-ids` | 27/11 |

## D. Git, commits, evidências e segredos

| Regra | Fonte | Data |
|---|---|---|
| Repo do projeto: `Projeto/econode/`, branch `master`, commits diretos. Repo pessoal: o pai `University` (branch `main`), mensagens "DC - ..." | `Projeto/CLAUDE.md` | — |
| Nunca no repo do projeto: `.claude/`, `CLAUDE.md`, `planeamento/`, `build/`, `sdkconfig`, `managed_components/`, credenciais | `Projeto/CLAUDE.md` | — |
| Commits **sem co-autor** e sem linhas de atribuição; um por assunto; mensagem no estilo do repo (`telemetry: ...`, `docs: ...`) | "Commits SEM co-autor" (prompts); `~/.claude/CLAUDE.md` | 08/12 |
| **O push é sempre do Tiago** | "o push é meu" | 08/12 |
| Cada commit **de código** é compilado de raiz antes de dizer que passa (`git archive <hash>` para pasta nova). Os de documentação não precisam. Com uma opção Kconfig nova: de raiz nas duas configurações | `Projeto/CLAUDE.md`; prompts de 08/12 | 06/12 |
| **Nunca commitar um ficheiro com marcas `<!-- -->` por preencher** | "Nao faças comitts com comentarios destes nunca mais" | 07/12 |
| "Um commit por grupo (README, evidências, ADR, análise de impacto, comentários)" quando a tarefa toca em vários | prompt da app | 08/12 |
| **Nenhum registo bruto vai para `docs/evidences/`.** Gera-se com `tools/evid_filter.py` e corre-se o `check` antes do commit: 0 ficheiros com problemas | Tiago (opção 1); `Projeto/CLAUDE.md` | 08/12 |
| Nas evidências: nome da rede → `<ssid>` (linhas do Wi-Fi) ou `<rede>` (ecos); AP → `<bssid>`. Não filtrar por "mac" (apaga "HMAC") | `Projeto/CLAUDE.md` | 08/12 |
| Histórico com o nome da rede: **não se reescreve nem se faz push forçado** ("opção 1") | Tiago | 08/12 |
| Evidências com IDs locais no nome (`L.1_`, `H.3`…): mudam de nome **no fecho, na quinta**, num commit com os links | Tiago | 08/12 |
| Fotos e vídeos: comprimidos, sem som e sem metadados | memória `feedback-media-evidences` | 06/12 |
| O commit do log semanal (`log: semana N` + tag) é escrito por eles. A semana 6 é a última e faz-se na quinta 10/12 | Tiago | 08/12 |
| Medições brutas do PPK2 ficam em `planeamento/medicoes/<data>/<id>_<descr>`, com o hash, o transporte, o período, o potenciómetro e a duração. "Nada disto vai para docs/evidences/ hoje" | prompt da app | 08/12 |

### Segredos (regra dura)

- **"Nunca copies o config.json (tem a password do Wi-Fi)."** O Claude não lê nem copia o `config.json` do cartão.
- Nunca escrever o nome da rede, a password, a `dtls_psk`, a chave HMAC nem o BSSID em ficheiros, commits, memória ou chat.
- Chaves de **teste** em `planeamento/segredos/` (fora do git): `hmac_key_teste.txt`, `dtls_psk_teste.txt`. Não as escrever no chat.
- Para procurar um segredo: pô-lo numa variável e mostrar **só contagens** (`grep -c`), nunca a linha.
- O Claude não conhece a password nem as chaves reais: não as pode procurar nas evidências. O Tiago corre `python tools/evid_filter.py check docs/evidences --segredo <ficheiro>`.

## E. ADR

| Regra | Fonte | Data |
|---|---|---|
| As decisões são do grupo. O Claude lista alternativas e faz o esqueleto com `<!-- TIAGO: ... -->`; o Tiago escreve as justificações (muitas vezes dita-as pela app, "à letra") | `Projeto/CLAUDE.md`; prompts de 08/12 | 08/12 |
| **ADR aceites (0001 a 0004) não se reescrevem:** só se acrescenta ou completa uma secção "Atualização para a v2" no fim | Tiago | 07/12, 08/12 |
| `docs/analise-impacto.md`: não se altera o texto original; acrescenta-se no fim uma secção datada | prompt da app | 08/12 |
| Estado dos ADR (proposto → aceite): **não mexer** sem ele dizer | prompt da app | 08/12 |
| Decisões novas sobre um tema já com ADR: secção nova no ADR existente, não um ADR novo (foi assim no 0010) | prompt da app | 08/12 |
| Formato de cada ponto da Decisão: uma frase em **negrito** (o quê), os pormenores, e uma frase em *itálico* (porquê) | ADR 0009 (modelo); prompt dos resumos | 08/12 |
| Consequências com "Mais fácil", "Mais difícil", "Limitações" e "Se os requisitos mudarem" | template do grupo; "Limitações" desde o ADR 0009 | 08/12 |
| Resumos de ADR: rascunho em `planeamento/rascunhos/` com o texto, as palavras antes e depois e uma tabela de rastreio; não aplicar até ele dizer. Mantêm-se todas as referências a outros ADR | prompt da app | 08/12 |
| Num ADR, um TODO fechado passa a facto com o link da evidência; um que continua aberto passa a limitação, **sem a palavra TODO** | prompt da app (ADR 0005) | 08/12 |
| Números dos testes nas Consequências, numa frase curta, com link para a pasta das evidências (não para ficheiros com IDs locais) | prompt da app | 08/12 |

## F. Ambiente e ferramentas

**Build (Windows, WSL2 `Ubuntu-24.04`, IDF v6.1 em `~/esp/v6.1/esp-idf`):**
`wsl -d Ubuntu-24.04 -e bash -lc ". ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && idf.py -C '/mnt/c/Users/tiago/Documents/University/3 ano/1 Semestre/DC/Projeto/econode' -B ~/econode-build build"`

- Comandos com aspas complicadas: escrever um `.sh` no scratchpad da sessão e correr `wsl -d Ubuntu-24.04 -e bash -l /mnt/c/.../script.sh`. É o que funciona sempre.
- **Build de raiz de um commit:** `git -C <repo> archive <hash> | tar -x -C ~/chk-<hash>-<hora>/src` e `idf.py -B ~/chk-.../build build`. Não usar `rm -rf` dentro do `wsl -e bash -lc` (é bloqueado): pastas novas.
- **Com a poupança de energia:** `idf.py -B ~/econode-build-power -D SDKCONFIG="$HOME/econode-build-power/sdkconfig" -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.power" build` (pasta e `sdkconfig` próprios; o `sdkconfig` do repo não muda).
- Quando o `sdkconfig.defaults` muda, apagar o `sdkconfig`. Nunca apagar a flash (a NVS tem o `seq`, o `boot_id`, a chave HMAC e o contador).

**Flash e captura (dentro do WSL):** `bash planeamento/tools/flash.sh` (compila a working tree e grava); `bash planeamento/tools/cap.sh <segundos> <ficheiro> [--reset]` (o reset acontece ~20 s depois de lançar).
- Porta série: `usbipd.exe attach --wsl --busid 9-3` (CP2102). Ver com `usbipd.exe list`. Depois de voltar a ligar o cabo é preciso o `attach` outra vez.

**Servidores de teste (morrem quando o PC reinicia ou a sessão acaba; verificar com `netstat`):**
- Broker: `mosquitto.exe -c mosquitto.conf`, com a pasta de trabalho em `econode/dashboard` (1883 e 9001).
- Servidor CoAP: `python tools/coap_tool.py server --port 5683 --log <ficheiro>` (a partir de `planeamento/`); regista a hora de cada chegada.
- Servidor DTLS (WSL): `coap-server-openssl -k <psk de teste> -h econode -p 5683 -d 10 -v 7` (o DTLS fica na **5684**), mais `python tools/udp_relay.py 5684 <ip do WSL> 5684` no Windows (`wsl hostname -I` dá o IP, que muda a cada arranque).
- Dashboard: `.claude/launch.json` serve `econode/dashboard` em `http://localhost:8093`.
- PC (broker e servidores): 192.168.1.207. Nó: 192.168.1.68.

**Mudar a configuração do nó sem USB (não expõe segredos; a chave é lida do ficheiro):**
- Nó em `mqtt://` ou `ws://`: `python tools/cfgset.py --key-file ../segredos/hmac_key_teste.txt --set '{"sample_period_s":60}' --wait 6`. No PowerShell as aspas do JSON escapam-se: `'{\"sample_period_s\":60}'`.
- Nó em `coap://` ou `coaps://`: `cfgset.py ... --no-send --save-cmd <ficheiro>` e depois, no WSL, `coap-client-notls -m post -t 50 -f <ficheiro> coap://192.168.1.68/config`.
- Ver a resposta inteira do cliente: `stdbuf -oL coap-client-notls -v 7 -B 14 ... > ficheiro`, sem `timeout` nem pipes.
- Pedidos assinados geram-se pela ordem em que são enviados (o contador é a hora).
- **Escrita BLE (nRF Connect):** o valor leva o prefixo `v1|` (ex.: `v1|coap://...`, `v1|60`). URI = `E0C0DE04`, período = `E0C0DE01`. As escritas exigem emparelhamento; o telemóvel do Tiago já está emparelhado.

**PPK2 (devolvido a 09/12; fica para registo):**
- Biblioteca: `pip install ppk2-api` (instalada a 08/12 com autorização). PPK2 na COM3.
- `tools/ppk_capture.py`: uma medição (liga, estabiliza, mede, **desliga a placa no fim**). `--need-mqtt 40` desiste se o nó não chegar ao broker.
- `tools/ppk_session.py --dir <pasta>`: liga a placa **uma vez** e mantém-na ligada; cada medição pede-se com `<pasta>/_cmd.json`.
- `tools/ppk_plano.py --dir <pasta> --plano <plano.json>`: executa um plano inteiro sozinho (medir, `mqtt_set`, `coap_set`, esperar, parar). Planos em `medicoes/2026-12-08/planos/`.
- A placa só é alimentada enquanto o script corre. **Nunca ligar a saída do PPK2 com o USB da placa ligado** (duas fontes de 5 V).
- Desativar a porta USB no Windows não corta os 5 V: não serve para medir.

**Antivírus:** bloqueou o `claude.exe` a 08/12 (`PDM:Exploit.Win32.Generic`). Sintoma: todos os comandos falham com `EPERM: operation not permitted, uv_spawn`, e os processos lançados pela sessão (broker incluído) morrem. Resolve-se reiniciando a app. O Tiago ainda não disse se cria uma exclusão.

**Limites da sessão:** `Start-Sleep` longo em primeiro plano é bloqueado; para esperar, um comando em segundo plano com `until grep -q ... ; do sleep 5; done`. `pgrep -f padrao` dentro de `bash -c` encontra-se a si próprio: usar `'[c]apture\.py'`.

## G. Decisões técnicas

Anteriores a 08/12 (confirmadas no código ou no ADR indicado):

| Decisão | Onde |
|---|---|
| Fila persistente = `datalog.csv` + cursor em `queue.idx`; só o `sd_datalog` abre os ficheiros; `seq` único entre arranques em NVS por blocos de 100; `boot_id`; registo v2 com `utc`; entrega "pelo menos uma vez" | ADR 0009 |
| Envia-se o menor `seq` entre a cabeça do cartão e a da RAM; a fila em RAM (64) só recebe o que não ficou no cartão | ADR 0009 |
| `Pend` = RAM + cartão; com o cartão fora mantém o último número do cartão; "Perdas SD" conta as leituras não gravadas | ADR 0005 |
| RF7′: uma só entrada `config_apply`; alteração de rede só em RAM até ser confirmada; janela de 60 s só depois da primeira confirmação do arranque; gravação atómica | ADR 0008 |
| `config/set` e `config/status`: `{"cmd","hmac"}`, HMAC-SHA256 (API PSA), contador anti-replay em NVS gravado antes de aplicar; resultados `ok`, `pending`, `reverted`, `err_validation`, `err_busy`, `err_auth`, `err_replay` | ADR 0008; `dashboard/README.md` |
| Chave HMAC: campo opcional `hmac_key` no `config.json`, importada para a NVS só no arranque e apagada do ficheiro | ADR 0008 |
| CoAP: prazo do ACK 95 s; só conta o NACK da amostra em voo; 4.xx/5.xx repetem com 2 a 60 s; ping em `coap://` e fim do handshake em `coaps://` confirmam a rede | ADR 0010 |
| Passkey no TFT (`display_show_passkey` / `display_clear_passkey`); RF9′ com LE Secure Connections, MITM, bonding | `69a362e`, `60be3b5` |
| RNF8: referência na tag `rnf8-ref`, **82,41 mA** em 30 min; meta 16,48 mA (20 %) | `docs/evidences/RNF8/v1/` |

Tomadas nesta sessão (08/12):

| Decisão | Commit |
|---|---|
| Servidor CoAP do nó criado antes do DNS; arranque falhado do transporte repete a 2, 4, 8, 16, 32, 60 s (todos os transportes; configuração nova arranca logo); último eco do `/config` sai antes de o servidor acabar; respostas e NACK de outra sessão ignorados | `e226173`, `4d45bca`, `971e8f5`, `5c5a27e` |
| `/config` por CoAP: POST e não PUT; códigos 2.04, 2.05, 4.00, 4.01, 4.03, 4.13, 5.03; `config_apply` dentro do handler (37,9 ms); acordar de 1 em 1 s em CoAP | ADR 0010, secção "Atualização" (`966b156`) |
| A janela de 60 s abre na escrita, com ou sem rede | ADR 0008, Limitações (`8f65fcd`) |
| Evidências sem o nome da rede nem o BSSID; filtro e `check` | `a3f1f1b`, `9cf733c` |
| Rótulo `CoAPS` no ecrã; limpezas no `telemetry.c`; funções públicas sem uso retiradas (`telemetry_is_connected`, `config_get_version`, `config_get_uuid`, `sample_bus_buffer_losses`) | `6d9a992`, `c4a3213`, `4f41fd8` |
| ADR 0007 e 0005 resumidos e corrigidos (5 subscritores do cartão; `Pend` como soma; sem TODO) | `48b710d`, `fdf4ede` |
| 16 correções de documentação da auditoria e 5 comentários; ADR 0001 a 0003 com "Atualização para a v2"; secção nova na análise de impacto | `5b256d4`, `811d277`, `179c92b`, `051c3dd`, `e15293e` |
| **`ECONODE_POWER_SAVE`** (Kconfig, **desligada por omissão**): light sleep com DFS 160/40, Wi-Fi em modem sleep máximo (`listen_interval` 10), anúncio BLE a 1 s, luz de fundo apagada 30 s depois do último toque no BOOT, BOOT lido de 100 em 100 ms, pinos protegidos no sono | `2967a8d` |
| **A opção fica desligada na entrega:** mediu 29,6 mA, o critério era ≤ ~25 mA, e o teste funcional não foi feito | regra da app, aplicada a 08/12 |
| Cenário de uso para a poupança: casa de máquinas, leituras de 2,5 a 3 min ("não é crítico ter as informações todos os segundos") | Tiago, 08/12 |
| Montagem do PPK2: passou a ter 100 µF entre o 5V e o GND (sem ele a placa reinicia em ciclo); entre o 3V e o GND já havia outro de 100 µF | Tiago, 08/12 ("Pus o condensador de 100 µF") |

## H. Estado atual (10/12, 11:20)
- master em **e366ca9** (remoto em 5205a6a). Push do Tiago: tudo de 4d3e063 a e366ca9 e a tag rnf8-medido. Tags semana-6 e v2.0 só depois do log e do OK do Tiago.
- Revisão final com o council aplicada (código 359baba..c556e3f, docs 34af5cf..54327e9, ff89254 ADR aceites, 6625b4c RF16, 190028e estados validados; testes 043a5e5 e 4d1eb40).
- C8 corrigido (opção A): 26c8bfc telemetry.c (rede volta a ficar por confirmar em CoAP depois do IP seguinte), builds de raiz base/nowin/nopow 0 avisos; 9c42167 evidência do antes; e366ca9 docs (RF7′ validado sem exceção, limitação retirada do README, ADR 0008 Atualização, evidência RF7p/rede-em-coap-confirmada/).
  - Testes em placa: a) coap mesma rede ok; b) coap password errada reverted com eco no /config; c) mqtt pelo dashboard ok e reverted (aviso no dashboard); d) coaps mesma rede ok; soak 1 h mqtt 61 leituras, boot_id 8822, sem buracos.
- Caça a bugs com 4 agentes (só análise): rascunhos/agentes_bugs_10-12.md. Nada aplicado; vai à app.
- Placa: 26c8bfc, mqtt, período 60 s, chaves de teste, cartão dentro.

## I. Trabalho pendente, por ordem
1. Log da semana 6: rascunhos/log_semana6_rascunho.md (já com os estados finais e os testes); texto final e commit "log: semana 6" do Tiago.
2. App decide sobre rascunhos/agentes_bugs_10-12.md (counter do dashboard e cast sem limite são os únicos com consequência real).
3. Chaves reais na placa (o Tiago).
4. Push do Tiago; depois tags semana-6 e v2.0 com o OK dele.
5. Para a app decidir: linhas `wifi:<ba-add> ... TAHI/TALO` (BSSID codificado) em 74 ficheiros antigos de evidência.
6. PARA O DINIS: comentário do wifi_manager.c:90 ("WPA/WPA2/WPA3", o limiar exclui WPA); imagem do nRF Connect reposta.

## J. Armadilhas

| O que correu mal | Como se evita |
|---|---|
| Respostas longas que ele não lê | Ideia principal e a ação dele; decisões com A/B |
| Commit de um ADR com `<!-- TIAGO -->` | Ficheiros com marcas ficam na working tree |
| Registos brutos em `docs/evidences/` levaram o nome da rede e o BSSID (41 ficheiros, já no remoto) | `evid_filter.py` e o `check` |
| Um comando de diagnóstico mostrou o nome da rede na saída | Valor numa variável; mostrar só contagens |
| Filtro `-v "mac"` apagou as linhas com "HMAC" | Não filtrar por "mac" |
| Valor BLE dado sem o prefixo `v1\|`: escrita recusada, teste repetido | Ler o formato no `ble_service.c` antes de pedir a ação |
| Teste do Wi-Fi em baixo desenhado sem saber que a janela de 60 s abre na escrita | Só o rádio do AP, de volta em menos de 60 s |
| `while pgrep -f capture.py` preso a encontrar-se a si próprio (20 min) | `pgrep -f '[c]apture\.py'` |
| `timeout N coap-client \| grep \| tail` escondeu a resposta | `stdbuf -oL`, `-B`, saída para ficheiro |
| Plano de medição lançado antes de a pasta da sessão existir | Lançar a sessão, confirmar o `_estado.txt`, só depois o plano |
| Disse que a placa ficava ligada entre medições; o PPK2 desliga a saída quando o script acaba | `ppk_session.py` para medições seguidas |
| Placa em ciclo de reinícios com o PPK2 (ecrã a apagar e a ligar, fundo preto iluminado); 3 medições perdidas | 100 µF entre o 5V e o GND; arrancar com o brilho baixo; `--need-mqtt` |
| Com a luz no máximo a placa reiniciou num envio por `coaps://` | Potenciómetro a meio nas medições longas com DTLS |
| O handshake DTLS aconteceu antes de a medição começar | Recriar a sessão de propósito dentro de uma medição |
| O relógio das amostras do PPK2 desliza ~1 s em 12 min face ao do PC | Procurar o pulso perto da chegada, não nela |
| Com o USB ligado o PPK2 mede mal (26,27 em vez de 30,60 mA): os picos entram pelo díodo do VBUS e o CP2102N fica ativo | Medir sempre com o USB desligado; o USB serve só para gravar e ver a série |
| Fechar a janela à primeira falha de ligação deixou o nó 6 min sem entrar no AP | Com este AP, insistir dentro da mesma janela; nunca dar a correção como boa sem ver várias janelas seguidas |
| Scripts em Python a escrever ficheiros de texto no Windows mudaram LF para CRLF | `open(..., newline="")` ou `sed -i 's/\r$//'` |
| Parar uma sessão do PPK2 matando o processo deixa a saída como estava | Usar `{"parar": true}`; para recomeçar, sessão nova (desliga 2 s e volta a ligar) |
| Antivírus bloqueou o `claude.exe`: `EPERM`, broker morto, medição perdida | Reiniciar a app; relançar os servidores; a exclusão é decisão do Tiago |
| PC reiniciado: todos os servidores de teste mortos e o IP do WSL mudado | `netstat` e `wsl hostname -I` antes de cada bateria |
| `sdkconfig` antigo depois de mudar o `sdkconfig.defaults` | Apagar o `sdkconfig` |
| Pedidos assinados gerados fora de ordem deram `err_replay` | Gerar pela ordem de envio |
| O servidor de teste antigo escrevia num log já commitado | Ver a linha de comandos do processo; `--log` novo |
| Um resumo de ADR não chegou a metade das palavras | Dizê-lo com os números e listar os cortes possíveis |
| Uma afirmação do Claude estava errada (`RETRY_BACKOFF_MS` "sem uso") | Marcar como "a verificar"; o subagente confirmou que era usado |
| A lista de tarefas da app parada | Atualizá-la a cada passo |

## K. Contradições (para o Tiago decidir; o Claude não escolheu)

1. **`Projeto/CLAUDE.md`, "Regras do Tiago":** diz que o ponto de situação está no `CONTEXTO.md`. A secção "Ponto de situação" do mesmo ficheiro diz que está no `HANDOFF.md`.
2. **`Projeto/CLAUDE.md`, "Divisão":** dá a telemetria, o Wi-Fi, o BLE e o consumo ao Dinis. Na prática o `telemetry.c` é do Tiago, as medições do RNF8 foram do Tiago, e a 08/12 o Claude mexeu no `wifi_manager.c` e no `ble_service.c` com aprovação.
3. **"As decisões de arquitetura são do grupo... não escrever o ADR por eles"** contra a prática de 08/12: o Claude escreveu secções inteiras (0010, 0005, 0007, atualizações do 0001 a 0003), com as justificações ditadas pela app.
4. **Memória `feedback-no-local-test-ids`** ("usar `TODO: confirmar em hardware`") contra o pedido de 08/12 para o ADR 0005 (o que fica aberto passa a limitação, "sem a palavra TODO").
5. **Evidências:** o `CLAUDE.md` tem as duas regras, "filtrar `ssid\|pass\|bssid`" (apagar linhas) e trocar por `<ssid>` / `<bssid>` (manter a linha). O `evid_filter.py` troca, e só apaga linhas com a password.
6. **Montagem MN "sem condensadores"** (decidido a 07/12, e no texto do prompt de 08/12) contra as medições de 08/12, feitas com 100 µF a partir da A2. A referência v1 não tinha condensador.
7. **Exports ".ppk2 + CSV"** (prompt da app) contra a captura por script, que não gera `.ppk2`. Ele autorizou o script, mas a regra escrita continua a pedir `.ppk2`.
8. **`~/.claude/CLAUDE.md`:** `docs/STATUS.md` com menos de 100 linhas. Este ficheiro tem outro nome, outra pasta e muito mais linhas.
9. **Nome da linha do log:** a memória diz "Log semanal (uso de IA): ..."; as mensagens de 08/12 usam "LOG DE IA".
10. **Memória `project-econode`:** diz que o `planeamento/` é "partilhado" com o Dinis à mão. A 08/12: "O Dinis não acede ao planeamento".
11. **`Projeto/CLAUDE.md`:** "O Claude pode fazer commits sem o Tiago pedir" contra os prompts que dizem "não faças commits". (A 08/12 seguiu-se o prompt de cada tarefa.)
12. **RNF8:** o prompt da parte D fixa o período em 60 s; o cenário de uso que o Tiago descreveu é de 150 a 180 s. Um número a 180 s não é comparável com a referência.

### Respostas do Tiago às contradições (08/12, 19:45)

| N.º | Resposta |
|---|---|
| 1, 2, 5, 10 | Resolvidas pelo bloco do `CLAUDE.md`, aprovado e aplicado ("aprovo") |
| 3 | "manter o que se faz hoje": o Claude escreve as secções dos ADR com as justificações ditadas por ele |
| 4 | "Mantem a palavra \"TODO:\"" para o que está por fazer; "se os TODO ja estao feitos, nao precisam de ficar la". No ADR 0005 os feitos saíram bem; ficou **um por fazer sem a palavra** (a latência do PUBACK por medir, escrita como limitação) |
| 6 | "Apenas com o condensador de 100uf que está ligado na 3v e gnd" e, logo a seguir, "tambem há um condensador entre o 5v e gnd que foi colocado hoje": são **dois de 100 µF**, um entre o 3V e o GND (já lá estava) e um entre o 5V e o GND (posto a 08/12, a partir da A2). Não se sabe se o do 3V estava na medição da referência v1 |
| 7 | "Sim é preciso guardar as mediçoes do ppk2": estão guardadas em `planeamento/medicoes/2026-12-08/`. Não há ficheiros `.ppk2` e já não se podem gerar |
| 9 | "Linha do log para a APP tanto faz; para o log semanal deve seguir os outros logs como exemplo" |
| 12 | "periodo 180 segundos na versao final; periodo mais curto para testes rapidos; periodo de 180 para mediçoes de consumo de energia" |
| 8, 11 | Sem resposta |

**Consequência da resposta 12, por resolver:** a medição D (firmware da entrega) foi feita a **60 s**. A 180 s só existe a C2, com a poupança ligada (28,35 mA). Não há medição a 180 s do firmware da entrega, e o PPK2 é devolvido a 09/12.

## L. Pontos em aberto

**"Devem ser decididos na APP, nao aqui"** (Tiago, 08/12 19:45). Esta lista vai para a app; não se pergunta no chat.


1. Data da defesa: por confirmar no eLearning (o plano dizia 10 a 18/12; ele tinha 21/12).
2. Evidências do RF19 e do RF5 do lado do Dinis: o Tiago ia perguntar.
3. **Onde se documenta a experiência `ECONODE_POWER_SAVE`** (tentada, 29,6 mA, desligada): ADR novo, secção num ADR, README?
4. **Como se apresenta o RNF8:** a v2 gasta 84,05 mA contra 82,41 mA da v1; a meta de 20 % não é cumprida. A linha RNF8 é do Dinis.
5. A **fase 2** da poupança (Wi-Fi desligado entre leituras) entra, e quando? Mexe no código do Dinis.
6. O **teste funcional** da experiência (BOOT, brilho, BLE com escrita, cartão) faz-se, ou fica como "não testada"?
7. Os aumentos de ~8 mA durante um minuto, de 7 em 7 minutos, com a poupança ligada: causa desconhecida. Investiga-se?
8. Repetir o `coaps://` a 60 s com a luz no máximo já não é possível (sem PPK2): aceita-se o número a 10 s com a luz a meio?
9. Os ADR 0005, 0007, 0008, 0009 e 0010 passam a "aceite"? ("NÃO mexas agora".)
10. RF10: não há evidência de um provisionamento completo por BLE. Faz-se o teste?
11. Os 116 registos antigos de `planeamento/logs/` (repo pessoal, já no remoto) têm o nome da rede: limpam-se?
12. As medições (70 MB) vão para o repo pessoal, ou ficam fora do git?
13. Exclusão do antivírus para o Claude Code: sim ou não?
14. ADR 0010, justificação 13: ficou "o custo é só o processador acordar uma vez por segundo, o custo em energia fica por medir no RF16" (repete "o custo"). Corrige-se?
15. Suspeitas da auditoria por confirmar: `POST /config` sem payload responde 4.00 sem o JSON do eco; o `dashboard/app.js:551` ainda diz que o nó pode não suportar a configuração remota.
16. As linhas RF9′ e RNF6′ do README e o README das evidências do RF9′ (falta um log de emparelhamento real): quem os atualiza, e quando?
17. A bateria devolve sempre 100 (`ble_service.c`), com o RF19 "funcional": o Dinis já sabe?
18. As contradições 1, 2, 5 e 9 da secção K resolvem-se com o bloco proposto para o `CLAUDE.md` (entregue no chat a 08/12, por aprovar).

### Acrescentado na noite de 08 para 09/12 (para a app)

19. A janela do Wi-Fi entra na entrega? Como (A/B/C da secção I)? O RF14 (Observe) deixa de funcionar com ela e um `config/set` só é recebido durante a janela (até um período de atraso; QoS 0 sem sessão).
20. Merge do branch `rnf8-janelas`: só depois de simplificado e revisto pelo Tiago? Ou fica como experiência medida e a entrega fica no 890b7aa (30,60 mA)?
21. Período real das leituras ~65 s em vez de 60 s com a poupança ligada (62,4 s com o Wi-Fi sempre ligado): ticks do FreeRTOS a 100 Hz perdem frações em light sleep. Afeta o master. Corrige-se (tick a 1000 Hz, ou o sensor a usar o `esp_timer`) ou documenta-se?
22. Reinícios 8799 a 8803: todos BROWNOUT, todos com o PPK2 a alimentar sem medir. Confirmar no USB (boot_id estável durante horas) antes de qualquer merge.
23. O IP reutilizado (sem DHCP em 59 de cada 60 ligações) pode colidir se o router der o endereço a outro aparelho: aceitável ou só com IP fixo no `config.json`?

## M. Cobertura desta passagem

- **Lido por inteiro:** todas as mensagens do Tiago nesta sessão, da primeira ("Lê primeiro o CLAUDE.md e o planeamento/HANDOFF.md") à última; os 19 ficheiros de memória e o `MEMORY.md`; os três `CLAUDE.md`; o `HANDOFF.md` anterior; o `git log` dos dois repos desde `aad9ee6` e `92b28558`; o `medicoes/2026-12-08/LEIA-ME.md`; os rascunhos escritos nesta sessão.
- **Lido em parte:** `TESTES_HW.md` (blocos H, U e V); `rascunhos/` anteriores (`adr_0008_resumido.md` só o início; `telemetry_plano.md`, `lote4_proposta.md` e `lote5_proposta.md` não relidos).
- **Não lido:** `PLANO.md`, `DIVISAO.md`, `REGRAS_IA.md`, `EXTRAS.md`, `LAYOUT_ECRA.md`, `CLAUDE_APP.md`, `CONTEXTO.md`; as sessões anteriores a 08/12 (só pelo `HANDOFF.md` antigo e pela memória).
- A conversa desta sessão não foi resumida: está inteira desde a primeira mensagem.

## N. Backlog e defeitos conhecidos (transcrito da versão anterior deste ficheiro, 08/12 04:30)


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

Acrescentado a 08/12 à tarde:
- Com `ECONODE_POWER_SAVE=y`: o toque no BOOT que acende a luz não muda de página; um `config/set` pode demorar até ~1 s a chegar ao nó; a consola pela USB-Serial/JTAG pode cair em light sleep (os testes fazem-se pela UART).
- A placa alimentada pelo PPK2 só arranca de forma fiável com 100 µF entre o 5V e o GND e o brilho baixo.
- `ble_service.c`: a bateria devolve sempre 100 e a função que a atualizaria não é chamada (RF19, do Dinis).
