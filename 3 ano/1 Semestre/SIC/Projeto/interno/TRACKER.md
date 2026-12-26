# SecureLabBLE - Lista de tarefas

O estado oficial das tarefas é mantido no Excel partilhado (SecureLabBLE_Tracker.xlsx). Esta lista é atualizada no final de cada marco.

Cada tarefa tem uma caixa principal, assinalada quando o código é integrado no main, e quatro caixas secundárias: testado, evidência, documentado e revisto. Uma tarefa considera-se concluída com as cinco caixas assinaladas.

Tipos de tarefa: B = requisito mínimo para aprovação (sec. 24.1); N = restante componente obrigatória; O = opcional (secs. 13 a 16); X = bónus da sec. 25. As tarefas O e X só se iniciam após o marco M4.

## Marcos

| Marco | Critério de conclusão |
|---|---|
| M0 (Arranque) | Repositório e CI a funcionar, spike BLE feito com base no guião P/09 e disponibilidades registadas no Excel. |
| M1 (Design e decisões) | Decisões D0 a D9 tomadas e registadas, primeira versão das especificações (protocolo, PKI e política), contratos fechados e rascunho do threat model, que a sec. 6 pede antes da implementação. |
| M2 (Módulos isolados) | Cada frente tem a sua parte a passar os testes sobre o transporte em memória: PKI gerada por script, handshake e record a funcionar, servidor GATT com as 4 características. |
| M3 (Integração BLE) | Handshake e comandos sobre BLE real em 2 tipos de dispositivo, grants verificados no dispositivo, revogação enviada pelo gateway. Os 7 passos da demo correm do início ao fim pelo menos uma vez. |
| M4 (Parte obrigatória completa) | Pontos da sec. 24.1 todos cumpridos, testes da sec. 20 a passar no CI, os 6 ataques com evidências, medições feitas e sessão de red team concluída. Opcionais e bónus só depois disto. |
| M5 (Documentação) | Os 9 documentos da sec. 22 escritos, dois ensaios da demo com PKI nova numa máquina limpa e declaração de contribuições. |
| ENT (Entrega interna) | Código fechado e ZIP com a estrutura da sec. 21, sem chaves nem passwords. |
| DEF (Defesa) | Todos os elementos conseguem explicar qualquer componente do sistema. |

## Decisões

- [ ] D0: Stack: linguagem, lib cripto, libs BLE para periférico e central (responsável: Alexandre)  
  Proposta inicial: Python 3.11+, cryptography (pyca), bleak no cliente, servidor GATT pelo padrão do P/09 (BlueZ D-Bus) com bless como alternativa, argon2-cffi, pyotp, pytest e hypothesis. Validar no spike B01.
- [ ] D1: Formato e codificação das mensagens e limites de tamanho (responsável: Tiago)  
  Proposta inicial: CBOR determinístico, que é compacto e dá sempre os mesmos bytes para a mesma mensagem (assina-se e envia-se exatamente o mesmo). Tamanho máximo de mensagem fixo, por exemplo 4 KB.
- [ ] D2: Suites e versões suportadas; o que conta como «deprecated» (responsável: Tiago)  
  Proposta inicial: v1: X25519, HKDF-SHA256 e AES-128-GCM (e ChaCha20-Poly1305 como 2.ª suite), ECDSA P-256. Uma versão/suite antiga definida apenas para ser rejeitada no teste de downgrade.
- [ ] D3: Cadeias de certificados vs MTU: envio completo fragmentado ou referência a certs em cache (responsável: Tiago)  
  Proposta inicial: Envio completo fragmentado (obrigatório funcionar); referência por fingerprint em cache como otimização posterior.
- [ ] D4: Formato do grant e onde vivem os papéis; CA intermédia e identidade policy-signing (responsável: Gonçalo)  
  Proposta inicial: Grant = CBOR assinado pela chave policy-authority; papéis só no grant (o cert prova identidade e tipo por EKU). CA raiz que assina uma CA intermédia; a chave policy-authority é separada da CA.
- [ ] D5: Frescura dos pedidos (timestamp ou contador) e janela de replay (responsável: Tiago)  
  Proposta inicial: Seq por direção com janela pequena no record; request_id único guardado numa cache limitada e timestamp com tolerância de ± N s; sessões novas = chaves novas (replay entre sessões falha no AEAD).
- [ ] D6: Atributo(s) de contexto da política (responsável: Rúben)  
  Proposta inicial: Janela de manutenção para o técnico e modo do dispositivo. Opcional: negar alto risco se a lista de revogação tiver mais de X horas.
- [ ] D7: Quais os 3 ataques oficiais do relatório (responsável: todos)  
  Proposta inicial: Fazer script e evidência dos 6 casos do núcleo; escolher no marco M4 os 3 com evidência mais limpa.
- [ ] D8: Como chegam política e revogação ao dispositivo, e quem pode escrever na característica de gestão (responsável: Gonçalo)  
  Proposta inicial: Gateway como central BLE, com sessão segura e cert com EKU gateway; só essa identidade escreve na característica de gestão; o dispositivo valida a assinatura e a versão.
- [ ] D9: 2.º fator: TOTP só verificado no cliente, ou grant de técnico emitido após 2FA (responsável: Rúben)  
  Proposta inicial: Decisão do grupo. No mínimo, TOTP verificado no cliente e documentado como risco. Uma versão mais forte é o gateway verificar o TOTP e emitir grants de técnico de curta duração com mfa=true.
- [ ] D10: Opcionais: fazer ou não, e quais (responsável: todos)  
  Proposta inicial: Decisão do grupo no marco M4, com a componente obrigatória concluída. Prioridade aos bónus da sec. 25, que contam explicitamente na avaliação; as opcionais (R15, P13) só com tempo disponível.

## W1: Transporte BLE, dispositivo e gateway (Alexandre Sério, 42339)

- [ ] B01 (B) Spike BLE: servidor GATT a partir do padrão do P/09 (BlueZ D-Bus), bless como alternativa; cliente bleak; write e notify entre 2 portáteis Linux; medir o MTU real; proposta para D0  
  Marco M0, sec. 9, 19
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B02 (N) Interface Transport e transporte loopback em memória, que permite às restantes frentes desenvolver e testar sem BLE  
  Marco M1, sec. 19, depende de B01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B14 (N) Registo de decisões docs/decisions.md: um ADR curto por decisão D0 a D9 (data, opções, escolha, porquê) e manutenção até à entrega  
  Marco M2, sec. 22, depende de C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B15 (N) Publicação do contrato da frente (CONTRATOS.md) e do respetivo fake: cliente BLE falso que devolve respostas configuráveis, e o loopback  
  Marco M2, sec. 19, depende de C02, B02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B03 (B) Fragmentação e reassemblagem com limites (tamanho máx. de mensagem, nº de fragmentos, timeout); rejeitar ordem ou comprimento inválidos  
  Marco M2, sec. 9.1, depende de B02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B04 (B) GATT server do dispositivo: service UUID próprio, 4 características (handshake, secure record, public status, management); advertising só com versão, tipo e ID truncado  
  Marco M2, sec. 9.1, depende de B01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B05 (B) Cliente BLE central: discovery, leitura do public status, ligação, write/notify, reconexão (interface usada pelo W4)  
  Marco M2, sec. 5.4, 9, depende de B01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B06 (B) Runtime do dispositivo e emuladores: pelo menos 2 tipos e 6 operações; estados normal/manutenção; rejeitar comandos inválidos para o estado atual  
  Marco M3, sec. 3, 5.3, 12, depende de B04, R16
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B07 (N) Gateway: registo de dispositivos/utilizadores, distribuição de política e revogação pela característica de gestão (só identidades de gestão, D8), UI do gateway  
  Marco M3, sec. 5.2, 18.3, depende de B05, P14
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B08 (N) UI do dispositivo: ID, fingerprint do cert, modo, versões de política/revogação, sessões ativas, contadores de record/replay, decisões recentes  
  Marco M3, sec. 18.2, depende de B06
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B09 (B) Integração ponta-a-ponta sobre BLE real (líder) e guião executável dos 7 passos da demo  
  Marco M3, sec. 19, 23, depende de B04, B05, C03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B10 (N) Medições: discovery/ligação, handshake, RTT de comando, overhead de record, CPU e memória do estado de sessão  
  Marco M4, sec. 20, depende de B09
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B11 (B) Testes de fragmentação e comprimentos malformados (incl. fuzzing)  
  Marco M4, sec. 20, depende de B03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B12 (N) Docs: secção BLE (GATT, advertising, MTU/fragmentação, pairing como camada extra e não como identidade)  
  Marco M5, sec. 9.2, 22, depende de B09
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] B13 (X) Bónus (após o marco M4): comparação controlada entre a proteção na camada de aplicação e os modos de pairing BLE  
  Marco M5, sec. 25, depende de B10
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto

## W2: Sessão segura e criptografia (Tiago, 120152)

- [ ] S01 (B) Spec do protocolo v0.1: mensagens do handshake, formato de record, erros, máquinas de estado; propostas para D1, D2, D3 e D5  
  Marco M1, sec. 10, 22.4
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S02 (B) Wrappers cripto em common/ sobre a lib de D0 (acordo de chaves, HKDF, AEAD, assinaturas, hash); rever P/04 a P/07  
  Marco M2, sec. 10.1, 19, depende de S01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S14 (N) Publicação do contrato da frente (CONTRATOS.md) e do respetivo fake: sessão falsa que passa mensagens sem cifrar, só para testes, e que nunca pode ser usada fora dos testes  
  Marco M2, sec. 19, depende de C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S03 (B) Handshake: nonces, negociação de versão/suite, chaves efémeras, cadeias de certs (D3), transcript assinado, estado dos certs verificado, confirmação explícita de chave (referência: P/10)  
  Marco M2, sec. 10.2, depende de S02, P14
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S04 (B) Key schedule ligado às 2 identidades, aos 2 nonces, à suite e ao hash do transcript; chaves por direção; fingerprint das chaves para a demo, sem as expor  
  Marco M2, sec. 10.2, 23, depende de S03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S05 (B) Camada de record: versão, tipo, session id, seq por direção, comprimento, AEAD; nonces nunca repetidos; janela anti-replay (D5)  
  Marco M3, sec. 10.3, depende de S04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S06 (N) Ciclo de vida: terminação limpa, idle timeout, rekey (máx. records/bytes), falha de autenticação, esgotamento de seq  
  Marco M3, sec. 10.3, depende de S05
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S07 (N) Resistência a downgrade: versão e suite no transcript assinado e no key schedule; rejeitar versões/suites obsoletas (D2)  
  Marco M3, sec. 10.4, depende de S03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S08 (B) Integração ponta-a-ponta sobre BLE (lado sessão)  
  Marco M3, sec. 19, depende de S05, C03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S09 (B) Testes: transcript modificado, chaves diferentes em handshakes repetidos, falha AEAD, seq duplicado e fora da janela  
  Marco M4, sec. 20, depende de S06
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S10 (B) Ataques #2 replay (comando cifrado/grant) e #3 tampering (ciphertext/tag/seq/handshake): script e entrada completa no relatório  
  Marco M4, sec. 17, depende de S08
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S11 (N) Docs: especificação do protocolo (máquinas de estado, formatos, inputs cripto, erros) e análise de segurança: confidencialidade, integridade, frescura  
  Marco M5, sec. 22, depende de S09
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S12 (N) Relatório de testes: compilar os 6 ataques (objetivo, input, mecanismo, resultado, traces, risco residual), declarar os 3 oficiais (D7) e juntar os testes  
  Marco M5, sec. 17, 22.7, depende de S10, P09, R11
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] S13 (X) Bónus (após o marco M4): identificadores BLE rotativos e preservadores de privacidade, ligados à sessão autenticada  
  Marco M5, sec. 25, depende de S08, B04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto

## W3: PKI, autoridade e revogação (Gonçalo Freitas, 85101)

- [ ] P01 (B) Spec PKI v0.1: perfis de cert (device, user-client, gateway, policy-authority), onde vivem o ID de 128 bits e os atributos, formatos de grant/revogação/policy bundle; propostas para D4 e D8  
  Marco M1, sec. 7, 11.1
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P14 (N) Publicação do contrato da frente (CONTRATOS.md) e dos respetivos fakes: mini-PKI de teste (certs válidos, expirados, revogados, self-signed), grants e revogações de exemplo assinados  
  Marco M2, sec. 19, 20, depende de C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P02 (B) Autoridade: CA raiz (e intermédia e identidade policy-signing, conforme a D4); certs device/user/gateway com KU/EKU corretos e IDs de 128 bits não derivados do MAC  
  Marco M2, sec. 5.1, 7.1, 7.2, depende de P01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P03 (B) Validação de certificados em common/ (partir do guião P/08): cadeia, validade, KU, EKU, binding de identidade, estado de revogação; fail-closed  
  Marco M2, sec. 7.2, depende de P02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P04 (B) Revogação assinada e versionada (certs/identidades E grants) com anti-rollback persistente no dispositivo  
  Marco M3, sec. 7.4, depende de P02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P05 (B) Emissão de grants (todos os campos da 11.1) e policy bundles assinados e versionados (CLI da autoridade, offline)  
  Marco M3, sec. 5.1, 11.1, depende de P02, C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P06 (N) Script que gera uma PKI de demo nova e identidades exemplo; ficheiros de chave restritos; chaves de utilizador cifradas em repouso  
  Marco M3, sec. 7.3, 21, 23, depende de P02, P05
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P07 (B) Integração ponta-a-ponta: revogação empurrada pelo gateway até ao dispositivo e negação a seguir  
  Marco M3, sec. 23, depende de P04, C03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P08 (B) Testes: cadeias válidas/inválidas, certs e grants expirados/revogados, rollback de política e de revogação  
  Marco M4, sec. 20, depende de P04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P09 (B) Ataques #5 identidade/grant revogado e #1 cliente com cert self-signed/desconhecido: script e entrada completa no relatório  
  Marco M4, sec. 17, depende de P07
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P11 (N) Documento de arquitetura: componentes, zonas de confiança, fluxos de dados, diagramas  
  Marco M5, sec. 5, 22.2, depende de C03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P10 (N) Docs: especificação PKI e política (perfis, formato do grant, matriz de papéis com o W4, revogação) e proteção de chaves e alternativas (TPM, secure element, keystore)  
  Marco M5, sec. 7.3, 22.5, depende de P08
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P12 (N) README (dependências, build, hardware, procedimento da demo), licenças das libs externas, montagem e verificação do ZIP sem segredos  
  Marco ENT, sec. 19, 21, 22.1, 26, depende de C04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] P13 (O) Opcional (após o marco M4, se aprovado na decisão D10): audit log encadeado por hash no dispositivo, com checkpoints assinados que o gateway verifica, e testes de adulteração  
  Marco M5, sec. 13, depende de P07
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto

## W4: Controlo de acesso, cliente e autenticação local (Rúben Pequeno, 102480)

- [ ] R01 (N) Revisão da estrutura inicial do repositório: convite aos 4 elementos, proteção do main e verificação do CI e do pre-commit em todas as máquinas  
  Marco M0, sec. 2, 7.3, 21
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R03 (N) Rascunho do threat model, antes de começar a implementação (sec. 6): ativos, fronteiras de confiança, atacantes, pressupostos; proposta para D6  
  Marco M1, sec. 6
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R02 (N) Codec comum segundo D1, com parsing limitado em comprimento, e catálogo de reason codes estáveis  
  Marco M2, sec. 12, 19, depende de C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R16 (N) Publicação do contrato da frente (CONTRATOS.md) e do respetivo fake: decisor de política falso que devolve decisões configuradas (por omissão, nega)  
  Marco M2, sec. 19, depende de C02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R06 (B) Formatos de pedido/resposta (alvo, ação, request_id, parâmetros, grant_id, frescura; decisão, reason code e resultado) e cache de request_id (D5)  
  Marco M2, sec. 12, depende de R02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R04 (B) Matriz de papéis e motor de política: RBAC e atributo de contexto (D6), default deny, alto risco explícito (sem wildcard), separação de funções; dispositivo = PEP e PDP  
  Marco M3, sec. 11.2, 11.3, 12, depende de R02
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R07 (N) Autenticação local: hash de password moderno e salt, tentativas limitadas, atraso/lockout, TOTP para o técnico (D9), sem segredos em claro nem em logs, chave privada só após login, logout com limpeza da memória  
  Marco M3, sec. 8, depende de R01
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R05 (B) Verificação local do grant: assinatura, validade, subject = identidade autenticada na sessão, tipo/ID de dispositivo, ações, versão de política, revogação  
  Marco M3, sec. 11.1, depende de R04, P14
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R08 (N) UI do cliente: utilizador e papel, dispositivos e status, estado de cert/grant, estado da sessão e suite, operações permitidas, resultado e razão, logout  
  Marco M3, sec. 18.1, depende de R07, B15
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R09 (B) Integração ponta-a-ponta (lado cliente e autorização)  
  Marco M3, sec. 23, depende de R05, C03
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R10 (B) Testes: ações permitidas e negadas para cada papel em cada ação  
  Marco M4, sec. 20, depende de R04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R11 (B) Ataques #6 violação de privilégio e #4 downgrade de versão/suite: script e entrada completa no relatório  
  Marco M4, sec. 17, depende de R09, S07
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R14 (N) Threat model final: abuse cases, risco residual, ataque relay e limites do RSSI, riscos aceites (TOTP local, revogação offline, relógio)  
  Marco M5, sec. 6, 22.3, depende de C06
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R12 (N) Docs: análise de segurança: autenticação, autorização, disponibilidade  
  Marco M5, sec. 22.6, depende de R10
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R13 (N) Contribution statement (nº, nome, %, funcionalidades, a partir das horas reais) e documento de limitações  
  Marco M5, sec. 2, 22.8, 22.9, depende de C04
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto
- [ ] R15 (O) Opcional (após o marco M4, se aprovado na decisão D10): firewall com default deny para tipos desconhecidos, limites de pedidos por identidade e por sessão, número máximo de sessões, limites separados para autenticação e operações, e o ataque #7  
  Marco M5, sec. 14, 17, depende de R09
  - [ ] testado
  - [ ] evidência
  - [ ] documentado
  - [ ] revisto

## Tarefas conjuntas

- [ ] C01 (N) Reunião de arranque: ler o enunciado, aprovar o plano, registar as disponibilidades de cada elemento  
  Marco M0
- [ ] C02 (N) Reunião de decisões: fechar D0 a D9 (folha Decisões) a partir das propostas do PLANO.md; congelar specs v0.1 e contratos  
  Marco M1, sec. 6, 10, 11, depende de S01, P01, R03
- [ ] C03 (B) Sessão de integração presencial com 3 ou mais portáteis BLE: trocar os fakes pelas peças reais  
  Marco M3, sec. 19, 23, depende de B05, S06, P06, R05
- [ ] C06 (N) Red team interno: análise cruzada das frentes, com o objetivo de identificar falhas que limitem a nota  
  Marco M4, sec. 24, depende de C03
- [ ] C04 (N) Ensaios 1 e 2 da demo completa (passos 1 a 7) com PKI nova numa máquina limpa  
  Marco M5, sec. 23, depende de C06
- [ ] C05 (N) Preparação da defesa: apresentação de cada frente por um elemento que não a desenvolveu  
  Marco DEF, depende de C04

## Rastreabilidade dos requisitos

| Secção | Requisito | Tarefa | Verificado |
|---|---|---|---|
| Baseline 24.1 | Autenticação mútua baseada em certificados | S03 | ☐ |
| Baseline 24.1 | Chaves de sessão frescas de acordo de chaves efémero | S04 | ☐ |
| Baseline 24.1 | Cifra autenticada de comandos e respostas | S05 | ☐ |
| Baseline 24.1 | Rejeição de replay | S05 | ☐ |
| Baseline 24.1 | Autorização local com pelo menos 3 papéis | R04 | ☐ |
| Baseline 24.1 | Revogação de certificado ou grant | P04 | ☐ |
| Baseline 24.1 | 3 ataques com enforcement e resultado observável | S12 | ☐ |
| Demo 23 | 1. Provisionamento de um dispositivo novo e 2 utilizadores | P06 | ☐ |
| Demo 23 | 2. Lab Operator autentica-se e faz operação de baixo risco permitida | R09 | ☐ |
| Demo 23 | 3. Negação de operação não permitida ao Lab Operator | R04 | ☐ |
| Demo 23 | 4. Operação de técnico com 2.º fator | R07 | ☐ |
| Demo 23 | 5. Duas sessões com fingerprints de chaves diferentes | S04 | ☐ |
| Demo 23 | 6. Rejeição de comando protegido repetido | S05 | ☐ |
| Demo 23 | 7. Revogação de grant/cert e negação a seguir | P07 | ☐ |
| Propriedades 6.3 | Confidencialidade e integridade de comandos e respostas | S05 | ☐ |
| Propriedades 6.3 | Forward secrecy em sessões novas | S04 | ☐ |
| Propriedades 6.3 | Deteção de replay dentro e entre sessões | R06 | ☐ |
| Propriedades 6.3 | Autorização por identidade, papel, ação, recurso e contexto | R05 | ☐ |
| Propriedades 6.3 | Default deny com credenciais, políticas ou estados inválidos | R04 | ☐ |
| Propriedades 6.3 | Revogação de certificado E de grant (ambas) | P04 | ☐ |
| PKI 7 | ID estável de 128 bits por dispositivo/utilizador, não derivado do MAC | P02 | ☐ |
| PKI 7 | Perfis distinguem device, user-client, gateway, policy-authority | P01 | ☐ |
| PKI 7 | Validação: cadeia, validade, KU, EKU, binding de identidade, revogação | P03 | ☐ |
| PKI 7 | Chaves privadas fora do repo, ficheiros restritos, chaves de utilizador cifradas | P06 | ☐ |
| PKI 7 | Revogação assinada, versionada, com anti-rollback | P04 | ☐ |
| Auth local 8 | Password com hash moderno e salt por utilizador | R07 | ☐ |
| Auth local 8 | 2.º fator obrigatório para o técnico | R07 | ☐ |
| Auth local 8 | Tentativas limitadas e atraso crescente/lockout | R07 | ☐ |
| Auth local 8 | Logout explícito e destruição de material em memória | R07 | ☐ |
| BLE 9 | Advertising com service UUID próprio, sem info confidencial | B04 | ☐ |
| BLE 9 | 4 características GATT (handshake, record, status, management) | B04 | ☐ |
| BLE 9 | MTU e fragmentação limitada, com rejeição de inválidos | B03 | ☐ |
| BLE 9 | Pairing não é a única fonte de identidade; sem BLE Mesh | B12 | ☐ |
| Sessão 10.2 | Handshake: nonces, negociação, chaves efémeras, cadeias, transcript assinado | S03 | ☐ |
| Sessão 10.2 | Key schedule liga identidades, nonces, suite e transcript | S04 | ☐ |
| Sessão 10.2 | Confirmação explícita de chave antes de aceitar comandos | S03 | ☐ |
| Sessão 10.3 | Record: versão, tipo, session id, seq por direção, comprimento, AEAD | S05 | ☐ |
| Sessão 10.3 | Terminação limpa, idle timeout, rekey, falha de auth, esgotamento de seq | S06 | ☐ |
| Sessão 10.4 | Versão e suite no transcript assinado e no key schedule | S07 | ☐ |
| Autorização 11 | Grant com todos os campos obrigatórios e assinatura | P05 | ☐ |
| Autorização 11 | Dispositivo verifica o grant localmente; cert sozinho não chega | R05 | ☐ |
| Autorização 11 | RBAC e pelo menos 1 atributo de contexto | R04 | ☐ |
| Autorização 11 | Separação de funções (CA ≠ cliente, operador não emite grants, auditor não altera política) | R04 | ☐ |
| Operações 12 | Pelo menos 2 tipos de dispositivo e 6 operações | B06 | ☐ |
| Operações 12 | Pedido/resposta com os campos obrigatórios e reason code estável | R06 | ☐ |
| Operações 12 | Operações de alto risco explícitas na política (sem wildcard) | R04 | ☐ |
| UI 18 | UI do cliente com todos os campos da 18.1 | R08 | ☐ |
| UI 18 | UI do dispositivo com todos os campos da 18.2 | B08 | ☐ |
| UI 18 | UI do gateway com todos os campos da 18.3 | B07 | ☐ |
| Restrições 19 | Pelo menos uma ligação GATT real e 3 máquinas BLE na demo | C03 | ☐ |
| Restrições 19 | Algoritmos só de bibliotecas estabelecidas | S02 | ☐ |
| Restrições 19 | Sem chaves simétricas globais hard-coded | P06 | ☐ |
| Restrições 19 | Parsing limitado em comprimento e robusto | R02 | ☐ |
| Restrições 19 | Testes automáticos de framing, replay e autorização | S09 | ☐ |
| Restrições 19 | Código externo identificado, licenciado e reconhecido | P12 | ☐ |
| Testes 20 | Cadeias de certificados válidas e inválidas | P08 | ☐ |
| Testes 20 | Certs e grants expirados e revogados | P08 | ☐ |
| Testes 20 | Modificação do transcript do handshake | S09 | ☐ |
| Testes 20 | Chaves de sessão diferentes em handshakes repetidos | S09 | ☐ |
| Testes 20 | Falha de integridade AEAD | S09 | ☐ |
| Testes 20 | Números de sequência duplicados e fora da janela | S09 | ☐ |
| Testes 20 | Fragmentação e comprimentos malformados | B11 | ☐ |
| Testes 20 | Ações permitidas e negadas para cada papel | R10 | ☐ |
| Testes 20 | Rollback de política e de revogação | P08 | ☐ |
| Medições 20 | Tempo de discovery e ligação BLE | B10 | ☐ |
| Medições 20 | Tempo do handshake seguro | B10 | ☐ |
| Medições 20 | RTT de comando protegido | B10 | ☐ |
| Medições 20 | Overhead de record de um comando representativo | B10 | ☐ |
| Medições 20 | CPU do dispositivo para handshake e comando | B10 | ☐ |
| Medições 20 | Memória do estado de sessão | B10 | ☐ |
| Docs 22 | 1. README | P12 | ☐ |
| Docs 22 | 2. Arquitetura | P11 | ☐ |
| Docs 22 | 3. Threat model | R14 | ☐ |
| Docs 22 | 4. Especificação do protocolo | S11 | ☐ |
| Docs 22 | 5. Especificação PKI e política | P10 | ☐ |
| Docs 22 | 6. Análise de segurança | R12 | ☐ |
| Docs 22 | 7. Relatório de testes | S12 | ☐ |
| Docs 22 | 8. Contribution statement | R13 | ☐ |
| Docs 22 | 9. Limitações | R13 | ☐ |
| Entrega 21 | ZIP com as 9 pastas e README, sem CA viva, passwords ou chaves reutilizáveis | P12 | ☐ |
| Entrega 21 | Script que gera PKI de demo nova e identidades exemplo | P06 | ☐ |
| Ameaças 6 | Threat model documentado antes de implementar os mecanismos | R03 | ☐ |
| Ameaças 6 | Discussão do ataque relay e limites do RSSI | R14 | ☐ |
