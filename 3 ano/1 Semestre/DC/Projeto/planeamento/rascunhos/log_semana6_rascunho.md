# Rascunho factual do log da semana 6 (o texto final e o commit "log: semana 6" são do Tiago)

Fonte: git log de 27/11 a 10/12 (Tiago ~195 commits, Dinis 21), evidências e ADR. Marcas `<!-- -->` = a confirmar ou escrever por vocês.
Atualizado a 10/12 de manhã, com a correção do C8 e os testes da noite e da manhã.

---

### Semana 6 (27/11 a 10/12)

**Requisitos trabalhados:** RF2, RF3, RF4′, RF5, RF5′, RF6, RF7′, RF9, RF9′, RF10, RF11, RF12, RF13, RF14, RF15, RF16, RF17, RF18, RF19, RNF6′, RNF8

**Trabalho realizado.** Fila persistente das leituras no cartão (`sd_datalog`, cursor no `queue.idx` com gravação atómica) e `seq` contínuo entre arranques, reservado na NVS em blocos de 100 (RF17); registo v2 no cartão com `utc`, `uptime_ms` e `boot_id` (RF4′), com hora por SNTP. A telemetria envia por ordem de `seq` entre a fila em RAM e a do cartão, e o ecrã mostra os pendentes e as perdas no cartão (RF18). 126036 acrescentou o transporte CoAP com CON e recurso observável (RF12–RF14), o `coaps://` com DTLS PSK (RF15), o nível da fonte no payload e no Battery Service (RF19) e o emparelhamento BLE LE Secure Connections com passkey e bonds em NVS (RF9′). Configuração remota pelo canal de telemetria (RF7′): `config/set` em MQTT e `POST /config` em CoAP, autenticados com HMAC-SHA256 e contador anti-replay, validação de todos os campos, gravação atómica do `config.json` (ficheiro temporário, `fsync`, `rename`) e reversão automática ao fim de 60 s se a nova rede não ligar. Dashboard web em tempo real por MQTT sobre WebSocket (RF5), com o formulário de configuração assinado. Gestão de energia (RF11, RNF8): light sleep automático, Wi-Fi em poupança, anúncio BLE a 1 s, luz de fundo que apaga ao fim de 30 s na metade de baixo do potenciómetro e janela do Wi-Fi por leitura em `mqtt://`/`ws://`, com sessão MQTT persistente. Comparação entre transportes (RF16) com bytes por leitura medidos numa captura de rede, falhas medidas nos quatro transportes e energia por leitura medida. Revisão final de todo o repositório antes da entrega e correção do que foi encontrado: nome da rede fora da consola, base dos tópicos lida no arranque, janela do Wi-Fi que fecha com o cartão fora, versão do formato no oplog, caminho CoAP por omissão e confirmação de uma alteração de SSID/password com o nó em CoAP. Estados dos requisitos revistos contra as evidências: RF4′, RF5′, RF7′, RF11 a RF15, RF17 e RF18 passaram a validados; RF19 e RNF8 ficam funcionais. <!-- confirmar -->

**Decisões tomadas.** ADR 0007 (deteção e remontagem do cartão pelo `sd_card`, substitui o 0006), ADR 0008 (configuração remota, gravação atómica e reversão), ADR 0009 (fila persistente no cartão) e ADR 0010 (entrega por CoAP, prazos e confirmação da rede); os ADR 0005, 0007, 0008, 0009 e 0010 passaram a aceites. Janela do Wi-Fi só em `mqtt://` e `ws://` (CoAP precisa do rádio ligado para o Observe e o `/config`). Período de amostragem de 60 s por omissão. Metades do potenciómetro: na de cima a luz fica sempre acesa.

**Dificuldades.**
- **Corte de energia a meio da gravação do `config.json`:** gravação atómica testada com 50 cortes reais feitos pelo PPK2, 50 arranques com a configuração válida (Resolvido).
- **Reinícios por brownout no arranque a frio:** causa provada pelo oplog e pela corrente; condensadores de 100 µF no 5V e no 3V (Resolvido). <!-- confirmar -->
- **`task_wdt` em `coaps://`:** a tarefa da telemetria não largava o processador no ciclo do CoAP (Resolvido).
- **Luz de fundo e período com light sleep:** os ticks atrasam-se no light sleep (60 s davam 63 a 65 s); o período passou a ser contado pelo `esp_timer` (Resolvido).
- **Nome da rede no eco `config/status` com um broker público:** o SSID saiu do eco e o URI por omissão passou a vazio (Resolvido).
- **RNF8 só cumprido com o potenciómetro na metade de baixo:** com a luz sempre acesa, estimativa de ~31 mA, acima da meta (Contornado: documentado).
- **Em CoAP, uma mudança de SSID/password não era confirmada e revertia aos 60 s:** o cliente CoAP não é recriado e a confirmação já tinha sido dada; a rede passa a ficar por confirmar até ao primeiro ACK ou resposta ao ping depois do IP seguinte (Resolvido).

**Verificações efetuadas.** <!-- conferir os números com os commits finais -->
- RNF8: 82,41 mA na v1 e 13,68 mA na v2 medida com o PPK2 (−83,4 %, meta 16,48 mA), com o potenciómetro na metade de baixo.
- RF16: bytes por leitura medidos com o tshark (mqtt 1059 B, ws 1872 B, coap 315 B, coaps 389 B no IP); servidor parado 3 min nos quatro transportes, 1.ª entrega 6 s (mqtt), 13 s (ws), 8,5 s (coap) e 18,5 s (coaps) depois de o servidor voltar, sem perdas e por ordem.
- RF7′: 50 cortes de energia a meio da gravação, 50 arranques com o `config.json` válido.
- RF17: broker parado 3 min, reset e cartão fora: leituras entregues por ordem, no máximo um duplicado.
- Resistência: 4 h com o firmware com a janela (241 leituras, um só `boot_id`, 0 pânicos) e 1 h depois das últimas alterações; na noite de 9 para 10/12, 1 h com o firmware entregue, com uma queda real do router pelo meio, sem perdas e com o mesmo `boot_id`; a 10/12, 1 h em `mqtt://` depois da correção do C8 (61 leituras seguidas, mesmo `boot_id`, sem duplicados).
- RF7′ em CoAP (10/12): mesma rede confirmada em `coap://` e `coaps://`, password errada revertida aos 60 s com o eco no `/config` observado, e sem regressão em `mqtt://` pelo dashboard.
- RF9′: emparelhamento com passkey no TFT, escritas só com ligação cifrada e autenticada, bond mantido depois de um reinício.
- Revisão final: cada commit de código compilado de raiz (`git archive`) nas três configurações (base, sem janela, sem poupança), sem avisos.

**Divisão de trabalho.**
- 120152: fila persistente no cartão e `seq` entre arranques, registo v2 e SNTP, configuração remota com HMAC e reversão, gravação atómica e teste de cortes de energia, servidor `/config` em CoAP e robustez do CoAP, gestão de energia e janela do Wi-Fi, medições do RNF8 e do RF16 com o PPK2 e o tshark, dashboard, ADR 0007 a 0010, evidências e revisão final.
- 126036: transporte CoAP e Observe, `coaps://` com DTLS PSK, nível da fonte e Battery Service (RF19), emparelhamento LE Secure Connections e bonds (RF9′), característica da PSK, reconexão do `wifi_manager`, revisão e aprovação dos ADR 0005, 0007 a 0010. <!-- 126036 confirma -->

**Utilização de ferramentas de geração assistida.**
- Claude por 120152: explicação dos requisitos da v2 e das alternativas dos ADR; escrita e revisão do código na reta final (fila no cartão, configuração remota, CoAP, energia); scripts de medição com o PPK2 e de captura de rede; análise dos testes em placa e das medições; revisão final do repositório com o "council" (agentes em paralelo por papel — conformidade, correção embebida, segurança, examinador, auditor de evidências — em três rondas: documentos, código e evidências, com um agente cético a tentar refutar cada achado antes de entrar na lista), seguida das correções decididas pelo grupo. <!-- ajustar ao que querem declarar -->
- Gemini por 126036: <!-- 126036 preenche -->

**Trabalho previsto para a semana seguinte.** Entrega final a 10/12 e preparação da defesa oral. <!-- ajustar -->
