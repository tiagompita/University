<!--
COMO USAR ESTE FICHEIRO
- Preenche cada ____ . Onde há uma escolha, apaga a opção que não queres.
- Os comentários como este são notas para ti. Apaga-os todos antes de o ficheiro ir para docs/protocolo.md.
- Ordem: 1 (ler), 3, 4, 5, 6, 7 e, no fim, 2. Conta com 1 a 2 horas.
- Se ficares preso numa pergunta, deixa ____ e segue.
-->

# Especificação do protocolo (v1)

O cliente inicia sempre a ligação. O dispositivo é o servidor GATT. A mesma sessão é usada pelo gateway quando atua como cliente.

## 1. Tipos e tamanhos

<!-- Esta tabela já está feita. São os tipos que vais usar em todo o código da S02 à S06. -->

| Valor | Tipo em Python | Tamanho (bytes) |
|---|---|---|
| Nonce do handshake | `bytes` (aleatório) | 32 |
| Chave pública efémera X25519 | `bytes` | 32 |
| Segredo partilhado X25519 | `bytes` | 32 |
| Hash SHA-256 (transcript) | `bytes` | 32 |
| Assinatura ECDSA P-256 (DER) | `bytes` | até 72 |
| Certificado X.509 (DER) | `bytes` | cerca de 450 a 550 |
| Cadeia (certificado final e CA intermédia) | `list[bytes]` | cerca de 1000 |
| Confirmação de chave (HMAC-SHA256) | `bytes` | 32 |
| Chave AES-128-GCM | `bytes` | 16 |
| Chave ChaCha20-Poly1305 | `bytes` | 32 |
| Nonce AEAD (IV) | `bytes` | 12 |
| Tag AEAD | `bytes` | 16 |
| Identificador de utilizador ou dispositivo | `bytes` | 16 |
| Identificador de sessão | `bytes` | 8 |
| Versão, suite, tipo de mensagem | `int` | 1 |
| Número de sequência | `int` | 8 |

## 2. Decisões

<!-- Preenche no fim. Uma frase de justificação chega. As propostas são as do PLANO.md, sec. 7. -->

| Decisão | Escolha | Justificação |
|---|---|---|
| D1 Formato e tamanho máximo | CBOR determinístico, máximo ____ bytes | ____ |
| D2 Versão e suites | Versão ____; suites ____ | ____ |
| D2 Versão obsoleta, sempre rejeitada | ____ | ____ |
| D3 Certificados | Cadeia completa, fragmentada pelo transporte | ____ |
| D5 Janela de replay | ____ | ____ |

## 3. Mensagens do handshake

<!--
A ideia: três mensagens.
  1. O cliente diz o que suporta e manda a sua chave efémera.
  2. O dispositivo escolhe, manda a sua chave efémera e prova quem é.
  3. O cliente prova quem é.
Só depois da 3 verificada é que o dispositivo aceita comandos.
A mensagem 1 está preenchida como exemplo.
-->

### 3.1 ClientHello (cliente para dispositivo)

| Campo | Tipo | Tamanho | Para que serve |
|---|---|---|---|
| tipo | `int` | 1 | Identifica a mensagem (1) |
| versoes | `list[int]` | 1 cada | Versões que o cliente suporta |
| suites | `list[int]` | 1 cada | Suites que o cliente suporta, por ordem de preferência |
| nonce_c | `bytes` | 32 | Torna o handshake único do lado do cliente |
| efemera_c | `bytes` | 32 | Metade do cliente no acordo de chaves |

### 3.2 DeviceHello (dispositivo para cliente)

<!-- Pistas: o que responde a cada campo do ClientHello? O que prova a identidade? O que prova que as chaves são iguais? -->

| Campo | Tipo | Tamanho | Para que serve |
|---|---|---|---|
| tipo | `int` | 1 | Identifica a mensagem (2) |
| versao | ____ | ____ | ____ |
| suite | ____ | ____ | ____ |
| id_sessao | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ |
| cadeia_d | ____ | ____ | ____ |
| assinatura_d | ____ | ____ | ____ |
| confirmacao_d | ____ | ____ | ____ |

Tamanho aproximado da mensagem: ____ bytes.

<!-- Soma os campos. O total tem de caber no máximo que escolheres na D1. -->

### 3.3 ClientAuth (cliente para dispositivo)

<!-- Os certificados revelam quem é o utilizador. Se esta mensagem for em claro, quem está à escuta sabe quem se ligou. -->

| Campo | Tipo | Tamanho | Para que serve |
|---|---|---|---|
| tipo | `int` | 1 | Identifica a mensagem (3) |
| ____ | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ |
| ____ | ____ | ____ | ____ |

Esta mensagem segue: em claro / cifrada com as chaves do handshake. Motivo: ____

## 4. Assinaturas e derivação de chaves

O transcript é o conjunto dos bytes trocados até ao momento, pela ordem de envio. O que se assina é o hash do transcript.

<!-- Porque é que se assina tudo e não só as chaves efémeras? Pensa num atacante que apaga a suite mais forte do ClientHello. -->

| Assinatura | Cobre | Texto de contexto |
|---|---|---|
| assinatura_d | ClientHello e DeviceHello até ____ | `SecureLabBLE v1 device` |
| assinatura_c | ____ | ____ |

O texto de contexto é diferente em cada lado porque ____.

<!-- Pista: o que acontecia se alguém devolvesse ao cliente a assinatura que ele próprio fez? -->

As chaves são derivadas em duas fases, porque quando o dispositivo responde ainda não sabe quem é o cliente:

| Fase | Entrada do HKDF | Ligada a | Chaves obtidas |
|---|---|---|---|
| Handshake | Segredo partilhado X25519 | Transcript até ____ | Chaves de confirmação do dispositivo e do cliente (e de cifra da ClientAuth, se for cifrada) |
| Aplicação | Segredo da fase anterior | Transcript até ____, que já inclui as duas identidades | `chave_c2d`, `iv_c2d`, `chave_d2c`, `iv_d2c` |

São usadas chaves diferentes em cada direção porque ____.

As chaves privadas efémeras são eliminadas quando ____. Isto garante forward secrecy porque ____.

## 5. Record protegido

| Campo | Tipo | Tamanho | Cifrado ou em claro | Autenticado |
|---|---|---|---|---|
| versao | `int` | 1 | Em claro | Sim |
| tipo | `int` | 1 | ____ | ____ |
| id_sessao | ____ | ____ | ____ | ____ |
| seq | ____ | ____ | ____ | ____ |
| comprimento | `int` | 2 | ____ | ____ |
| conteudo | `bytes` | variável | ____ | ____ |
| tag | `bytes` | 16 | Em claro | Não se aplica |

O nonce AEAD de cada record é obtido por: iv da direção XOR ____.

Overhead por record: ____ bytes.

Regras do recetor:

- Número de sequência já recebido: ____
- Número de sequência fora da janela: ____
- A janela só é atualizada depois de ____.

<!-- Pista para a última: se atualizares antes de verificar a tag, um atacante manda um record falso com seq enorme. O que acontece aos records verdadeiros? -->

## 6. Estados da sessão

| Estado do dispositivo | Aceita | Passa a |
|---|---|---|
| À espera | ClientHello | À espera do ClientAuth |
| À espera do ClientAuth | ____ | ____ |
| Estabelecida | ____ | ____ |
| Fechada | Nada | |

| Estado do cliente | Aceita | Passa a |
|---|---|---|
| ClientHello enviado | ____ | ____ |
| Estabelecida | ____ | ____ |
| Fechada | Nada | |

Qualquer mensagem fora da tabela: ____

Limites:

- Tempo máximo do handshake: ____ s
- Tempo máximo sem atividade: ____ s
- Renovação de chaves ao fim de ____ records
- Ao esgotar os números de sequência: ____

## 7. Erros

<!-- Regra da sec. 19: falhar sempre fechado. A segunda coluna diz o que o outro lado fica a saber. Dar pormenor a mais ajuda o atacante. -->

| Situação | Resposta enviada | Estado seguinte |
|---|---|---|
| Versão ou suite não suportada | ____ | Fechada |
| Certificado inválido, expirado ou revogado | ____ | ____ |
| Assinatura inválida | ____ | ____ |
| Confirmação de chave errada | ____ | ____ |
| Tag AEAD inválida num record | ____ | ____ |
| Record repetido | ____ | ____ |
| Mensagem malformada ou grande demais | ____ | ____ |
