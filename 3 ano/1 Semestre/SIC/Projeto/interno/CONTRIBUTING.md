# Regras de contribuição

## Fluxo de trabalho

1. Seleção de uma tarefa no Excel (por exemplo, S03).
2. Execução local dos testes (`pytest`) e das verificações (`pre-commit run --all-files`).
3. Commit e push diretos no `main`, com o ID da tarefa no início da mensagem (por exemplo, "S03: handshake"). Não são necessários PRs nem aprovações.
4. Correção imediata das falhas do CI por quem fez o push.
5. Atualização da tarefa no Excel no próprio dia, apenas na folha do próprio elemento, incluindo as horas efetivas.

Os commits são pequenos e realizados pelo autor do código, porque o docente compara o histórico com a declaração de contribuições. Em trabalho a pares, a mensagem inclui `Co-authored-by: Nome <email>`.

## Critério de conclusão

Uma tarefa considera-se concluída quando está:

- Implementado: código integrado no `main`
- Testado: teste em `tests/` aprovado no CI
- Evidência: logs, traces ou capturas de ecrã em `docs/evidence/<ID>/`
- Documentado: secção correspondente em `docs/` concluída
- Revisto: código lido por um elemento diferente do autor

## Contratos e fakes

As interfaces entre frentes estão descritas em CONTRATOS.md. Qualquer alteração a um contrato requer o acordo das duas frentes envolvidas.

Cada frente disponibiliza em `tests/fakes/` uma implementação de teste do que fornece às restantes. Até à integração, o desenvolvimento é feito sobre esses fakes.

Os fakes são de uso exclusivo nos testes. A sessão de teste não aplica cifra, pelo que a sua utilização fora dos testes constitui uma falha de segurança grave.

## Correções em código de outra frente

Os erros detetados em código de outra frente são, por regra, corrigidos pelo autor, após aviso por mensagem ou issue. Desta forma, o autor mantém o conhecimento da sua componente e o histórico de commits reflete a contribuição de cada elemento.

Correções diretas por outro elemento limitam-se a casos pequenos ou urgentes e são comunicadas ao autor da frente.

## Decisões

As decisões de design (D0 a D10) são registadas em docs/decisions.md, com data, opções consideradas, escolha e justificação. Este registo serve de base à análise de segurança e à preparação da defesa.

## Segredos

- Não é permitido o commit de chaves privadas, passwords, seeds de TOTP ou certificados gerados. A PKI de demonstração é sempre gerada por script.
- O `.gitignore` e o hook `detect-private-key` cobrem os casos mais comuns, mas não dispensam a verificação do conteúdo de cada commit.
- Em caso de fuga, o grupo deve ser informado de imediato. A remoção do ficheiro num commit posterior não é suficiente, porque o conteúdo permanece no histórico. É necessário gerar novo material e limpar o histórico antes de uma eventual publicação do repositório.

## Código externo

Bibliotecas, excertos de código e ferramentas de terceiros são registados (origem e licença) na secção de reconhecimentos do README, conforme a sec. 26.
