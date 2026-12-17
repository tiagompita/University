# Revisão final com o council (09/12) — para a app analisar

Nada da fase 3 foi aplicado. A app decide; o Tiago aprova por número (ex.: "aprovo C1-C5, D1-D9").

## 0. Fase 0 (feita)
- RNF8 sem as marcas → b0d3522. Evidência RF9/log-sem-valores, ligada na linha do RF9 → 7eb9c9e.
- RF16 falhas medidas com a placa (firmware 0d9550c, leituras a 60 s, servidor parado 3 min, 09/12 22:23-23:05) → 6625b4c, RF16 "validado":

  | | 1.ª entrega depois de o servidor voltar | Leituras entregues (por ordem, 0 perdas, 0 duplicados, boot_id igual) |
  |---|---|---|
  | mqtt | 6 s | 7 (92304-92310) |
  | ws | 13 s | 7 (92315-92321) |
  | coap | 8,5 s | 9 (92324-92332) |
  | coaps | 18,5 s (sessão DTLS nova às 22:59:34, 85 ms) | 9 (92336-92344) |

  Evidência em docs/evidences/RF16/falhas/ (check 0). A placa voltou a mqtt 60 s.
- NÃO aplicado: exemplo sdcard/config.json com `"uri": ""`. O parser recusa (config.c:313: `if (!uri_scheme_ok(out->uri)) goto fim;`) → o config.json do exemplo ficaria inválido (valores por omissão, LED vermelho). Opções em D28.
- Push pendente (do Tiago): 4d3e063, 9462c5c, 289a6b9, 0d9550c, 7626693, b0d3522, 7eb9c9e, 6625b4c e a tag rnf8-medido. HEAD 6625b4c.

## Decisões pedidas à app
1. Que itens C (código) aplicar esta noite. Se algum firmware mudar: build de raiz nas 3 configurações, flash, testes afetados e ensaio de 1 h no USB.
2. D1: estado do RNF8 — A "funcional" / B "validado" (a frase aprovada fica na descrição em ambos).
3. D2: estado do RF19 — "funcional" com a limitação?
4. D28: URI do exemplo — A URI local de exemplo + nota no README / B o parser aceitar URI vazio.
5. D24: renomear os 111 ficheiros com IDs locais (um commit de git mv) ou só os IDs no texto.
6. Log da semana 6: pelo v1 §3.1 já conta como nula; escrever com nota de atraso ou não escrever (não há semana 7: o enunciado fala em seis semanas).
7. Histórico git com SSID/BSSID (C3-1): aceitar (repo privado) ou mudar o nome da rede; não reescrever.
8. Oplog sem campo de versão (v1 §2.1.3): defender oralmente ou acrescentar.

---

15 agentes (5 papéis × 3 rondas) + 3 céticos. Só entra aqui o que o cético confirmou com prova.
Repo em 7eb9c9e (a revisão; depois disso só entrou o 6625b4c, docs).

## C. Código (bugs provados)

### C1. Build `sdkconfig.nopower` partido — importante
- Prova: build de raiz de 7eb9c9e com `sdkconfig.defaults;sdkconfig.nopower` → `main.c:177 unknown type name 'esp_event_base_t'`, `main.c:282 'IP_EVENT' undeclared` (entrou em 8719864).
- Rascunho, `main/main.c` SUBSTITUI as linhas 33-38:
```c
#include "esp_event.h"
#include "esp_netif.h"

#if CONFIG_ECONODE_POWER_SAVE
#include "esp_pm.h"
#include "driver/gpio.h"
#endif
```
- Impacto: nenhum no binário entregue (as duas linhas já estavam lá com POWER_SAVE=y). Build de raiz nas 3 configurações.

### C2. A telemetria lê o cartão periodicamente (v2 §5) — importante
- Enunciado v2 §5: "A tarefa responsável pelo envio de telemetria não deve consultar periodicamente o estado da fila persistente."
- Prova: telemetry.c:1780-1790 acorda de 1 s / 100 ms (CoAP) ou 200 ms (janela); cada volta chama `tx_next` → `sd_datalog_queue_peek` → `queue_find_head`, que com a fila vazia faz `fopen`+`fseek` do datalog.csv (sd_datalog.c:603-607). Não há atalho para "0 pendentes".
- Rascunho, `components/sd_datalog/sd_datalog.c`, em `sd_datalog_queue_peek` SUBSTITUI
  `if (err == ESP_OK) err = queue_find_head();` por:
```c
    // sem pendentes nao ha nada para ler: o cartao so e lido quando ha registos na fila (v2 §5)
    if ((err == ESP_OK) && !head_valid && pending_known && (queue_pending == 0)) {
        err = ESP_ERR_NOT_FOUND;
    }
    if (err == ESP_OK) err = queue_find_head();
```
- Limite honesto: a tarefa continua a acordar para o CoAP (Observe, novas tentativas) e para a janela, mas já não lê o cartão sem pendentes; a sinalização dos pendentes continua a ser a task notification do `on_sample`. O cumprimento à letra (escoar a fila só depois de uma notificação) mexe nas novas tentativas do CoAP: não proponho a esta hora.
- Impacto: menos SPI por janela (energia igual ou menor; o RNF8 medido não muda, já é de outro binário). Teste: RF17 curto (broker parado 3 min) e ensaio de 1 h.

### C3. O SSID aparece na consola série (RNF6′) — importante
- Prova: o driver do IDF escreve `wifi:connected with <SSID>` em cada ligação (118 linhas nas evidências, só tapadas pelo evid_filter); não há `esp_log_level_set` no repo; README:110 dá o RNF6′ ("qualquer interface") como validado.
- Rascunho, `main/main.c`, NOVO logo antes de `err = wifi_manager_init();` (fica fora do código do Dinis):
```c
    // o driver do Wi-Fi escreve o nome da rede em cada ligacao: so avisos e erros (RNF6')
    esp_log_level_set("wifi", ESP_LOG_WARN);
```
- Impacto: as linhas `wifi:` de nível INFO (estado, desassociação) deixam de aparecer na consola. Teste: captura de arranque, `grep -c "connected with"` = 0.

### C4. O ecrã de arranque não mostra a base dos tópicos (v1 §2.1.3) — importante
- Enunciado v1: node_id, base dos tópicos e UUID "devem constar do ficheiro de configuração e ser apresentados no ecrã TFT durante o arranque".
- Prova: `show_boot` (display.c:568-586) só desenha NODE, UUID e a versão.
- Rascunho, `components/display/display.c`, em `show_boot`:
  NOVO na lista de variáveis: `char     topic[CONFIG_TOPIC_MAX];`
  NOVO antes de `draw_text(132, 69, ...FW_VERSION)`:
```c
    draw_text(3, 69, 1, COLOR_GREEN, COLOR_BLACK, "TOPIC");
    if (config_get_topic_base(topic, sizeof(topic)) == ESP_OK) {
        draw_text(36, 69, 1, COLOR_WHITE, COLOR_BLACK, topic);
    }
```
  ("econode/1019/" = 13 car. × 6 px = 78 px, de x 36 a 114; a versão está em x 132.)
- Impacto: foto nova do ecrã de arranque (ação tua, 1 foto).

### C5. A janela do Wi-Fi não fecha com o cartão fora e registos por entregar — importante (energia)
- Prova: `window_should_close` (telemetry.c:1715) usa `pending_total()`, que soma o `queue_pending` do cartão; com o cartão fora esse número fica congelado (sd_datalog.c:265-272) → janela aberta e rádio ligado até o cartão voltar.
- Rascunho, `components/telemetry/telemetry.c`:
  NOVO depois de `pending_total()`:
```c
// o que a janela ainda tem para enviar: o cartao so conta montado, fora o numero fica parado
static bool window_has_work(void)
{
    uint32_t sd = 0;

    if (telemetry_get_pending_count() > 0) {
        return true;
    }
    if (!sd_card_is_mounted()) {
        return false;
    }
    if (sd_datalog_queue_pending(&sd) != ESP_OK) {
        return false;
    }
    return sd > 0;
}
```
  SUBSTITUI em `window_should_close`: `(s_transport_connected && (pending_total() > 0))` por `(s_transport_connected && window_has_work())`.
- Teste (ação tua, curta): broker parado, 1 leitura no cartão, tirar o cartão, broker de volta → "Janela Wi-Fi fechada" na consola.

### C6. Caminho CoAP com "//" quando o URI não tem caminho — menor
- Prova: `docs/evidences/RF10/pos-merge/Z2_coap_e_rf10_serie.log:259` `path=/econode/1019//telemetry`; telemetry.c:1199 não tira a barra final (o MQTT usa `topic_for`, :435).
- Rascunho, telemetry.c, SUBSTITUI o `else { ... }` do caminho por omissão:
```c
    } else {
        // caminho por omissao: base dos topicos mais "telemetry", com ou sem '/' no fim da base
        (void)topic_for("telemetry", s_coap_target_path, sizeof(s_coap_target_path));
    }
```
- Teste: `coap://192.168.1.207:5683` sem caminho → o servidor de teste mostra `path=/econode/1019/telemetry`.

### C7. Corrida reversão × confirmação perto dos 60 s — menor
- Prova: se o `window_expired` corre antes do `service_link_confirmed`, este limpa `s_cfg_changed` sem a janela ativa: perde-se o "reverted" e fica um `last_revert` antigo que gera um "reverted" falso na alteração seguinte (telemetry.c:1612-1616, remote_config.c:386-395).
- Rascunho, telemetry.c `service_link_confirmed`, SUBSTITUI `s_cfg_changed = false;` por:
```c
    // so a confirmacao da janela responde aos avisos; uma reversao que chegou antes sai no eco seguinte
    if (was_window) {
        s_cfg_changed = false;
    }
```
- Teste: não reproduzível de forma curta; build + ensaio de 1 h.

### C7b. Ecos config/status fora de ordem — menor (visto ao vivo hoje às 23:06)
- Ao voltar de coaps para mqtt chegou "ok" (counter novo, mqtt) e logo a seguir "ok" counter 0 com o URI coaps (o eco adiado do tempo do CoAP). Causa: `service_link_confirmed` corre antes do `service_remote_config`, que liberta o `s_status_deferred` (telemetry.c:1593-1650). O dashboard ignora counter 0 (app.js:611): cosmético. Proposta: não corrigir; para a defesa.

### Não corrigir no código (documentar)
- C8. Em `coap://`/`coaps://`, uma mudança de SSID/password (BLE ou POST /config) nunca é confirmada e reverte aos 60 s (on_config_changed só recarrega para URI/PSK; `s_coap_acked` já está a true). A correção segura (repor a confirmação no GOT_IP seguinte) não é de uma linha. Proposta: limitação no README + ADR 0008 (Atualização) com "TODO: confirmar em hardware".
- C9. Segredos em claro: o `config/set` por MQTT leva `wifi_password`/`dtls_psk` em claro (HMAC só autentica), e em `coaps://` o servidor `/config` do nó é UDP sem DTLS (telemetry.c:1112). Proposta: limitação no README, ADR 0008 e dashboard/README (usar broker local/TLS; segredos de preferência por BLE).
- C10. Mudar o período só tem efeito no fim do período em curso (sensor.c:265-275). Uma linha nas limitações.
- C11. Comentários errados: display.c:705-707 (o potenciómetro é lido às escuras) e wifi_manager.c:90 ("WPA/WPA2/WPA3", o limiar exclui o WPA; código do Dinis → PARA O DINIS).

## D. Documentação e evidências

### Importantes
- D1. RNF8: "cumprido só com…" não é estado admitido (v1 §3.2: não iniciado, em curso, funcional, validado). Proposta: "funcional" e a frase aprovada fica na descrição. (Colide com a redação aprovada hoje na app: decidir A = funcional / B = validado com a ressalva.)
- D2. RF19 "validado" mas o `battery_pct` é sempre 100 (ble_service.c:339-343). Proposta: "funcional" + limitação "alimentação USB/5 V, nível fixo a 100 %, sem medição".
- D3. RNF6′: a evidência ligada (RF7p/merge-rnf8/) mostra ecos com `"wifi_ssid":"<rede>"` (antes de 95d991b). Proposta: ligar `RF7p/pos-merge/err_busy_dois_pedidos.txt` (eco sem SSID) e juntar a saída do `evid_filter check` (0 ficheiros) como prova das "0 ocorrências".
- D4. analise-impacto.md:66 diz que a gestão de energia "ainda não está feita". Vai na secção datada "O que mudou face a esta análise (09/12)" que pediste.
- D5. Energia do RF16 (0,74/0,60/0,64 J, os 4 valores sem janela, 55 mJ) sem ficheiro em docs/evidences. Proposta: `docs/evidences/RF16/energia/` com os resumo.json e o energia_por_leitura_janela.txt (filtrados, check 0).
- D6. README:85 cita a resistência de 4 h 54 min (f03e2c1: sem SNTP, sem janela, sem poupança) para a fila. Proposta: dizer o firmware e juntar o ensaio de 4 h de hoje com a janela (seq 91129-91369, boot_id 8811, 0 pânicos) como evidência do binário final.
- D7. RF6 "validado" com evidências de 03/12, antes das metades do potenciómetro. Proposta: juntar `Z6_pot_metades_serie.log` (filtrado) como `RF6/metades-do-potenciometro/`.
- D8. RF8: a imagem `RF8-RF9-nrfconnect-v1.0.png` foi substituída em 7e454cd (agora com valores reais, NOT BONDED); o índice das evidências ainda a descreve "a 0,00". Proposta: repor a original (494ef22), guardar a nova como `RF8/nrfconnect-ess-valores.png` e ligar o RF8 a ela e a `RF8/merge-rnf8/`.
- D9. IP reutilizado sem DHCP durante 60 ligações (wifi_manager.c:27,116-127) não está documentado. Uma linha em arquitetura-v2 + limitação (risco de conflito se o router reatribuir).

### Menores (texto)
- D10. arquitetura-v2.md:12 e :37 começam a meio de frase.
- D11. ADR 0008:20 "Por MQTT o err_busy não se observa": falso (há o err_busy do pedido em espera) → Atualização.
- D12. ADR 0010:62 ("fica por medir", "dorme até ser acordada") e :9 ("o watchdog reiniciou o nó"; o TWDT está sem pânico) → Atualização.
- D13. rf16-transportes: "6 atrasadas" → 3 (90809-90811); "~180 ms no servidor" → ~200 ms (captura coaps_pacotes.txt); "~65 s" → ~64 s (61 a 65); payload 206-209 vs 210 B do WS (explicar).
- D14. README:81 "±10 ms": o 1.º intervalo depois do arranque é 59 896 ms → "a partir da 2.ª leitura".
- D15. RNF8/v1/README.md:73 "mesma montagem": a v1 não tinha os condensadores → listar as diferenças.
- D16. RNF8/v2/README.md:56-57: explicar 10,6 mA (mediana) vs 11,53 mA (média sem leituras).
- D17. Limitações: sem cartão, as amostras na RAM perdem-se num reinício (ADR 0009:37).
- D18. dashboard/README.md :30 (subscreve `<base>/#`) e :95 (casos sem `config`: err_busy MQTT, err_validation com counter 0).
- D19. RF9p/README.md:5 "falta o emparelhamento real" (já está em merge-rnf8).
- D20. RF17/fila-do-cartao/README.md e RF4p/README.md dizem que os logs vêm sem MAC (têm o MAC da placa) → retirar a frase.
- D21. resistencia/README.md:14 "49 ms de atraso" → adiantou 49 ms; RF17/fila-do-cartao: explicar o reinício do ensaio 3 (seq 32995→33000).
- D22. RF7p/L.10 e L.12 têm dumps de task_wdt de um bug corrigido depois → nota num README da pasta.
- D23. docs/evidences/README.md:3 ("as pastas têm README") é falso para 32 pastas; 29 ficheiros órfãos (RF8/merge-rnf8, RF10/pos-merge, RF9/T7, RNF8/T4, RNF8/v2-preliminar, RF14/merge-rnf8 e pos-merge, RF3/merge-rnf8, RF7/juncao_ble, RF7p/pos-merge). Proposta: índice requisito → pasta → o que prova, e ligar os órfãos.
- D24. IDs locais: no texto (rf16 D4/T1-T3, RNF8 v2 D4/D4b/D5, "bloco N/O", RF18 M.x, Kconfig/CMake/sdkconfig.powercut "bloco N do TESTES_HW") e em 111 nomes de ficheiro (+ pastas merge-rnf8/pos-merge). Proposta: renomear num só commit (git mv) com a tabela do auditor; só o RF18/README cita nomes.
- D25. analise-impacto.md:33 soma 32 h sem o §5 (6 h).
- D26. Variantes `sdkconfig.nowindow/nopower/powercut` não referidas no README; formato do JSON de telemetria não documentado.
- D27. Foto RF2/remontagem/H.2_montagem.jpg com 4032×3024 (1,8 MB) → comprimir.
- D28. Exemplo `sdcard/config.json` (FASE 0): o parser recusa `"uri": ""` (config.c:313) → o exemplo deixaria o nó em valores por omissão. Opções: A = URI de exemplo local `mqtt://192.168.1.10:1883` + nota no README "configurar o URI"; B = o parser aceitar URI vazio (1 linha em config.c:313).

## Refutados pelo cético
- dashboard/README "não usa crypto.subtle" (refere-se ao hmac.js; o app.js está documentado).
- ADR 0003 UUID derivado (o enunciado exige o campo no ficheiro; fix_uuid está certo).
- display.c:134 (o duty mínimo de 1/1023 está certo).
- main.c:277 ramo morto (o wifi_manager_init devolve erros por outras vias).
- "ADR 0007" na semana 5 (nessa tag não existia o 0007; foi renumerado depois).
- IDs locais como infração (não é regra do enunciado; é limpeza).

## Para a defesa (sem alteração)
- Logs: semana 3 entregue 94 s depois da meia-noite de sexta; semana 4 a 23/11 (prazo 20/11). Semana 6 (27/11-04/12) em falta: pelo v1 §3.1 conta como nula; uma entrada agora não é proibida, mas deve dizer que foi fora do prazo. O enunciado fala em seis semanas (não há semana 7).
- Histórico git: SSID e BSSID reais em 14 commits de evidências (77c3d47…a52a8ad), limpos em a3f1f1b, já no remoto. Não reescrever (parte as tags); se quiseres, mudar o nome da rede.
- Contribuições: Tiago ~232 commits vs Dinis ~33; o Dinis vai ser testado no telemetry/wifi_manager.
- Log da semana 3 atribui o idf_component.yml ao 126036 (commits do 120152).
- Oplog sem campo de versão (v1 §2.1.3 pede versão em "registos no cartão"): decidir se se defende (o datalog tem `version`).
- NVS e flash sem cifra; credenciais em texto no config.json do cartão (exigido pelo RF7′/RF15).
- task_wdt sem pânico; ISR do BOOT fora da IRAM; prioridades telemetria 6 vs cartão 7.
- 3,4× mais bytes no MQTT com janela e ainda assim o escolhido; CoAP gasta menos por leitura.
- Stack da tarefa NimBLE (4096 B) com escrita no cartão dentro do callback: não medido.
- SD_CARD_MAX_CALLBACKS = 5, todos ocupados.

## Pontos fortes (para a defesa)
- Escrita atómica do config.json e do queue.idx com recuperação em cada ponto de corte; 50 cortes reais, 50 válidos.
- seq monótono por blocos na NVS; entrega por ordem, no máximo um duplicado.
- RF9′ bem fechado (SC sem legacy, passkey no TFT, escritas só cifradas+autenticadas, segredos sem READ).
- HMAC verificado antes do parse, em tempo constante, contador na NVS antes de aplicar.
- 111 links sem nenhum partido; ~60 números conferidos com os brutos; medido e estimado separados.
