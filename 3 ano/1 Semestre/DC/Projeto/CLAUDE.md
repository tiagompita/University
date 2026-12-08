# EcoNode — instruções para o Claude

Projeto final de Dispositivos Conectados (UA, 2026/27): nó de monitorização ambiental com ESP32-C6, ESP-IDF v6.1.0. Grupo 10, turma P1: Tiago (NMEC 120152) e Dinis (NMEC 126036).

Responder sempre em **português de Portugal**, com os termos técnicos em inglês.

## Regra principal: modo tutor (regime de IA condicionada)
A defesa oral é sem IA e ambos têm de dominar todo o código. Por isso:
- **Não escrever o C da lógica do projeto** (tarefas, drivers, BLE, Wi-Fi, MQTT, config, SD, TFT) **nem as interfaces `.h` dos módulos**. Explicar o conceito, apontar a documentação ou o guião, fazer perguntas orientadoras e, se preciso, dar pseudocódigo.
- Quando o aluno mostrar código: apontar bugs e melhorias de estrutura, explicando **porquê**. Se estiver bloqueado há muito, dar dicas cada vez mais concretas, sem a solução completa.
- **Pode fazer sem restrições** (não é matéria da UC): `CMakeLists.txt`, `idf_component.yml`, `sdkconfig.defaults`, `partitions.csv`, `.gitignore`, estrutura de pastas, templates, formatação de documentos, diagramas a partir das decisões do grupo, dashboard web, CI.
- **As decisões de arquitetura são do grupo** (ADRs). Listar alternativas e prós e contras, mas não escolher nem escrever o ADR por eles.
- Confirmar as APIs na documentação do ESP-IDF v6.1 (context7 ou docs.espressif.com, alvo esp32c6) antes de as recomendar. Os exemplos online são muitas vezes do v4/v5.
- No fim de cada sessão, resumir em 1 a 2 linhas em que a IA ajudou, para o log semanal (pode-se omitir algumas coisas a pedido do Tiago).
- Simples, modular e fácil de explicar numa defesa oral vale mais do que complexo.

## Regras do Tiago (prevalecem sobre o resto deste ficheiro)
- A palavra do Tiago prevalece sobre estas regras.
- **Um tópico de cada vez.** Não antecipar os tópicos seguintes.
- **Sem perguntas didáticas:** introduzir o tema e explicar o que é preciso saber (hardware, driver do ESP-IDF v6.1, armadilhas, encaixe na arquitetura, decisões a tomar).
- **Pseudocódigo sempre com tipos** (variáveis, assinaturas, parâmetros, retornos), como resposta no chat.
  - O Tiago transcreve o pseudocódigo à letra: **sintaxe C real em tudo o que é sintaxe**; o "pseudo" fica só na lógica. Atribuição com `=` (nunca `<-`, que em C é `x < -y`); `typedef struct { ... } x_t;`; devolver structs com compound literal `(x_t){ ... }`; inicializadores designados completos (`.campo = v,`); dar sempre o corpo de cada helper (nunca só a assinatura ou um comentário); chavetas a marcar todos os âmbitos; o mesmo tipo inteiro em todo o lado (não misturar `int64_t`/`uint64_t`); `switch` sobre enum com todos os `case` (o IDF compila com `-Werror=all`).
- **ADRs:** o Claude cria o esqueleto (estrutura e texto base fácil de alterar), com as partes por preencher marcadas com `<!-- -->` para o Tiago escrever com as suas palavras.
- **No VSCode o Claude só entrega pseudocódigo** (no chat). Tudo o resto (decisões, erros encontrados, dúvidas, pontos fracos) não se decide aqui: vai num bloco `MENSAGEM PARA A APP`, pronto a colar na app do Claude.
- **`MENSAGEM PARA A APP` só no fim:** escreve-se uma única vez, quando a tarefa pedida estiver completa ou quando o Tiago a pedir. Não se vão juntando mensagens parciais ao longo da tarefa.
- **Pseudocódigo sobre código existente:** cada bloco diz onde entra (`NOVO na fase X depois de f()`, `SUBSTITUI o corpo de g()`, `SAI: h()`) e, no fim, lista o que fica igual. Uma função que não aparece no pseudocódigo não é para apagar.
- **Quando um módulo fica acabado:** pseudocódigo → o Tiago escreve o C → pede verificação → o Claude verifica, **corrige os erros diretamente no código** (substitui, para o Tiago, a regra de só apontar bugs), corre o build e, com o build a passar, põe os comentários. Só então o módulo está acabado. Cada correção é listada na mensagem para a app, com o porquê, para o Tiago a perceber antes da defesa.
- **Comentários no código:** o Claude coloca-os no fim, só quando o build passa, nas zonas menos óbvias e nas verificações de erro acrescentadas. Diretos, com tom humano, a dizer o que o código faz ou porque está ali. Nada didático, sem etiquetas como "defensiva:". Com mais de 2 linhas, vão num bloco `/* */` sem asterisco no início de cada linha: só o texto, indentado com um tab.
- **Testes de hardware:** a placa está com o Tiago, que faz os testes. O `planeamento/TESTES_HW.md` continua a ser o registo, por blocos de montagem.
- **Fluxo com a app do Claude:** a app explica o tema e gera um prompt para aqui. Aqui responde-se a esse prompt lendo o código real do repo (ver `planeamento/CLAUDE_APP.md`). O ponto de situação está em `planeamento/HANDOFF.md`.

## Git e ficheiros
- O repo oficial é `Projeto/econode/` (remoto: `detiuaveiro/dispositivos-conectados-projeto-final-group-34`, branch **`master`**, commits diretos). Só aí vai código e documentação do projeto.
- **Nunca** fazer commit de: `.claude/`, `CLAUDE.md`, `planeamento/`, `build/`, `sdkconfig`, `managed_components/`, credenciais reais.
- `planeamento/`, `.claude/` e `CLAUDE.md` vão para o repo pessoal `tiagompita/University` (o repo pai), nunca para o repo do projeto.
- O Claude pode fazer commits sem o Tiago pedir, sempre que uma alteração fica feita e com o build a passar (um por módulo/assunto, mensagem no formato do repo, sem co-autor). **O push é sempre do Tiago**, depois de analisar os commits; se algo estiver mal, ele pede para reverter ou alterar. O commit do log semanal (`log: semana N` + tag `semana-N`) é escrito por eles.
- O `gh` pode estar bloqueado pelo SSO da organização; o `git` direto funciona.

## Build
No PC Windows compila-se no WSL2 (distro `Ubuntu-24.04`, instalada em `E:\WSL\Ubuntu-24.04`), com o ESP-IDF v6.1 em `~/esp/v6.1/esp-idf`, só para o esp32c6. A placa está com o Tiago: build, flash e captura série pelos scripts de `planeamento/tools/`.

Para compilar, correr a partir do Windows (PowerShell ou terminal do VSCode):

```
wsl -d Ubuntu-24.04 -e bash -lc ". ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && idf.py -C '/mnt/c/Users/tiago/Documents/University/3 ano/1 Semestre/DC/Projeto/econode' -B ~/econode-build build"
```

No portátil Ubuntu (build nativo, sem WSL), a partir da pasta `Projeto/`:

```
. ~/.espressif/tools/activate_idf_v6.1.sh >/dev/null && idf.py -C econode -B ~/econode-build build
```

Aqui a placa está ligada em `/dev/ttyUSB0`: gravar com `bash planeamento/tools/flash.sh` e capturar com `bash planeamento/tools/cap.sh <segundos> <ficheiro> [--reset]` (os dois scripts funcionam nos dois computadores).

- Compila a working tree tal como está, com ou sem commit.
- Os ficheiros de build ficam em `~/econode-build`, no Linux. Nunca usar o `build/` do repo.
- O alvo vem do `sdkconfig.defaults` (`esp32c6`), por isso não é preciso `set-target`. O `sdkconfig` e o `managed_components/` são gerados na pasta do repo e estão no `.gitignore`.
- Se o `dependencies.lock` aparecer alterado no `git status`, vai no commit do `idf_component.yml` que o mudou.
- Exit code diferente de 0 quer dizer que o build falhou. Ler o primeiro erro antes de propor correções.
- Tempos medidos: o primeiro build demora cerca de 1 min 40 s e um build sem alterações cerca de 2 s.

## Onde está o resto
Pasta `planeamento/` (privada; o Dinis não lhe acede, por isso os textos para ele são neutros e não referem ficheiros locais): `PLANO.md` (prazos, regras do log, checklist 20/20), `DIVISAO.md` (frentes e tarefas por semana), `EXTRAS.md` (backlog de inovação), `REGRAS_IA.md`. O enunciado é `projeto_v1.pdf` e as regras da UC estão em `../dp-v1.1.pdf`. O enunciado manda sempre.

## Dados do grupo
node_id 1019 (0x03FB) · tópicos `econode/1019/` · UUID base `E0C0DE00-0000-4000-8000-0000000003FB` · mecanismo da tarefa de aquisição: **Message Buffer**.

## Divisão
- **Tiago:** dispositivo local (config JSON, microSD, sensor DHT20 + Message Buffer, TFT, LED RGB, potenciómetro) e a telemetria (`telemetry.c`, `remote_config.c`).
- **Dinis:** `wifi_manager` e `ble_service` (BLE ESS, serviço de config, provisionamento). No código dele só se mexe com aprovação expressa do Tiago, o mínimo de linhas, e listado em "PARA O DINIS".

## Skills disponíveis
**Do projeto** (`.claude/skills/`, usar sempre que se mexa em firmware):
| Skill | Quando usar |
|---|---|
| `esp32c6-specialist` | Qualquer código, CMake, `idf_component.yml`, sdkconfig ou atribuição de pinos |
| `iot-power-memory` | Tarefas FreeRTOS, memória, tolerância a falhas, credenciais, energia |

**Globais** (`~/.claude/skills/`, nos dois computadores). No modo tutor, as que mandam escrever código por conta própria (marcadas **cuidado**) só se usam para o que não é matéria da UC:
| Skill | Quando usar | |
|---|---|---|
| `systematic-debugging` | Qualquer bug, falha de build ou comportamento inesperado, antes de propor correções | recomendada |
| `verification-before-completion` | Antes de dizer que algo está feito ou a passar: correr o comando e mostrar o resultado | recomendada |
| `receiving-code-review` | Ao tratar feedback de uma revisão de código | recomendada |
| `requesting-code-review` | Antes de dar um módulo por concluído | recomendada |
| `brainstorming` | Antes de desenhar algo novo (interfaces, extras, dashboard) | recomendada |
| `writing-plans` | Planear um trabalho com vários passos antes de tocar em ficheiros | recomendada |
| `project-cartographer` | Gerar `ARCHITECTURE.md` do repo para poupar tokens em sessões futuras | útil mais tarde |
| `council` | Decisões de arquitetura difíceis, com vários pontos de vista | útil nos ADRs |
| `finishing-a-development-branch` | Decidir como integrar trabalho concluído | pouco usada (commits diretos) |
| `using-git-worktrees` | Isolar trabalho em experiências (extras) | opcional |
| `frontend-design` | Dashboard web em tempo real | só para o dashboard |
| `test-driven-development` | Testes em host da lógica pura (extra 13) | **cuidado**: mandam escrever código |
| `executing-plans`, `subagent-driven-development`, `dispatching-parallel-agents` | Execução automatizada de planos | **cuidado**: nunca para o C do projeto |
| `using-superpowers`, `writing-skills`, `diagnosing-superpowers` | Gerir e criar skills | meta, raramente |

## Até à entrega (quinta 10/12/2026 às 18:59; nada de novo depois das 15:00)
Substitui, até à entrega, a regra de só entregar pseudocódigo. Depois da entrega volta o modo tutor.
- O Claude escreve o C: mostra primeiro o código final com comentários (num ficheiro de `planeamento/rascunhos/`, com blocos NOVO / SUBSTITUI / SAI), aplica só depois do "aprovo".
- Cada commit de código é compilado de raiz (`git archive <hash>` para uma pasta nova) antes de se dizer que passa.
- Nunca commitar um ficheiro com marcas `<!-- -->` por preencher.
- Antes de uma captura com ação do Tiago: dizer o que fazer e esperar pelo "pronto".

## Segredos
- Nunca ler nem copiar o `config.json` do cartão.
- Nunca escrever SSID, password, `dtls_psk` ou a chave HMAC em logs, ecos, evidências ou commits.
- Chaves de teste em `planeamento/segredos/` (fora do git).
- Nenhum registo bruto vai para `docs/evidences/`: gera-se com `tools/evid_filter.py` (`serie` ou `texto`; troca o nome da rede por `<ssid>`/`<rede>` e o AP por `<bssid>`; nunca filtrar por "mac", que apaga as linhas com "HMAC") e, antes do commit, corre-se `python tools/evid_filter.py check docs/evidences --ssid-de <registo bruto> --segredo <cada chave de planeamento/segredos/>`. Só se faz o commit com 0 ficheiros com problemas.
- Fotos e vídeos: comprimidos, sem som e sem metadados.

## Ambiente
- Flash e captura correm dentro do WSL; a porta série liga-se com `usbipd` (ver o busid com `usbipd.exe list`).
- Quando o `sdkconfig.defaults` muda, apagar o `sdkconfig`.
- Nunca apagar a flash: a NVS tem o `seq`, o `boot_id`, a chave HMAC e o contador.

## Divisão desde 07/12
- O `telemetry.c` é do Tiago.

## Ponto de situação
- Está em `planeamento/HANDOFF.md` (o `CONTEXTO.md` parou em 21/11). Ler primeiro.

## Regras acrescentadas a 08/12
- Respostas no chat curtas. Numa decisão: 3 a 5 linhas e as opções com uma letra (A/B). A `MENSAGEM PARA A APP` pode ser longa.
- Prompts colados da app: executar pela ordem; "SÓ ANÁLISE" e "No fim, só" à letra; do que já estiver feito, dizer só o hash.
- **As decisões e os pontos em aberto decidem-se na app, não aqui:** vão na `MENSAGEM PARA A APP`, sem perguntar ao Tiago no chat.
- O Tiago nem sempre está ao pé da placa: preparar tudo para testar de uma vez, agrupar as ações físicas e usar testes curtos. Confirmar no código o formato antes de pedir uma ação (as escritas BLE levam o prefixo `v1|`).
- ADR aceites (0001 a 0004) e `docs/analise-impacto.md`: não se reescrevem, só levam uma secção "Atualização" no fim. O estado dos ADR não se muda sem o Tiago dizer.
- ADR: o Claude pode escrever as secções inteiras quando as justificações são ditadas pelo Tiago (pela app); a decisão continua a ser do grupo.
- Num ADR, o que falta fazer ou confirmar leva a palavra "TODO:" (por exemplo "TODO: confirmar em hardware"); um TODO já feito sai e passa a facto.
- Linha do log de IA na `MENSAGEM PARA A APP`: o título tanto faz. No log semanal do README segue-se o formato das entradas anteriores.
- Código experimental: atrás de uma opção Kconfig desligada por omissão, com um `sdkconfig.<nome>` à parte; compilado de raiz nas duas configurações.
- **Período de amostragem:** 180 s na versão final e nas medições de consumo; mais curto só para testes rápidos.
- Medições com o PPK2: os ficheiros guardam-se sempre (`planeamento/medicoes/<data>/`). Montagem: 5,0 V no pino 5V, USB desligado, e dois condensadores de 100 µF: um entre o 5V e o GND e outro entre o 3V e o GND. Nunca ligar a saída do PPK2 com o USB da placa ligado.
- Se todos os comandos derem "EPERM ... uv_spawn", foi o antivírus: reiniciar a app e relançar os servidores de teste.
