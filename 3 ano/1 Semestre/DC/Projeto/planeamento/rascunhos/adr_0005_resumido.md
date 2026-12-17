# ADR 0005 resumido — proposta (NÃO aplicada)

Três partes: (1) o texto resumido, (2) palavras antes e depois, (3) tabela de rastreio. No fim, os avisos sobre o que o original diz e já não bate com o repo, e o que ficou por decidir.

---

## 1. Texto resumido

```markdown
# ADR-0005: Estado de transmissão e erros no `system_status`

- **Data:** 2026-11-26
- **Estado:** proposto
- **Requisitos relacionados:** RF3, RF5′, RF14, RF18, RNF7

## Contexto

O LED RGB (RF3) mostra quatro estados: normal, erro, transmissão e provisionamento. O LED e o ecrã leem o `system_status` (ADR 0003) por polling, sem conhecerem quem o escreve (RNF7), mas faltava saber quando há um envio em curso e que erros existem. Com o RF5′ uma leitura fica "em voo" até à confirmação: poucos ms com um broker local, menos do que o polling do LED (~50 ms), e segundos com retransmissões (RF14). O vermelho tem três fontes (cartão, sensor, `config.json` inválido), e o `sd_card_error` existia sem ninguém o escrever.

Restrições: o LED só conhece o `system_status` (RNF7) e não sabe qual é o transporte (RF13); as leituras pendentes (RF18) não se confundem com "mensagem em voo".

## Decisão

1. **O `system_status` ganha a flag `transmitting`, com o instante `tx_start_us` do último envio, e um campo de erro por fonte (SD, sensor, config).** Os campos só se escrevem pelos setters, com o mutex que já existia; `transmitting` e `tx_start_us` mudam juntos. *O LED calcula a cor só com estes campos e o tempo atual, sem conhecer a telemetria.*

   | Campo | Tipo | Quem escreve | Quando | Quem lê |
   |---|---|---|---|---|
   | `transmitting` | `bool` | telemetria | `true` logo antes de cada envio; `false` na confirmação (PUBACK/ACK), quando o envio falha, na desconexão e quando a mensagem é descartada por timeout | LED |
   | `tx_start_us` | `int64_t` | o próprio `system_status`, dentro do setter (`esp_timer_get_time()`) | só quando `transmitting` passa a `true` | LED |
   | `sd_card_error` | `bool` | `sd_card` | na montagem, numa falha de escrita ou da verificação a cada 5 s, e na remontagem (ADR 0006) | LED, ecrã |
   | `sensor_error` | `bool` | `sensor` (init e tarefa) e `main` (se o barramento I2C falhar) | `true` no arranque sem DHT20, ao fim de 3 falhas seguidas ou se o barramento I2C falhar; `false` na primeira leitura válida | LED, ecrã |
   | `config_error` | `bool` | `main` (resultado de `config_init()`) | no arranque, com o JSON inválido, vazio ou com mais de 2048 B; ficheiro em falta ou cartão ausente não conta (isso é provisionamento) | LED, ecrã |
   | `pending_ram_known`, `pending_ram` | `bool`, `uint32_t` | telemetria (`system_status_set_pending_ram`) | sempre que a fila em RAM muda; `known` fica `false` até à primeira escrita | ecrã (RF18) |
   | `pending_sd_known`, `pending_sd` | `bool`, `uint32_t` | `sd_datalog` (`system_status_set_pending_sd`) | sempre que a fila do cartão muda (amostra gravada, entrega confirmada, fila lida ao montar); `known` só é `false` antes da primeira leitura da fila depois do arranque: quando o cartão sai mantém-se o último número, porque a fila não muda sem cartão | ecrã (RF18) |
   | `sd_losses` | `uint32_t` | `sd_datalog` (`system_status_set_sd_losses`) | por cada amostra que não ficou gravada no cartão (cartão fora ou escrita a falhar), mesmo que tenha chegado ao servidor pela fila em RAM; conta desde o arranque e nunca desce | ecrã (`Perdas SD`) |

2. **As leituras por confirmar (RF18) ficam em duas partes, RAM e cartão, cada uma com um indicador de conhecido.** O ecrã mostra `--` enquanto a telemetria não escrever a dela. Por agora o `Pend` mostra só a parte da RAM; quando a telemetria confirmar as entregas na fila do cartão, passa a ser a soma das duas. *Cada parte tem o seu dono e pode faltar sozinha, por exemplo com o cartão fora; com um só número esse caso aparecia como um 0 falso.*
3. **O `sd_losses` conta o que falta no ficheiro do cartão, não o que se perdeu para o servidor.** Uma amostra medida com o cartão fora conta, mesmo que tenha sido entregue pela fila em RAM. *O cartão é o registo local do nó (RF4′), e conta-se onde a gravação falha, sem depender da telemetria; as perdas para o servidor veem-se pelos saltos do `seq`.*
4. **O LED reage ao envio só com o estado e o tempo:** em voo há menos de `LED_TX_SLOW_MS` (300 ms), amarelo fixo; em voo há 300 ms ou mais, amarelo intermitente; confirmado, amarelo fixo até passarem `LED_TX_MIN_VISIBLE_MS` (500 ms) desde `tx_start_us`. A telemetria só tem de cumprir a tabela; em CoAP o envio termina com o ACK da CON ou com a desistência das retransmissões (RFC 7252). *Com polling de 50 ms um envio de 10 ms quase nunca se via; com 500 ms há ~10 leituras em amarelo, e os 300 ms ficam acima de um PUBACK local (TODO: medir o PUBACK e confirmar os 300/500 ms em hardware).*
5. **Prioridade: provisionamento > erro > transmissão > normal; com vários erros mostra-se o mais grave: SD > sensor > config.** Em provisionamento o erro vê-se nos flashes vermelhos do próprio padrão (ciclo de 2,4 s, flashes de 200 ms), com as pausas em azul fraco; os padrões vermelhos de cada erro só aparecem fora do provisionamento. A intermitência alterna entre `LED_LEVEL_STRONG` e `LED_LEVEL_WEAK` (30/4) e nunca apaga o LED. *O LED apagado fica reservado para "sem alimentação ou arranque falhado": se o piscar o apagasse, não se distinguia de uma placa morta.*

   | Estado | Cor | Padrão |
   |---|---|---|
   | Cartão SD em falha ou ausente | vermelho | fixo |
   | Sensor sem resposta | vermelho | lento (~1 Hz), forte/fraco |
   | `config.json` inválido | vermelho | rápido (~4 Hz), forte/fraco |
   | Provisionamento sem erro (cartão sem `config.json`) | azul | azul, azul, pausa |
   | Provisionamento com o cartão ou o sensor em falha | azul e vermelho | azul, azul, pausa, vermelho |
   | Provisionamento com `config.json` inválido | azul e vermelho | azul, pausa, vermelho, vermelho |
   | Mensagem em voo há menos de 300 ms, ou confirmada há menos de 500 ms do início | amarelo | fixo |
   | Mensagem em voo há 300 ms ou mais | amarelo | intermitente, forte/fraco |
   | Normal | verde | fixo |
   | Sem alimentação ou arranque que não chega ao `led_init()` | apagado | — |

## Alternativas consideradas

Transmissão (amarelo):

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Flag simples (`true` só durante o envio) | Um só campo | Um envio de poucos ms quase nunca se vê com polling de 50 ms |
| Número de mensagens pendentes (`> 0` = amarelo) | Segue o RF5′ à letra | Duas tarefas no mesmo contador; confunde-se com o do RF18 |
| Contador de envios (pulso quando o valor muda) | Nenhum envio fica por mostrar | Não mostra uma mensagem em voo há muito tempo |
| Flag + instante do início (`tx_start_us`) (escolhida) | Cor só com o estado e o tempo; tempo mínimo visível; distingue o envio lento; qualquer transporte | Dois campos que mudam juntos; com várias mensagens em voo só fica certa com uma de cada vez |

Erros (vermelho):

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Um campo de erro genérico (`bool error`) | Um só campo e um só setter | Um módulo pode apagar o erro de outro |
| Um `bool` por fonte (escolhida) | Cada módulo só escreve o seu; o LED escolhe o mais grave; o ecrã mostra todos | Cada fonte nova pede mais um campo e um setter |

## Consequências

- **Mais fácil:** o LED e o ecrã não dependem da telemetria nem do protocolo (RNF7); cada módulo só escreve o seu erro; a cor vem de uma função pura, fácil de testar. Em placa: amarelo fixo ~0,5 s em cada envio, sem piscar, e amarelo intermitente com o broker suspenso ~16 s ([evidências](../evidences/RF3/)); os níveis 30/4 confirmados em hardware ([vídeo](../evidences/RF3/sensor_desligado_led_ecra.mp4)).
- **Mais difícil:** a telemetria tem de limpar a flag em todos os caminhos (confirmação, falha, desconexão, timeout); cada fonte de erro nova pede mais um campo e um setter.
- **Limitações:** se a firmware bloquear, o LED fica com a última cor em vez de apagar (TODO: avaliar o task watchdog, que reinicia a placa); com várias mensagens em voo, a flag só está certa se a telemetria enviar uma de cada vez (stop-and-wait), senão o primeiro PUBACK apaga-a enquanto as outras esperam (TODO: decidir na telemetria).
- **Se os requisitos mudarem:** <!-- TIAGO: o original não tem esta secção (sugestão a partir do que lá está: uma fonte de erro nova acrescenta um campo e um setter, sem mexer nas outras) -->
```

---

## 2. Palavras

| | Palavras (`wc -w`) |
|---|---|
| Original (`docs/adr/0005-...md`) | 1831 |
| Resumido | 1418 (77 % do original) |

**Não chega à metade.** O original tem 717 palavras em tabelas e 1114 em texto. As tabelas ficaram inteiras ou quase (666 palavras), porque a dos campos não se podia tocar; o texto desceu de 1114 para 752 (68 %). Para ir mais longe era preciso encurtar a tabela das cores ou a das alternativas.

---

## 3. Tabela de rastreio

| Original | Onde ficou |
|---|---|
| Cabeçalho: Data, Estado, Requisitos | Igual |
| Contexto, §1 (LED com quatro estados, `system_status` do **ADR 0003**, polling, RNF7, faltam duas informações) | Contexto, condensado (referência ao ADR 0003 mantida) |
| Contexto, §2 (RF5′, "em voo", os dois problemas do LED) | Contexto, numa frase |
| Contexto, §3 (três fontes do vermelho; `sd_card_error` sem escritor) | Contexto, numa frase. Cortado: "arranque com valores por omissão" e "o vermelho nunca acendia" |
| Consequência "mais fácil": "Passar para CoAP não muda nada no LED" | **Cortada**: repete "não dependem do protocolo" |
| Contexto, Restrições (3) | Contexto, Restrições (as 3) |
| Decisão, parágrafo de abertura (flag, instante, um erro por fonte) | Ponto 1, negrito |
| Tabela "Contrato no `system_status`" (8 linhas) | Ponto 1, **inteira e sem alterações** (inclui "na remontagem (**ADR 0006**)") |
| "Os campos só se escrevem pelos setters, com o mutex..." | Ponto 1 |
| §"As leituras ainda não confirmadas (RF18) ficam em duas partes..." e §"...em dois sítios..." | Ponto 2 (os dois parágrafos diziam o mesmo; ficou um) |
| "Por agora o `Pend` mostra só a parte da RAM ... passa a ser a soma" | Ponto 2, mantido (ver aviso 1) |
| §`sd_losses` (dois parágrafos) | Ponto 3 |
| "Como o LED reage ao envio" (três casos, 300 e 500 ms) | Ponto 4, completo |
| "Com broker local, o PUBACK demora entre X e Y ms (TODO: medir)" | Ponto 4, itálico, como TODO. Cortado: o "entre X e Y ms", que nunca foi preenchido |
| "O LED consulta o estado a cada 50 ms ... ~10 leituras ... (TODO: confirmar os 300/500 ms)" | Ponto 4, itálico |
| "A telemetria só tem de cumprir a tabela ... Em CoAP ... (RFC 7252)" | Ponto 4 |
| Alternativas da transmissão (4 linhas) | Mantidas as 4, com as células encurtadas. Marquei a escolhida |
| Alternativas dos erros (2 linhas) | Mantidas as 2. Marquei a escolhida. Cortado: "(o sensor recupera e apaga o erro do SD)" e "o LED ... pode ter um padrão para cada erro" |
| Nenhuma alternativa cortada | — |
| Consequência "mais fácil" (3 itens) | Mais fácil, os 3 |
| Consequência "mais difícil": limpar a flag em todos os caminhos | Mais difícil |
| Consequência "mais difícil": cada fonte nova obriga a um campo e um setter | Mais difícil |
| Consequência "mais difícil": firmware bloqueada, LED com a última cor (TODO watchdog) | **Movida para Limitações** (o original não tinha a secção) |
| Consequência "mais difícil": várias mensagens em voo, stop-and-wait (TODO) | **Movida para Limitações** |
| "Mapeamento de cores e padrões": prioridades | Ponto 5, negrito. **Passou das Consequências para a Decisão**: é uma decisão, não uma consequência |
| "Mapeamento": provisionamento com flashes vermelhos (2,4 s, 200 ms), pausas em azul fraco | Ponto 5 |
| Tabela das cores e padrões (10 linhas) | Ponto 5, inteira |
| "A intermitência alterna entre ... `LED_LEVEL_STRONG`, `LED_LEVEL_WEAK` ... nunca apaga" | Ponto 5 |
| "Reservámos o LED apagado ... Os valores (30/4) foram confirmados em hardware (evidência)" | Ponto 5, itálico; o 30/4 e o link do vídeo estão no ponto 5 e nas Consequências |
| (não existia) "Se os requisitos mudarem" | **Marcador para o Tiago**, com uma sugestão tirada do próprio original |
| (não existia) números dos testes | **Novo**, nas Consequências: ~0,5 s por envio e intermitente com o broker suspenso ~16 s. Vêm do registo dos testes, não do ADR original |

---

## 4. Avisos

1. **O ponto 2 diz que o `Pend` mostra só a parte da RAM.** Já não é verdade: o ecrã e o payload mostram a soma da RAM e do cartão desde o lote 2 da telemetria (a linha RF18 do README diz isso). Não mudei o texto, porque a regra é não mudar decisões; mas aplicado assim, o ADR fica a contradizer o README. Precisa de uma decisão tua (corrigir a frase ou uma nota "Atualização").
2. **A linha `sd_card_error` da tabela cita o ADR 0006 e uma "verificação a cada 5 s".** O ADR 0006 foi substituído pelo 0007, que acabou com a verificação periódica. A tabela ficou inteira como pediste; a referência ao 0006 serve a análise de impacto, mas o conteúdo está desatualizado.
3. **Os dois TODO de medição continuam abertos no texto** (latência do PUBACK; 300/500 ms). O teste em placa confirmou o comportamento (fixo num envio normal, intermitente com o broker parado), não os valores.
4. **Os dois TODO das limitações** (task watchdog; stop-and-wait) parecem resolvidos na prática: a telemetria envia uma amostra de cada vez e espera pela confirmação (ADR 0009 e ADR 0010). Não os tirei.
5. **Um marcador por preencher:** "Se os requisitos mudarem", que o original não tem. Enquanto lá estiver, o resumo não pode ser aplicado nem commitado.
6. **Mudei a estrutura num sítio:** o mapeamento de cores saiu das Consequências e passou para a Decisão (ponto 5). O conteúdo é o mesmo.
