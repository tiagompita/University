# `ECONODE_POWER_SAVE` ligada por omissão (por aprovar)

Nada disto está aplicado. Não mexe em nenhum `.c` nem `.h`: o `listen_interval` fica em 10, como está no `2967a8d`.

## Opção proposta: uma linha no `sdkconfig.defaults`

É o mais simples: o ficheiro já é onde estão os valores por omissão do projeto, e o Kconfig fica como está (`default n`), por isso quem quiser o firmware sem poupança só precisa de um ficheiro por cima.

Alternativa: `default y` no Kconfig. Também é uma linha, mas o texto de ajuda da opção ("Desligada, o firmware fica igual") deixava de descrever o caso por omissão.

### SUBSTITUI no fim do `sdkconfig.defaults` (acrescenta depois do bloco do DTLS)

```
# RNF8 / RF11: poupanca de energia ligada na versao de entrega
# (light sleep com DFS, Wi-Fi em modem sleep maximo, anuncio BLE a 1 s, luz de fundo com janela de 30 s)
CONFIG_ECONODE_POWER_SAVE=y
```

### SAI: `sdkconfig.power`

Deixa de fazer falta (a opção já vem ligada).

### NOVO: `sdkconfig.nopower`

```
# Firmware sem a poupanca de energia (para comparar consumos ou depurar pela USB-Serial/JTAG).
# idf.py -B <pasta nova> -D SDKCONFIG=<pasta nova>/sdkconfig -D SDKCONFIG_DEFAULTS="sdkconfig.defaults;sdkconfig.nopower" build
CONFIG_ECONODE_POWER_SAVE=n
```

## O que fica igual

- `components/config/Kconfig` (a opção e o `default n`).
- Todo o código: `main.c`, `display.c`, `wifi_manager.c`, `ble_service.c`.
- README, ADR e evidências: a documentação da poupança faz-se depois, noutro commit.

## Depois do "aprovo"

1. Apagar o `sdkconfig` do repo (o `sdkconfig.defaults` mudou).
2. Commit: `sdkconfig: ECONODE_POWER_SAVE ligada por omissao (RNF8, RF11)`.
3. Build de raiz pelo hash, nas duas configurações (por omissão e com o `sdkconfig.nopower`).
4. Gravar o binário desse hash e fazer a medição D2.
