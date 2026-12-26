# SecureLabBLE: Plano de projeto

Grupo: Tiago (120152), Gonçalo Freitas (85101), Alexandre Sério (42339) e Rúben Pequeno (102480).

O estado das tarefas, os prazos e as horas são mantidos no Excel partilhado (SecureLabBLE_Tracker.xlsx). As referências a secções (por exemplo, "sec. 7.2") remetem para o enunciado.

## 1. Resumo

O projeto consiste no desenvolvimento de um sistema de acesso por BLE a equipamentos de um laboratório. Cada pedido é autenticado com certificados X.509 emitidos por uma autoridade própria, autorizado no próprio dispositivo com base num grant assinado e protegido contra alteração e replay por uma sessão segura sobre GATT, com uma estrutura semelhante à do TLS 1.3. O sistema suporta também a revogação de certificados e de grants.

A grelha de avaliação contempla apenas a componente obrigatória. As extensões opcionais (audit log, firewall, NIDS, resposta a incidentes) não constam da grelha, e o bónus de até 10% aplica-se aos itens da sec. 25. A prioridade é, por isso, concluir, testar e documentar a componente obrigatória antes de qualquer extensão.

## 2. Componentes

| Componente | Pasta | Função |
|---|---|---|
| Security Authority | authority/ | Geração da CA, emissão de certificados X.509, de grants, de políticas assinadas e da lista de revogação. Funciona offline e não participa nas operações BLE |
| Security Gateway | gateway/ | Registo de dispositivos e utilizadores e distribuição da política e das revogações. Não é necessário em cada operação |
| Protected Device | device/ | Servidor GATT. Executa o handshake e decide localmente sobre cada pedido. Inclui pelo menos 2 tipos de dispositivo e 6 operações, com estados normal e manutenção |
| User Client | client/ | Autenticação local (password, com TOTP no caso do técnico), descoberta BLE, sessão, envio do grant e dos pedidos. Apresenta a decisão e o respetivo motivo |
| Ataques e testes | attacks/, tests/ | Ataques controlados (sec. 17) e testes automáticos (sec. 20) |

Os papéis obrigatórios são Lab Operator (operações de rotina), Technician (configuração e manutenção, com segundo fator) e Auditor (consulta do estado de segurança).

A demonstração requer pelo menos três máquinas com BLE e uma ligação GATT real. Uma implementação baseada apenas em TCP não é aceite.

## 3. Conteúdos da unidade curricular abrangidos

| Tema | Aplicação no projeto |
|---|---|
| C1 Vulnerabilidades e incidentes | Threat model e ataques controlados |
| C2 Isolamento, defesa em profundidade, privilégio mínimo | Zonas de confiança e decisão local em cada dispositivo |
| C3 Cifra simétrica e hashing | AEAD, hash de passwords, HKDF |
| C4 Assinaturas digitais | Transcript do handshake e grants assinados |
| C5 PKI e X.509 | CA, perfis de certificado, validação, revogação |
| C6 Autenticação | Autenticação local com 2FA, autenticação mútua, proteção contra replay e downgrade |
| C7 Controlo de acesso | RBAC com contexto, PDP/PEP, negação por omissão, separação de funções |
| C8 Sessões seguras | ECDHE, derivação de chaves, record layer, números de sequência, rekey |
| C9 Redes de sensores | Advertising, GATT, MTU, provisionamento |

Segundo a sec. 27 do enunciado, o BLE é tratado como um canal não confiável. A proximidade ao dispositivo não constitui prova de identidade e o emparelhamento BLE funciona, no máximo, como camada de proteção adicional.

## 4. Marcos

As datas constam do Painel do Excel.

| Marco | Critério de conclusão |
|---|---|
| M0 | Repositório e CI em funcionamento, spike BLE realizado com base no guião P/09 |
| M1 | Decisões D0 a D9 tomadas, primeiras especificações e contratos fechados, rascunho do threat model |
| M2 | Componente de cada frente aprovada nos testes sobre o transporte em memória |
| M3 | Sistema em funcionamento sobre BLE real, com os 7 passos da demonstração executados do início ao fim |
| M4 | Componente obrigatória concluída: testes da sec. 20, ataques, medições e sessão de red team. As extensões só se iniciam a partir deste marco |
| M5 | Os 9 documentos concluídos e dois ensaios da demonstração com PKI nova numa máquina limpa |
| Entrega | ZIP verificado, sem chaves nem passwords. |
| Defesa | Preparação da apresentação e da demonstração |

Numa primeira fase, avançam as tarefas que não dependem de decisões: spike BLE e transporte em memória (W1), funções de criptografia (W2), geração da CA (W3), autenticação local e repositório (W4).

Caso a integração não esteja funcional no marco M3, as tarefas opcionais são suspensas e todos os elementos passam a trabalhar na integração.

## 5. Avaliação

| Área (sec. 24) | Peso | Responsável |
|---|---|---|
| Arquitetura, threat model, defesa em profundidade | 15% | Rúben (threat model) e Gonçalo (arquitetura) |
| BLE, máquinas de estado, robustez | 10% | Alexandre |
| Criptografia e sessão segura | 20% | Tiago |
| PKI, autenticação, revogação | 20% | Gonçalo (Rúben na autenticação local) |
| Controlo de acesso e política | 20% | Rúben |
| Testes, reprodutibilidade, documentação, demonstração | 15% | Todos |

- A nota é negativa se não forem cumpridos os requisitos da sec. 24.1: autenticação mútua com certificados, chaves de sessão obtidas por ECDH efémero, AEAD em pedidos e respostas, rejeição de replay, autorização local com três papéis, revogação e três ataques com resultados observáveis. O indicador de requisitos mínimos da folha Painel deve atingir 100% no marco M4.
- Uma falha que permita operações de alto risco sem autenticação ou autorização pode limitar a nota, independentemente do restante trabalho. Por esse motivo, todas as verificações falham de forma fechada e dispõem de testes negativos, e está prevista uma sessão de red team.
- O docente compara a declaração de contribuições com o histórico de commits. Cada elemento faz commit do seu próprio trabalho e regista as horas efetivas no Excel.
- O enunciado não define o formato da defesa, indicando apenas que decorre na semana normal de exames e que a demonstração final (sec. 23) deve ser reproduzível. A preparação assume que cada elemento conhece a sua frente em detalhe e o funcionamento geral do sistema.

## 6. Distribuição do trabalho

| Frente | Responsável | Âmbito | Extensão (condicional) |
|---|---|---|---|
| W1 Transporte BLE, dispositivo e gateway | Alexandre | Spike BLE, transporte em memória, fragmentação, servidor GATT, cliente BLE, emuladores, gateway, interfaces do dispositivo e do gateway, integração, medições, registo de decisões | Comparação com os modos de pairing |
| W2 Sessão segura e criptografia | Tiago | Especificação do protocolo, funções de criptografia, handshake, derivação de chaves, record layer, ciclo de vida da sessão, downgrade, testes, ataques 2 e 3, relatório de testes | Identificadores BLE rotativos |
| W3 PKI, autoridade e revogação | Gonçalo | Especificação da PKI, CA e emissão de certificados, validação, revogação, grants e políticas, script da PKI, testes, ataques 1 e 5, arquitetura, README e ZIP | Audit log |
| W4 Controlo de acesso, cliente e autenticação local | Rúben | Repositório, threat model, formato das mensagens, motor de política, verificação de grants, autenticação com TOTP, interface do cliente, testes por papel, ataques 4 e 6, análise de segurança, declaração de contribuições | Firewall e ataque 7 |

A distribuição está equilibrada sem contar com as extensões. Caso estas não sejam realizadas, a carga mantém-se equivalente entre elementos.

No Excel, cada elemento dispõe de uma folha própria onde atualiza o estado das suas tarefas; as tarefas conjuntas têm uma folha dedicada. As folhas Painel e Requisitos atualizam-se automaticamente. Na folha Decisões, o estado é atualizado à mão.

A integração fica a cargo do Alexandre, o que requer um portátil Linux com Bluetooth funcional e disponibilidade durante a integração. Caso não seja possível, a atribuição é revista na reunião de arranque.

### 6.1 Desenvolvimento em paralelo

Algumas componentes dependem de outras: o handshake requer a validação de certificados e o dispositivo requer a sessão e a política. Para evitar bloqueios, cada frente define previamente um contrato (entradas, saídas e garantias da sua componente) e disponibiliza uma implementação de teste ("fake") com o mesmo comportamento externo.

1. Desenvolvimento das tarefas sem dependências.
2. Fecho dos contratos em CONTRATOS.md e publicação dos fakes (tarefas B15, S14, P14 e R16).
3. Desenvolvimento e testes de cada frente sobre os fakes das restantes. Até à integração, nenhuma tarefa depende do código real de outra frente.
4. Integração, com substituição dos fakes pelas componentes reais. As divergências na interpretação dos contratos manifestam-se nesta fase.

Os fakes residem em tests/fakes/ e não podem ser utilizados fora dos testes. O caso mais crítico é a sessão de teste, que não aplica cifra.

| Contrato | Fornecedor | Utilizadores |
|---|---|---|
| Transporte: envio e receção de mensagens completas, com a fragmentação tratada internamente | W1 | W2 |
| Validação da cadeia de certificados, com devolução da identidade verificada | W3 | W2 |
| Formato do grant e verificação face à identidade da sessão e ao contexto | W3 e W4 | W1, W4 |
| Formato dos pedidos e respostas e lista de reason codes | W4 | Todos |
| Execução de uma operação no dispositivo | W1 | W4 |

## 7. Decisões de design

Cada decisão tem um responsável. Os prazos constam da folha Decisões do Excel. A decisão e a respetiva justificação são registadas em docs/decisions.md. A última coluna apresenta uma proposta inicial para discussão. As decisões que permaneçam em aberto depois do prazo adotam essa proposta.

| # | Decisão | Responsável | Proposta inicial |
|---|---|---|---|
| D0 | Linguagem e bibliotecas (BLE e criptografia) | Alexandre | Python 3.11, cryptography, bleak no cliente, servidor GATT com base no guião P/09 (BlueZ D-Bus) e bless como alternativa, argon2-cffi, pyotp, pytest. O WSL2 não é adequado por não suportar Bluetooth |
| D1 | Formato das mensagens e tamanhos máximos | Tiago | CBOR determinístico, compacto e com codificação única para cada mensagem, o que simplifica a assinatura |
| D2 | Versões e suites suportadas e versão considerada obsoleta | Tiago | X25519, HKDF-SHA256, AES-128-GCM (ChaCha20-Poly1305 como alternativa) e ECDSA P-256. Uma versão obsoleta definida apenas para ser rejeitada no teste de downgrade |
| D3 | Transmissão das cadeias de certificados face ao MTU | Tiago | Envio completo com fragmentação. A cache de certificados fica como otimização posterior |
| D4 | Formato do grant, localização dos papéis, CA intermédia | Gonçalo | Grant assinado pela chave da policy-authority. Os papéis constam apenas do grant; o certificado identifica a entidade e o tipo de identidade. CA raiz com uma CA intermédia e chave de política separada da CA |
| D5 | Frescura dos pedidos e janela de replay | Tiago | Número de sequência por direção com janela reduzida, cache de request_id e timestamp com tolerância. Cada sessão utiliza chaves novas |
| D6 | Atributo de contexto da política | Rúben | Janela de manutenção para o técnico e modo do dispositivo |
| D7 | Seleção dos três ataques oficiais | Todos | Implementação dos seis casos e seleção dos três com melhores evidências |
| D8 | Distribuição da política e das revogações ao dispositivo | Gonçalo | O gateway estabelece uma sessão segura por BLE com certificado de gateway e é a única entidade autorizada a escrever na característica de gestão. O dispositivo verifica a assinatura e a versão |
| D9 | TOTP verificado apenas no cliente ou grant de técnico emitido após 2FA | Rúben | No mínimo, TOTP verificado no cliente e documentado como risco residual (ver secção 11) |
| D10 | Realização das extensões | Todos | Decisão do grupo, com a componente obrigatória concluída. Prioridade aos bónus da sec. 25, que contam explicitamente na avaliação; as extensões opcionais apenas com tempo disponível |

## 8. Ataques

O enunciado exige três dos casos 1 a 6 (os casos 7 e 8 dependem de extensões opcionais). Dado que os testes da sec. 20 cobrem a maior parte destes casos, são implementados scripts e descrições para os seis, dois por elemento das frentes W2, W3 e W4. No marco M4 são selecionados os três com melhores evidências; os restantes seguem em anexo. A demonstração inclui ainda os casos 2, 5 e 6.

| # | Ataque | Responsável |
|---|---|---|
| 1 | Certificado self-signed ou desconhecido | Gonçalo |
| 2 | Replay de um pedido cifrado ou de um grant | Tiago |
| 3 | Alteração do ciphertext, da tag, do número de sequência ou do handshake | Tiago |
| 4 | Downgrade de versão ou de suite | Rúben |
| 5 | Certificado ou grant revogado | Gonçalo |
| 6 | Tentativa de operação de técnico por um Lab Operator | Rúben |

Para cada ataque, o relatório apresenta o objetivo e os pré-requisitos, o input exato, o mecanismo de prevenção esperado, o resultado observado, os traces e o risco residual.

## 9. Extensões

As extensões só se iniciam após o marco M4, com a componente obrigatória concluída, e por decisão do grupo (D10). Os bónus da sec. 25 têm prioridade, por contarem explicitamente na avaliação. O enunciado não esclarece se as extensões opcionais das secs. 13 a 16 são valorizadas.

| Tarefa | Tipo | Condição |
|---|---|---|
| R15 Firewall com limitação de pedidos e ataque 7 | Opcional (sec. 14) | Decisão D10 e tempo disponível |
| P13 Audit log encadeado por hash, com checkpoints assinados | Opcional (sec. 13) | Decisão D10 e tempo disponível |
| B13 Comparação entre a proteção na aplicação e os modos de pairing | Bónus (sec. 25) | Componente obrigatória concluída |
| S13 Identificadores BLE rotativos associados à sessão | Bónus (sec. 25) | Componente obrigatória concluída |


## 10. Riscos

A lista completa consta da folha Riscos do Excel, que está oculta (botão direito num separador, Mostrar). Os três riscos principais são:

1. Instabilidade do BLE em modo periférico no Linux. Mitigação: spike concluído no arranque, fragmentação independente do MTU e dongle USB de reserva.
2. Integração tardia. Mitigação: transporte em memória e contratos fechados antes do desenvolvimento em paralelo.
3. Disponibilidade reduzida no Natal e sobreposição com outros exames. Mitigação: registo antecipado das indisponibilidades de cada elemento, alocação das tarefas mais flexíveis (testes e documentação) a esse período e um dia de margem antes do prazo.

## 11. Limitações conhecidas

1. Se o TOTP for verificado apenas no cliente, um cliente comprometido pode contornar esse passo, uma vez que o dispositivo não tem forma de confirmar que o segundo fator foi pedido. A alternativa consiste na verificação do TOTP pelo gateway e na emissão de grants de técnico de curta duração, o que exige que o gateway esteja disponível no momento da emissão (D9).
2. Um dispositivo offline continua a aceitar um grant revogado até receber a revogação do gateway, o que representa um compromisso entre disponibilidade e segurança (D6).
3. A validade dos grants e a janela de manutenção dependem do relógio do dispositivo.
4. O RSSI não constitui prova de proximidade (ataque relay). Este ponto é discutido no threat model (R14).
5. Em Python não é possível garantir a eliminação de segredos da memória. Esta limitação é documentada.

## 12. Regras de trabalho

- Uma tarefa considera-se concluída (Estado "Feito" no Excel) quando está: implementado (integrado no main), testado (teste aprovado no CI), evidência (em docs/evidence/<ID>/), documentado (secção em docs/) e revisto (código lido por um elemento diferente do autor).
- O trabalho é integrado por commit e push diretos no main, com o ID da tarefa no início da mensagem. Não são necessários PRs nem aprovações.
- Os testes são executados localmente antes do push. O CI corre após cada push e as falhas são corrigidas de imediato por quem o fez.
- Os erros detetados em código de outra frente são, por regra, corrigidos pelo autor, após aviso por mensagem ou issue. Correções diretas por outro elemento limitam-se a casos pequenos ou urgentes e são comunicadas ao autor da frente.
- Os commits são pequenos e realizados pelo autor do código. Em trabalho a pares, a mensagem inclui a linha Co-authored-by.
- Ponto de situação diário no grupo e reunião semanal de 30 minutos ao domingo para revisão do Excel.
- O Excel é atualizado no próprio dia, cada elemento apenas na sua folha.
- O repositório não contém chaves, passwords nem seeds de TOTP. A PKI é gerada pelo script da tarefa P06 e o ZIP é verificado na tarefa P12.
- Bibliotecas e código externos são registados (origem e licença) no momento da sua utilização (sec. 26).

## 13. Repositório

O repositório privado SecureLabBLE está alojado na conta do Tiago, com os quatro elementos como colaboradores. O ramo main aceita pushes diretos e a proteção limita-se a impedir force pushes e a eliminação do ramo, o que num repositório privado requer GitHub Pro, incluído no GitHub Student Developer Pack. A estrutura segue a sec. 21 e as regras de contribuição constam do CONTRIBUTING.md.

A eventual publicação do repositório no final do projeto requer o acordo dos quatro elementos. É recomendável confirmar previamente com o docente, dado que o enunciado pode ser reutilizado. Antes da publicação é necessário confirmar que nenhum commit contém chaves ou passwords, uma vez que o histórico completo fica visível.

## 14. Guiões das aulas reutilizados

| Guião | Utilização |
|---|---|
| P/09 (gatt_service.py, chat_client.py) | Servidor e cliente GATT com BlueZ D-Bus, base do spike B01 |
| P/08 | Validação de cadeias de certificados, base da tarefa P03 |
| P/10 | (D)TLS, referência para o handshake e o record layer |
| P/04 a P/07 | Hash, cifra simétrica e assimétrica, assinaturas, base da tarefa S02 |
| P/01, P/02 | Introdução ao BLE |
