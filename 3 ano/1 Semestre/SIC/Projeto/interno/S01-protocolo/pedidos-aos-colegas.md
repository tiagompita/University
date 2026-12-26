# O que a sessão segura precisa das outras frentes

## Alexandre: transporte BLE

Uma ligação GATT real entre dois portáteis Linux, com esta interface dos dois lados:

```python
class Transport:
    async def send(self, canal: str, msg: bytes) -> None: ...
    async def recv(self, canal: str, timeout: float) -> bytes: ...
    async def close(self) -> None: ...
```

- `canal` é "handshake" ou "record" (uma característica GATT para cada).
- `msg` é sempre a mensagem completa, até 4096 bytes. A fragmentação fica dentro do transporte.
- As mensagens chegam inteiras e pela ordem de envio. Se um fragmento faltar, vier fora de ordem ou exceder o limite, ou se o tempo acabar, é lançada `TransportError`.

Está pronto quando uma mensagem de 4096 bytes for e voltar sem alterações entre os dois portáteis.

## Gonçalo: certificados

1. Um script que gere, numa pasta fora do git: CA raiz, CA intermédia, um certificado de dispositivo e um de utilizador (ECDSA P-256), com as chaves privadas. Para os testes, também um expirado, um self-signed e um revogado.
2. Uma função de validação:

```python
@dataclass(frozen=True)
class Identidade:
    id: bytes          # 16 bytes
    tipo: str          # "device", "user-client" ou "gateway"
    chave_publica: ec.EllipticCurvePublicKey

def validar_cadeia(cadeia: list[bytes], tipo_esperado: str, agora: datetime) -> Identidade: ...
```

- `cadeia` são os certificados em DER: primeiro o da entidade, depois a CA intermédia.
- Verifica cadeia, validade, key usage, extended key usage, tipo e revogação. Qualquer falha lança `CertificadoInvalido`; nunca devolve uma identidade parcial.

Está pronto quando aceitar o certificado válido e rejeitar os três maus.
