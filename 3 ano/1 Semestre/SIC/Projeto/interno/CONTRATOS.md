# Contratos entre frentes

Cada contrato descreve o que uma frente fornece às restantes: dados de entrada, resultado, erros possíveis e garantias de segurança. O contrato não descreve a implementação.

Os contratos são fechados na reunião de decisões e só podem ser alterados com o acordo das duas frentes envolvidas. Depois disso, a frente fornecedora de cada contrato publica um fake em `tests/fakes/`. Até à integração, as restantes frentes desenvolvem e testam sobre esse fake.

## Estrutura de cada contrato

- Frente fornecedora e frentes utilizadoras
- Operações, com entradas, resultado e erros de cada uma
- Garantias (por exemplo, rejeição de qualquer assinatura inválida ou de mensagens acima de N bytes)
- Reason codes possíveis
- Localização do fake e comportamento simulado
- Estado: rascunho, fechado (com data) ou alterado (com a data)

## Lista de contratos

| # | Contrato | Fornecedor | Utilizadores | Fake |
|---|---|---|---|---|
| C1 | Transporte: envio e receção de mensagens completas, com a fragmentação tratada internamente | W1 | W2 | Transporte em memória e cliente BLE simulado (B02, B15) |
| C2 | Sessão segura: estabelecimento, envio e receção de records, terminação e identificação da entidade remota | W2 | W1, W4 | Sessão de teste sem cifra (S14) |
| C3 | Validação da cadeia de certificados, com devolução da identidade verificada (ID de 128 bits e tipo) | W3 | W2 | Mini-PKI de teste (P14) |
| C4 | Formato do grant e verificação face à identidade da sessão e ao contexto | W3 e W4 | W1, W4 | Grants de exemplo assinados (P14) |
| C5 | Revogação e política: formato, número de versão e rejeição de versões anteriores | W3 | W1 | Revogações de exemplo (P14) |
| C6 | Formato dos pedidos e respostas e lista de reason codes | W4 | Todas | Não aplicável (apenas formato) |
| C7 | Decisão de autorização: a partir da identidade, do grant, da ação, do recurso e do contexto, devolve permitido ou negado com o motivo | W4 | W1 | Decisor simulado com negação por omissão (R16) |
| C8 | Execução de uma operação no dispositivo | W1 | W4 | Não aplicável |
