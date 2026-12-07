# ADR 0008 resumido — proposta (NÃO aplicada)

Três partes: (1) o texto resumido, (2) palavras antes e depois, (3) tabela de rastreio. No fim, dois avisos sobre coisas que o original diz e que já não batem com o código ou com o plano.

---

## 1. Texto resumido

```markdown
# ADR-0008: Configuração remota, persistência atómica e reversão automática

- **Data:** 2026-11-27 (revisto em 2026-12-06)
- **Estado:** proposto
- **Requisitos relacionados:** RF7′, RF9, RF9′, RF10, RF13, RF15, RNF5, RNF6′

## Contexto

Na v1 (ADR 0003) a configuração só se alterava por BLE, e a gravação usava `config.tmp` mas sem `fsync`, sem recuperação depois de um corte de energia e sem validação. O RF7′ pede que seja alterável por BLE e pelo canal de telemetria (MQTT/WS e CoAP), com validação, gravação atómica, eco de estado e reversão em 60 s se uma alteração de rede não ligar.

O enunciado não pede autenticação dos comandos; o RNF6′ pede que as credenciais e a chave DTLS não se leiam por nenhuma interface. O HMAC do ponto 2 é uma proteção acrescentada pelo grupo.

## Decisão

1. **Uma só entrada, `config_apply()`, que valida todos os campos antes de aplicar algum.** Usam-na o `ble_service` e a `telemetry`. `sample_period_s` de 1 a 3600; `telemetry_uri` com `mqtt://`, `ws://`, `coap://` ou `coaps://` e com host; `wifi_ssid` com 1 a 32 caracteres (só nas escritas: o valor vazio por omissão continua a ser o modo de provisionamento, RF10); `wifi_password` vazia ou com 8 a 63; `dtls_psk` até 64. O `coaps://` só é aceite com uma `dtls_psk` não vazia (a do pedido ou a guardada), e não se apaga a chave com o URI em `coaps://`. *Um só caminho de validação para os dois canais, e nunca fica uma configuração meio aplicada.*
2. **Cada pedido em `config/set` leva um contador e um HMAC-SHA256 sobre o texto do comando.** O nó só aceita contadores maiores do que o último aceite; o contador e a chave (32 bytes) ficam em NVS, e o HMAC é calculado por software (Mbed TLS). Um pedido com contador antigo ou HMAC inválido é rejeitado sem alterar nada e reportado no eco. *Autentica os comandos e impede o reenvio de mensagens sem depender do broker.* Enquanto o emparelhamento com passkey (RF9′) não estiver feito, a configuração por BLE não é autenticada (limitação conhecida).
3. **Uma alteração de rede fica só em RAM durante 60 s e só é gravada quando a telemetria liga ao servidor.** Vale para `wifi_ssid`, `wifi_password`, `telemetry_uri` e `dtls_psk`. A alteração arma um `esp_timer`; a `telemetry` chama `config_network_confirmed()` ao ligar. Se o timer expirar, a RAM volta à cópia anterior e os módulos são avisados (`config_last_revert()` diz que campos voltaram atrás, para o eco); a reversão corre no callback do `esp_timer`, porque não toca no cartão. *Um reinício durante o teste volta sempre à configuração anterior, sem código de recuperação; gravar logo deixava no cartão uma configuração não testada, que podia deixar o nó sem rede para sempre.*
   - **Só há janela depois de a rede ter sido confirmada uma vez desde o arranque;** até lá a alteração aplica-se e grava-se de imediato. *Antes da primeira ligação não há uma rede a funcionar para onde voltar.*
   - **Por BLE, com a rede já confirmada, o SSID fica pendente e a password aplica os dois numa só janela;** se o cliente desligar antes de escrever a password, o SSID pendente é descartado. *Com uma janela aberta logo no SSID a password chegava a meio do teste e era recusada; e sem o descarte o SSID juntava-se a uma password escrita mais tarde, noutra ligação. Desligar marca o fim da operação, o que é mais simples do que um timeout arbitrário.*
4. **Durante a janela de 60 s os pedidos novos são rejeitados, e cada canal responde à sua maneira.** No BLE, um código de erro ATT. Na telemetria, o eco em `econode/<node_id>/config/status` com o resultado e a configuração atual, sem `wifi_password` nem `dtls_psk` (RNF6′). Em CoAP, um recurso `config` no servidor do nó, com o mesmo formato. O formato das mensagens está no `dashboard/README.md`. *Quem pede sabe sempre o que aconteceu, e os segredos nunca saem do nó.*
5. **Gravação atómica: `config.tmp` completo (`fflush` e `fsync`), apagar o `config.json`, renomear.** No FAT o `rename` falha se o destino existir. No arranque e quando o cartão volta: só um `config.tmp` válido, é promovido; os dois ficheiros, vale o `config.json` e apaga-se o `config.tmp`; um `config.tmp` inválido é apagado. O que foi recuperado fica no oplog. Sem cartão e na remontagem segue-se o ADR 0007: só os campos alterados em RAM se juntam ao `config.json` do cartão, nunca a RAM inteira por cima de um ficheiro válido. Durante a janela nada se grava. *O `config.json` só é apagado depois de o `config.tmp` estar completo; se o arranque encontra os dois, o corte foi antes disso e o `config.json` está intacto: perde-se no máximo a alteração que estava a ser gravada.*

## Alternativas consideradas

### Proteção do canal `config/set`

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Confiar no broker (ACLs e TLS) | Sem alterações no payload do nó | Depende de infraestrutura externa não exigida no projeto; deixa o nó exposto em brokers abertos |
| Aceitar pela telemetria apenas campos não-rede | Evita perda de ligação por ataque | Não cumpre o RF7′ na totalidade |
| HMAC-SHA256 e contador anti-replay (escolhida) | Autentica todos os comandos e impede o reenvio | Exige partilhar a chave com o operador e guardar o último contador |

### Onde fica a chave do HMAC

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| NVS, com o HMAC por software (escolhida) | A chave pode ser trocada, a placa não fica alterada de forma permanente e a chave não sai por nenhuma interface | Quem ler a flash lê a chave (a NVS não está cifrada) |
| eFuse real (`HMAC_UP`, leitura desativada) com o periférico HMAC | A chave fica ilegível por software | Irreversível: a chave fica presa à placa e não pode ser trocada |
| eFuse virtual (`CONFIG_EFUSE_VIRTUAL`) com o periférico HMAC | Demonstrava o eFuse sem gravar nada | Não funciona: em placa a escrita deu `ESP_OK`, mas o periférico falhou (`esp_hmac_calculate` devolveu `ESP_FAIL` e a chave opaca do PSA `PSA_ERROR_HARDWARE_FAILURE`), porque lê o eFuse real |

### Canal de configuração via telemetria

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| JSON único em `econode/<id>/config/set` e eco em `config/status` (escolhida) | Vários campos numa só transação autenticada; formato igual em MQTT e CoAP | Exige parsing JSON e um tópico dedicado |
| Um tópico por parâmetro | Payloads simples, sem JSON | Impede alterar SSID e password de forma atómica e exige um HMAC por parâmetro |
| Mensagem retained para o eco | Subscritores novos veem o último estado | Brokers partilhados retêm estado antigo; sem equivalente direto em CoAP |

### Onde fica a configuração de rede em teste

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Só em RAM até ser confirmada; o `config.json` mantém a anterior (escolhida) | Um reinício a meio da janela arranca com a anterior sem fazer nada; a reversão não toca no cartão | A nova perde-se se o nó reiniciar antes da confirmação |
| Gravar a nova de imediato e guardar a anterior em RAM | A nova sobrevive a um reinício | Um reinício a meio deixa no cartão uma configuração por confirmar e perde a cópia para onde voltar |
| Gravar a nova e a anterior no cartão | As duas sobrevivem a um reinício | Mais um ficheiro e mais estados para recuperar no arranque; a reversão passa a escrever no cartão |

### SSID e password por BLE em duas escritas

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Sem janela antes da primeira confirmação; depois, o SSID fica pendente e a password aplica os dois (escolhida) | Não muda as características do serviço BLE; uma só janela por alteração de rede | Um SSID escrito sem password a seguir não se aplica, e é descartado quando o cliente desliga |
| Característica nova com `ssid\|password` numa só escrita | Uma escrita, uma transação | Obriga a mudar o serviço BLE e a ferramenta de teste |
| Só a password abre a janela; o SSID aplica-se sem testar | Simples | Um SSID errado, escrito sozinho, fica sem reversão |

## Consequências

- **Mais fácil:** BLE e telemetria partilham a validação, a gravação e a reversão; os comandos em `config/set` ficam autenticados e protegidos contra replay; um reinício ou corte de energia durante os 60 s arranca com a configuração anterior, porque a nova nunca chegou ao cartão; um corte a meio de uma gravação deixa sempre um ficheiro inteiro, o antigo ou o novo; o diálogo de configuração do dashboard usa este formato sem alterações. Testado com cortes reais feitos por um PPK2: em 50 cortes, 41 caíram dentro de uma gravação (9 na escrita do `config.tmp`, 11 no `fsync`, 12 no `remove`, 9 no `rename`) e nenhum arranque encontrou a configuração corrompida; o arranque apagou o `config.tmp` em 24 casos e promoveu-o em 14 ([evidências](../evidences/RF7p/powercut/)).
- **Mais difícil:** o operador precisa da chave para assinar os pedidos (o dashboard pede-a no formulário e nunca a envia); o ADR 0002 tem de ser atualizado para refletir a tarefa `telemetry_rx` e a fila de pendentes do RF5′/RF17.
- **Limitações:**
    - A atomicidade é do ficheiro, não do sistema de ficheiros: o FAT não tem journal, e um corte a meio pode deixar blocos marcados como ocupados sem pertencerem a nenhum ficheiro. É espaço perdido, não são dados estragados. No teste dos cortes a verificação do cartão passou de 2 para 4 cadeias perdidas (64 KB a mais, em cerca de 150 cortes), sem ficheiros cruzados; o `chkdsk` recupera-as. Um sistema de ficheiros com journal evitava-o, mas o Windows não o lê e o cartão tem de ser lido no PC (RF4).
    - Até à primeira confirmação da rede depois de um arranque, as alterações de rede por BLE gravam-se sem reversão.
    - As alterações feitas sem cartão não se gravam durante uma janela; ficam para a confirmação ou para a alteração seguinte.
    - Uma alteração de rede certa perde-se se o nó reiniciar antes de a telemetria ligar.
    - A chave em NVS não cumpre o "ilegível por software" que o eFuse daria; fica como passo seguinte.
- **Se os requisitos mudarem:** passar a chave para o eFuse só troca a função que calcula o HMAC, o formato das mensagens não muda; para vários operadores com chaves distintas, identifica-se a chave com um `key_id` no `cmd`.
```

---

## 2. Palavras

| | Palavras (`wc -w`) |
|---|---|
| Original | 1945 |
| Resumido | 1734 (89 % do original) |

As cinco tabelas de alternativas são quase metade do original e a regra manda mantê-las, por isso o corte fica longe da metade.

---

## 3. Tabela de rastreio

### Contexto

| Original | No resumido |
|---|---|
| v1 só por BLE; `save_to_sd()` com `config.tmp` mas só `fflush`, sem recuperação e sem validação | Contexto, 1.ª frase (o nome `save_to_sd()` e o `fflush` saíram: pormenor da v1; ficou "sem `fsync`") |
| v2: BLE e telemetria, validação, persistência atómica, eco, reversão em 60 s | Contexto, 2.ª frase |
| O enunciado não pede autenticação; o RF7′ pede validação, gravação atómica, reversão e eco | Contexto, 2.º parágrafo (a lista do RF7′ não se repete: está na frase anterior) |
| RNF6′: credenciais e chave DTLS ilegíveis | Contexto, 2.º parágrafo |
| O HMAC é acrescentado pelo grupo | Contexto, 2.º parágrafo |

### Decisão

| Original | No resumido |
|---|---|
| 1. `ble_service` e `telemetry` usam `config_apply()`, que valida tudo antes de aplicar | Ponto 1, negrito e 1.ª frase |
| 1. Limites de `sample_period_s`, `telemetry_uri`, `wifi_ssid`, `wifi_password`, `dtls_psk` | Ponto 1, iguais |
| 1. Regra `coaps://` com `dtls_psk` não vazia; não apagar a chave com `coaps://` | Ponto 1 |
| 1. A regra do SSID só nas escritas; vazio = provisionamento (RF10) | Ponto 1, entre parênteses |
| (o ponto 1 não tinha frase de porquê) | Itálico novo, condensado da 1.ª consequência "mais fácil" e do "valida todos antes de aplicar algum". **A confirmar por ti: é a única frase que não existia.** |
| 2. Contador e HMAC-SHA256 sobre o texto do comando | Ponto 2, negrito |
| 2. Só contadores maiores do que o último aceite, guardado em NVS | Ponto 2 |
| 2. Chave de 32 bytes em NVS; HMAC por software (Mbed TLS) | Ponto 2 |
| 2. Pedido inválido rejeitado sem alterar nada e reportado no eco | Ponto 2 |
| 2. BLE não autenticado enquanto não houver passkey (RF9′) | Ponto 2, última frase |
| (o ponto 2 não tinha frase de porquê) | Itálico tirado da tabela "Proteção do canal" (linha escolhida e desvantagem da 1.ª alternativa) |
| 3. Alteração de rede (4 campos) só em RAM, `esp_timer` de 60 s, `config.json` mantém a anterior | Ponto 3 |
| 3. `config_network_confirmed()` quando a telemetria liga; só então grava | Ponto 3 |
| 3. Timer expira: RAM volta atrás, módulos avisados, `config_last_revert()` | Ponto 3 |
| 3. A reversão corre no callback do `esp_timer` porque não mexe no cartão | Ponto 3 |
| 3. Só há janela depois da primeira confirmação; antes grava de imediato | Ponto 3, 1.º sub-ponto |
| 3. BLE: SSID pendente, a password aplica os dois; descartado se o cliente desligar | Ponto 3, 2.º sub-ponto |
| 3. Porquê (reinício volta à anterior; gravar logo deixava configuração não testada; a reversão não toca no cartão) | Itálico do ponto 3; "a reversão não toca no cartão" ficou na frase anterior |
| 3. Porquê da janela só depois da primeira ligação, e das duas escritas BLE | Itálicos dos dois sub-pontos |
| 3. Porquê do descarte (SSID em RAM para sempre; desligar marca o fim; mais simples do que um timeout) | Itálico do 2.º sub-ponto |
| 4. Pedidos novos rejeitados durante a janela | Ponto 4, negrito |
| 4. BLE: erro ATT | Ponto 4 |
| 4. Telemetria: eco em `config/status` sem `wifi_password` nem `dtls_psk` (RNF6′) | Ponto 4 |
| 4. CoAP: recurso `config`, mesmo formato | Ponto 4 |
| 4. Formato no `dashboard/README.md` | Ponto 4 |
| (o ponto 4 não tinha frase de porquê) | Itálico novo, curto. **A confirmar por ti.** |
| 5. `config.tmp` completo (`fflush`, `fsync`), apagar, renomear; o `rename` no FAT | Ponto 5 |
| 5. Três casos de recuperação no arranque e na remontagem | Ponto 5 |
| 5. O que foi recuperado fica no oplog | Ponto 5 |
| 5. Sem cartão e remontagem: ADR 0007, só os campos alterados | Ponto 5 |
| 5. Durante a janela nada se grava | Ponto 5 |
| 5. Porquê (o `config.json` só se apaga com o `config.tmp` completo; perde-se no máximo uma alteração) | Itálico do ponto 5 |

### Alternativas (15 linhas em 5 tabelas)

| Original | No resumido |
|---|---|
| Proteção do canal: 3 linhas | Mantidas; só a desvantagem da 2.ª perdeu "para reconfiguração remota de rede" |
| Chave do HMAC: 3 linhas | Mantidas, com os mesmos códigos de erro |
| Canal de configuração: 3 linhas | Mantidas |
| Configuração em teste: 3 linhas | Mantidas |
| SSID e password por BLE: 3 linhas | Mantidas |

Nenhuma linha foi tirada: não achei nenhuma que fosse só pormenor de implementação.

### Consequências

| Original | No resumido |
|---|---|
| Mais fácil: pipeline partilhado | Mais fácil |
| Mais fácil: comandos autenticados e sem replay | Mais fácil |
| Mais fácil: reinício nos 60 s arranca com a anterior | Mais fácil |
| Mais fácil: corte a meio deixa um ficheiro inteiro | Mais fácil |
| Mais fácil: teste dos 50 cortes (41 dentro de uma gravação; 9, 11, 12, 9; 24 apagados e 14 promovidos) | Mais fácil, com todos os números e o link para `evidences/RF7p/powercut/` |
| Mais fácil: o dashboard usa o formato sem alterações | Mais fácil |
| Mais difícil: atomicidade do ficheiro; FAT sem journal; 2 para 4 cadeias (64 KB); sem ficheiros cruzados | Limitações, 1.º ponto |
| Mais difícil (parágrafo de justificação): espaço perdido e não dados estragados; journal que o Windows não lê (RF4); 64 KB em cerca de 150 cortes; `chkdsk` | Limitações, 1.º ponto (as duas versões do mesmo facto ficaram numa só) |
| Mais difícil: antes da primeira confirmação, alterações por BLE sem reversão | Limitações |
| Mais difícil: sem cartão não se grava durante a janela | Limitações |
| Mais difícil: uma alteração certa perde-se num reinício antes de ligar | Limitações |
| Mais difícil: o ADR 0002 tem de refletir a `telemetry_rx` e a fila de pendentes | Mais difícil (ver aviso B) |
| Mais difícil: o operador precisa da chave; o dashboard pede-a e nunca a envia | Mais difícil |
| Mais difícil: a chave em NVS não é "ilegível por software"; passo seguinte | Limitações |
| Se mudarem: eFuse só troca a função do HMAC | Se os requisitos mudarem |
| Se mudarem: `key_id` para vários operadores | Se os requisitos mudarem |

O original não tinha a secção "Limitações": quatro pontos do "mais difícil" são limitações conhecidas e passaram para lá, sem mudar o texto.

---

## Avisos (não mexi, porque a regra é não mudar decisões)

**A. HMAC.** O ponto 2 e três consequências dizem que o `config/set` leva HMAC e contador. O plano dos lotes diz "lote 3: config/set + config/status, sem HMAC". Se a entrega for sem HMAC, o ADR fica a prometer uma coisa que o firmware não faz. É decisão do grupo: ou o ADR passa a dizer que o HMAC está decidido e por implementar, ou o lote 3 leva-o.

**B. `telemetry_rx`.** A consequência "o ADR 0002 precisa de ser atualizado para refletir a tarefa `telemetry_rx`" ficou desatualizada hoje: o lote 2 (commit f04fc9b) tirou essa tarefa. O que o ADR 0002 tem de refletir agora é que a telemetria recebe as amostras pelo `sd_datalog` e já não subscreve o `sample_bus`.
