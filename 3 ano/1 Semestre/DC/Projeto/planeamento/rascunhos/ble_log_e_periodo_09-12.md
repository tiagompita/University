# ble_service sem valores no log e período de 60 s por omissão (09/12, noite)

## 1. `components/ble_service/ble_service.c` (código do Dinis, decidido na app)

### SUBSTITUI as linhas 176-180 (log da escrita recebida)
```c
        const char *clean_val = rx_buf + prefix_len;
        // so o id e o tamanho: um segredo escrito na caracteristica errada nao pode ir para o log
        if (is_secret_param(param)) {
            ESP_LOGI(TAG, "Credencial/segredo (param %d) recebido via BLE [OCULTO POR RNF6']", param);
        } else {
            ESP_LOGI(TAG, "Parâmetro %d recebido via BLE (%u bytes)", param, (unsigned)strlen(clean_val));
        }
```

### SUBSTITUI a linha 196 (valor rejeitado)
```c
            ESP_LOGW(TAG, "Param %d rejeitado pelo módulo config (err=%s)", param, esp_err_to_name(err));
```

Fica igual: tudo o resto do `ble_service.c`. Os segredos continuam sem tamanho no log (o tamanho de
uma password também é informação). O `is_secret_param()` continua a ser usado.

Teste em placa (2 min, telemóvel com o nRF Connect, cartão na placa):
1. escrever no URI `v1|mqtt://192.168.1.207:1883` (aceite, igual ao atual): log "Parâmetro 4
   recebido via BLE (25 bytes)";
2. escrever no URI `v1|abc` (rejeitado): log "Parâmetro 4 recebido via BLE (3 bytes)" e "Param 4
   rejeitado ... ESP_ERR_INVALID_ARG", sem o `abc` no log.

Mensagem neutra para o Dinis (para colar):
> No `ble_service.c`, o log de uma escrita BLE num parâmetro que não é segredo passou a mostrar só
> o número do parâmetro e o tamanho do valor, e não o valor. Motivo: se alguém escrever a password
> por engano na característica do URI, ela é rejeitada mas ficava escrita em claro no log série.
> O log de valor rejeitado passou também a indicar o número do parâmetro. Mais nada mudou.

## 2. Período de 60 s por omissão (o do RNF8 e da entrega)

### SUBSTITUI em `components/config/config.c`, linha 45
```c
#define DEFAULT_PERIOD_S    60
```

### SUBSTITUI em `sdcard/config.json` (exemplo do repo, não é o do cartão)
`"sample_period_s": 30,` passa a `"sample_period_s": 60,`

Ver também (não pedido, para decidir): o exemplo ainda tem `"uri": "mqtt://test.mosquitto.org:1883"`,
enquanto o código passou a ter o URI vazio por omissão (95d991b). Quem copiar o exemplo para o
cartão publica num broker público.

Placa: já está a 60 s (eco do config/status às 17:42, `sample_period_s` 60). Não li o config.json
do cartão.

Commits: um para o `ble_service` e outro para o período, cada um compilado de raiz.
