# ADR 0007 resumido — proposta (NÃO aplicada)

Três partes: (1) o texto resumido, (2) palavras antes e depois, (3) tabela de rastreio. No fim, os avisos sobre o que o original diz e já não bate com o repo, e o que ficou por decidir.

---

## 1. Texto resumido

```markdown
# ADR-0007: Deteção e remontagem do cartão microSD pelo `sd_card`

- **Data:** 2026-12-04
- **Estado:** proposto
- **Requisitos relacionados:** RF2, RF3, RF4, RF10, RNF2, RNF8
- **Substitui:** [ADR-0006](0006-remontagem-do-cartao-sd.md)

## Contexto

No ADR 0006, os escritores (`sd_datalog` e `sd_oplog`) detetavam a falha do cartão numa escrita e pediam a remontagem. Os testes em placa mostraram que não funciona: com o cartão fora o `fclose` devolve 0 e a amostra perdia-se sem registo; a deteção dependia de uma corrida entre o timeout de 5000 ms e um período igual (0 deteções em 5); e o `config.json` não era relido depois de uma remontagem (B1).

Restrições: o breakout não tem pino de deteção, e com o cartão montado não pode haver verificações periódicas (RNF8).

## Decisão

1. **Depois de cada escrita, o escritor chama `sd_card_check()` (CMD13), e qualquer falha conta como "cartão em falta".** Verificam-se todos os retornos (`fopen`, `fseek`, `ftell`, `fprintf`, `fclose`). Os três escritores (`sd_datalog`, `sd_oplog` e o `save_to_sd` do `config`) seguram o lock do `sd_card` (`sd_card_lock()`/`sd_card_unlock()`) do `fopen` ao CMD13; a tarefa do `sd_card` toma-o antes de desmontar; o `sd_card_report_failure()` chama-se depois de o libertar. *O `fclose` devolveu 0 com o cartão fora, e com o lock nunca se desmonta com um ficheiro aberto.*
2. **Os escritores deixam de remontar: numa falha chamam só `sd_card_report_failure()`.** O `sd_card` é o único dono do estado do cartão; saem o `sd_card_remount` e o `SD_REMOUNT_RETRY_MS`. *Dois escritores disputavam a remontagem e o estado ficava espalhado.*
3. **O `sd_card` tem uma tarefa própria, bloqueada sem timeout com o cartão montado.** Numa falha desmonta, põe o `sd_card_error` a true, avisa "removido" e tenta montar a cada 5000 ms; ao conseguir, põe-no a false e avisa "montado". *Bloqueada não gasta CPU (RNF8); montar demora centenas de ms, e num callback do `esp_timer` atrasava os outros temporizadores.*
4. **Dois eventos, "removido" e "montado", com um registo de callbacks (máximo 4).** Os callbacks são curtos e correm na tarefa do `sd_card`; subscrevem o `display` (repõe o ecrã), o `config` (ponto 6) e o `sd_datalog` (ponto 5). <!-- TIAGO: porquê (o original não justifica os eventos) -->
5. **Com o cartão em falta, o `sd_datalog` conta as amostras não escritas e regista-as no oplog quando ele volta** ("N amostras não escritas no cartão entre <t1> e <t2> ms"). O `sd_oplog` descarta as entradas e regista quantas descartou. É provisório: o buffer em RAM fica para o RF4′/RF17. *Guardar as amostras em RAM pedia mais memória e a mesma fila do RF4′/RF17.*
6. **No "montado", o `config` reinicia o nó (B1) se estiver nos valores por omissão (`using_defaults`), nenhum `config_set_*` tiver mudado a config em RAM (`ram_changed`, mesmo que a gravação falhe) e o `config.json` existir (só um `stat`).** Regista antes no oplog "B1: config.json encontrado, a reiniciar"; a config é aplicada pelo `config_init` do arranque, com o UUID do BLE e a saída do provisionamento. Um ficheiro inválido deixa o arranque seguinte nos valores por omissão. O "montado" só é emitido pela tarefa, nunca pela montagem do arranque, por isso não há ciclo de reinícios. *Reler sempre o ficheiro podia apagar uma config feita por BLE ainda não guardada, e o UUID e o provisionamento não se aplicam sem reiniciar.*

## Alternativas consideradas

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Manter o ADR 0006 e corrigir só os tempos | Mudança mínima | Continua a corrida de tempos; não resolve o `fclose` que devolve 0 |
| Verificação periódica do cartão | Deteção rápida | Acorda o CPU com o cartão montado (RNF8) |
| Pino de deteção do cartão (CD) | Deteção imediata | O breakout não tem esse pino |
| Só os retornos do stdio, sem CMD13 | Sem comandos extra | O `fclose` devolveu 0 com o cartão fora |
| Cada escritor continua a remontar (ADR 0006) | Sem tarefa nova | Dois escritores a disputar a remontagem |
| `esp_timer` para tentar montar | Não cria tarefa | Montar é lento e bloqueia a tarefa dos temporizadores |
| Amostras da ausência em RAM | Não perde amostras | Mais memória; fica para o RF4′/RF17 |
| Ir buscar as amostras ao servidor | Cópia local completa | O MQTT não guarda histórico; protocolo novo |
| B1: reler sempre o `config.json` | Mais simples | Podia apagar uma config feita por BLE |

## Consequências

- **Mais fácil:** a deteção não depende de tempos; um só dono do estado do cartão; nenhuma amostra se perde sem registo; o nó recupera a config quando o cartão entra depois do arranque. Em placa: deteção na escrita seguinte em 6/6 e 3/3 remoções (períodos de 5 s e 60 s) e, em 18 ciclos, 44 amostras não escritas no oplog para 44 linhas em falta no `datalog.csv`, sem reinícios ([evidências](../evidences/RF2/remontagem/)).
- **Mais difícil:** mais uma tarefa e uma stack para medir; um CMD13 por escrita; callbacks curtos, na tarefa do `sd_card`; a ordem de arranque importa: o `sd_card_start()` é a última chamada do `app_main`, depois de todos os registos de callbacks, e o `config` regista-se antes do `return` sem cartão do `config_init`.
- **Limitações:** as amostras da ausência continuam a perder-se até ao RF4′/RF17.
- **Se os requisitos mudarem:** se o RF4′/RF17 exigir que nada se perca, entra um buffer em RAM no lugar da contagem (ponto 5).
```

---

## 2. Palavras

| | Palavras (`wc -w`) |
|---|---|
| Original (`docs/adr/0007-...md`) | 1226 |
| Resumido | 884 (72 % do original) |

**Não chega à metade (72 %).** Para descer mais é preciso cortar coisas que as regras protegem. O que ainda pode sair, por ordem de menor perda, se o quiseres:

| Corte possível | Palavras |
|---|---|
| Ponto 6: a frase do oplog ("B1: config.json encontrado, a reiniciar") e a do ficheiro inválido | ~25 |
| Ponto 1: a lista dos cinco retornos e os nomes `sd_card_lock()`/`sd_card_unlock()` | ~15 |
| Alternativas: "ir buscar as amostras ao servidor" e "pino CD" (ficam 7 linhas) | ~35 |
| Consequências: a frase da ordem de arranque (`sd_card_start()` no fim do `app_main`) | ~35 |

Com os quatro fica em cerca de 770 palavras (63 %).

---

## 3. Tabela de rastreio

| Original | Onde ficou |
|---|---|
| Cabeçalho: Data, Estado, Requisitos, **Substitui ADR-0006** | Igual |
| Contexto, 1.º parágrafo (como era no ADR 0006) | Contexto, 1.ª frase |
| Contexto, ponto 1 (`fseek` -1, `fprintf` no buffer, `fclose` 0, `write_sample` devolve `ESP_OK`) | Contexto: fica o `fclose` a devolver 0 e a amostra perdida sem registo. Cortado: o `fseek` -1, o `fprintf` no buffer e o nome `write_sample` (pormenor do código antigo) |
| Contexto, ponto 2 (corrida de tempos, ~20 ms, 0/5, cartão não remontado até ao reboot) | Contexto, condensado (fica o 0/5). Cortado: os ~20 ms e o "até ao reboot" |
| Contexto, ponto 3 (`SD_REMOUNT_RETRY_MS` = 5000, tentativas a 4,95 s recusadas) | **Cortado** do Contexto: é o pormenor de um mecanismo que a decisão 2 retira (o nome `SD_REMOUNT_RETRY_MS` continua no ponto 2) |
| Contexto, ponto 4 (`config.json` não relido, B1) | Contexto, condensado |
| Contexto, linha "Evidência: `planeamento/logs/s6_diag_sd_remocao.log` e o teste H.3" | **Cortado**: aponta para um ficheiro que não está no repo e usa um ID de teste local. O link para as evidências passou para as Consequências |
| Contexto, última frase (o ADR 0006 assumia um erro que não acontece) | **Cortada**: repete o que a frase do `fclose` já diz |
| (não existia) Restrições | **Novo parágrafo**, feito só com factos das alternativas do original (sem pino CD; RNF8) |
| Decisão 1 (CMD13, todos os retornos, lock dos três escritores, `report_failure` depois do lock) | Ponto 1, completo |
| Decisão 2 (escritores não remontam; saem `sd_card_remount` e `SD_REMOUNT_RETRY_MS`) | Ponto 2, completo |
| Decisão 3 (tarefa própria, 5000 ms, `sd_card_error`, eventos) | Ponto 3, completo |
| Decisão 4 (dois eventos, máximo 4 callbacks, subscritores) | Ponto 4, completo. **Sem itálico**: o original não justifica os eventos (marcador para o Tiago) |
| Decisão 5 (contagem das amostras, linha do oplog, `sd_oplog` descarta, provisória) | Ponto 5, completo |
| Decisão 6 (B1: três condições, oplog, `config_init`, ficheiro inválido, sem ciclo de reinícios) | Ponto 6, completo. Cortado: "sem ler nem validar" e "posta a true em qualquer set" |
| Parágrafo depois das decisões (porque uma tarefa e não o `esp_timer`) | Itálico do ponto 3. Cortado: "usa o SPI", "mais stack" e "com o B1, lê JSON" (o B1 faz só um `stat`) |
| Alternativa: manter o ADR 0006 e corrigir os tempos | Mantida (referência ao ADR 0006) |
| Alternativa: verificação periódica | Mantida |
| Alternativa: pino CD | Mantida |
| Alternativa: só os retornos do stdio | Mantida |
| Alternativa: cada escritor continua a remontar (ADR 0006) | Mantida (referência ao ADR 0006) |
| Alternativa: `esp_timer` | Mantida |
| Alternativa: amostras em RAM com prazo de validade | Mantida |
| Alternativa: ir buscar as amostras ao servidor | Mantida, sem "o nó passava a depender do servidor" |
| Alternativa: B1 a reler sempre o `config.json` | Mantida |
| Alternativa: B1 aplicado pelos `config_set_*` | **Cortada**: pormenor de implementação do B1. A razão que interessa (o reinício) está no itálico do ponto 6 |
| Alternativa: B1 aplicado como no `config_init` (troca da cfg + `notify`) | **Cortada**: pormenor de implementação do B1. A parte "o UUID do BLE e o provisionamento não se aplicam sem reiniciar" está no itálico do ponto 6; a parte "leitura e cJSON na tarefa do sd_card (stack)" perde-se |
| Consequência "mais fácil" (4 itens) | Mais fácil, os 4 |
| Consequência "mais difícil": mais uma tarefa e stack | Mais difícil |
| Consequência "mais difícil": um CMD13 por escrita | Mais difícil |
| Consequência "mais difícil": callbacks curtos na tarefa do `sd_card` | Mais difícil |
| Consequência "mais difícil": as amostras da ausência perdem-se até ao RF4′/RF17 | **Movida para Limitações** (o original não tinha a secção) |
| Consequência "mais difícil": ordem de arranque (`sd_card_start()` no fim do `app_main`) | Mais difícil, completa |
| "Se os requisitos mudarem": buffer em RAM no lugar da contagem | Igual |
| (não existia) números dos testes | **Novo**, nas Consequências: 6/6, 3/3, 18 ciclos, 44 = 44, sem reinícios. Vêm do registo dos testes, não do ADR original |

---

## 4. Avisos

1. **O ponto 5 e a limitação já foram ultrapassados pelo ADR 0009.** O original diz que a contagem é provisória e que o buffer fica para o RF4′/RF17; o ADR 0009 fez a fila no cartão e a fila em RAM para o cartão em falta. Não mudei o texto (a regra é não mudar decisões nem limitações), mas o ADR 0007 não tem nenhuma referência ao 0009. Para a análise de impacto da v2, uma linha "Atualização: ver ADR 0009" resolve; é decisão tua.
2. **O original cita um ficheiro local e um ID de teste local** (`planeamento/logs/...` e "teste H.3"). Tirei os dois no resumo.
3. **Os nomes dos ficheiros em `docs/evidences/RF2/remontagem/` ainda têm IDs locais** (`H.1.log`…). Mudam de nome no fecho; o link do resumo é para a pasta, por isso não parte.
4. **Marcador por preencher no ponto 4.** Enquanto lá estiver, o resumo não pode ser aplicado nem commitado.
5. **Verificar antes de aplicar:** não confirmei no código atual o "máximo 4" callbacks nem a ordem do `sd_card_start()` no `app_main`; copiei-os do original.
