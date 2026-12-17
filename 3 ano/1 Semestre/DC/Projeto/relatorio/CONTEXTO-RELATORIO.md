# Contexto do relatório final (EcoNode, grupo 10)

Levantado a 09/12/2026, antes de começar a escrever.

## O que o professor pediu

- Vale **25 %** da nota ("Documentação entregue (relatório, source code, ...)", enunciado v1.0, sec. 2.2.1). A defesa vale 75 % no total (25 % documentação + 50 % discussão), o GitHub 25 %.
- Relatório **sobre a solução final** produzida.
- **Sem limite formal de páginas**, mas claro e objetivo quanto à solução e aos resultados.
- **Citar** os materiais da versão final (evidências, ADR, ...) para o texto fluir e não duplicar informação.

Critérios da componente software/documentação (v1.0, sec. 2.2): cumprimento dos requisitos; conceção técnica e implementação; compreensão conceptual e documentação; inovação/complexidade. "Decisões de design devidamente fundamentadas" e "documentação completa e clara".

## O que os enunciados exigem que esteja documentado

| Exigência | Fonte | Capítulo do template | Material no repo |
|---|---|---|---|
| Dimensionamento do Message Buffer e comportamento com a capacidade esgotada | v1.0, sec. 2.1.3 | 3.3 | ADR 0001, 0002 |
| Revisão do dimensionamento se os metadados do RF4′ o tornaram inadequado | v2.0, sec. 5 | 3.3 | ADR 0002 (Atualização) |
| Escolha de transporte e implicações (sobrecarga, falhas, energia) | v1.0, sec. 2.1.3 | 6.3 | rf16-transportes.md |
| RF16: comparação com medições próprias (bytes, perda de ligação, restabelecimento, energia) | v2.0, RF16 | 6.3 | rf16-transportes.md, evidences/RF16 |
| Estratégia para registos antes da 1.ª sincronização SNTP | v2.0, RF4′ | 3.6 | ADR 0009 |
| RNF8: medições v1.0 e v2.0 nas mesmas condições + perfil de consumo (patamares e estado) + janelas | v2.0, RNF8 | 6.4 | evidences/RNF8/v1, v2 |
| Interfaces de gestão de energia do ESP-IDF v6 efetivamente usadas | v2.0, sec. 5 | 4.4 | arquitetura-v2.md |
| Task notification: justificar e distinguir sinalizar um evento de transportar dados | v2.0, sec. 5 | 3.7 | arquitetura-v2.md |
| Decisões de arquitetura com alternativas (mín. 5 ADR) | v1.0, sec. 2.1.3 | 3 | docs/adr (10 ADR) |
| Setup de demonstração em tempo real | v1.0, sec. 2.1.3 | 6.6 | dashboard/ |
| Campo de versão em todos os formatos externos; `config_version` | v1.0, sec. 2.1.3 | Ap. B | sdcard/config.json, payloads |
| Evolução v1.0 → v2.0: o que facilitou, o que dificultou, o que fariam diferente | v2.0, sec. 8 (avaliado na defesa) | 5 | analise-impacto.md |
| Utilização de IA declarada | v1.0, sec. 3.3 (integridade) | 7.4 | logs semanais no README |

## Estrutura escolhida e porquê

Baseada no que se vê nos modelos de relatório técnico do Overleaf (FEUP Projeto Integrador, IPB/ESTiG Projeto LEEC) e nos guias de relatório técnico de engenharia: introdução → requisitos/sistema → conceção (arquitetura, decisões) → implementação → validação/resultados → conclusões, com resumo, índice, acrónimos, referências e apêndices. Ajustes para este projeto:

- Capítulo próprio para a **evolução v1.0 → v2.0** (é o que a v2.0 mais valoriza).
- As decisões são resumidas e **ligadas aos ADR** (`\adr{}`), os resultados **ligados às evidências** (`\evid{}`), tudo na tag `v2.0`.
- Sem listas de figuras/tabelas, sem abstract em inglês, sem agradecimentos (o modelo FEUP também tira as listas).

## Pontos em aberto a resolver antes de escrever

1. **Onde e como se entrega.** O enunciado não diz (PDF no repo? eLearning?). Confirmar com o professor. Proposta: fonte em `docs/relatorio/` e PDF no repo na tag `v2.0`.
2. **Tag `v2.0` ainda não existe.** Os links do relatório só funcionam depois de a criarem.
3. **ADR 0005, 0007, 0008, 0009 e 0010 estão "proposto".** Num relatório da solução final soa a decisão por fechar; decidir se passam a "aceite".
4. **RNF1, RNF2, RNF5, RNF6, RNF7 sem evidência** na tabela do README. O relatório tem de dizer como foram verificados ou assumir que são "funcional" sem prova.
5. **RNF8:** cumprido só com o potenciómetro na metade de baixo; o binário entregue não é o medido. Tem de estar escrito com todas as condições, sem suavizar; é a pergunta mais provável na defesa.
6. **Coerência com o README** na tag: estados e números iguais nos dois sítios.
