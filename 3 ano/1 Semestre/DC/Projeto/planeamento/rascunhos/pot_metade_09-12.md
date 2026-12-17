# Potenciómetro: metade de baixo apaga, metade de cima fica sempre acesa (09/12)

Regra pedida pelo Tiago:
- **metade de baixo** (do mínimo até meio): a luz apaga 30 s depois do último toque (BOOT ou
  mexer no potenciómetro), como agora;
- **metade de cima** (de meio até ao máximo): a luz fica sempre acesa.

"Meio" é o meio da escala útil já medida para o brilho: (350 + 3100) / 2 = **1725** de leitura
bruta. Só se aplica com a `ECONODE_POWER_SAVE` ligada; sem ela a luz já está sempre acesa.

Ideia: na metade de cima, cada leitura do potenciómetro (de 100 em 100 ms, com a luz acesa) conta
como um toque e renova a janela dos 30 s. Assim, ao descer para a metade de baixo, a luz ainda fica
30 s acesa. Sem isto apagava no instante em que se passa o meio, porque com a luz acesa o
potenciómetro não renova a janela.

## `components/display/display.c`

### SUBSTITUI o bloco dos defines da poupança (linhas 138-144)
```c
#if CONFIG_ECONODE_POWER_SAVE
// na metade de baixo do potenciometro a luz apaga este tempo depois do arranque e de cada toque
#define BACKLIGHT_ON_MS         30000
// as escuras, uma volta do potenciometro maior do que isto acende a luz (o ruido parado e ~30)
#define POT_WAKE_DELTA          200
// da metade da escala util para cima a luz nao apaga
#define POT_ALWAYS_ON_RAW       (BRIGHT_RAW_MIN + (BRIGHT_RAW_SPAN / 2))
#endif
```

### NOVO na `brightness_task`, logo a seguir a `bright.ema = ema_update(bright.ema, raw);` (linha 752)
```c
#if CONFIG_ECONODE_POWER_SAVE
        // na metade de cima conta como um toque continuo: ao descer, a luz ainda fica 30 s
        if (bright.ema >= POT_ALWAYS_ON_RAW) {
            atomic_store(&backlight_wake_tick, (uint_fast32_t)xTaskGetTickCount());
        }
#endif
```

Fica igual: o `backlight_wanted()`, o `pot_moved()`, o resto do ciclo da `brightness_task`, o BOOT,
o brilho pelo potenciómetro e a passkey.

Como se comporta:
- **Arranque com o potenciómetro em cima:** a luz está acesa nos primeiros 30 s, cada leitura
  renova a janela e a luz nunca apaga.
- **Às escuras, rodar para a metade de cima:** a volta passa os 200 do `pot_moved()`, a luz acende,
  o `bright.ema` sobe acima de 1725 e a janela passa a ser renovada.
- **Voltar para a metade de baixo:** a luz apaga 30 s depois da última leitura acima de 1725.
- **Parado perto do meio:** o ruído do ADC (~30) pode fazer o `bright.ema` cruzar os 1725, mas cada
  cruzamento para cima só renova a janela. A luz apaga 30 s depois de ficar abaixo do meio e, às
  escuras, não volta a acender sozinha (o `pot_moved()` pede 200). Não pisca.

## Energia
- Na metade de cima a luz fica acesa e a `brightness_task` acorda de 100 em 100 ms em vez de
  500 ms. Não está medido: o PPK2 foi devolvido.
- O RNF8 (13,68 mA) foi medido com a luz apagada. Isto equivale à metade de baixo: o potenciómetro
  estava "a meio" e a luz apagava. Com esta regra, o "a meio" tem de ficar abaixo de 1725.

## Documentação (no mesmo commit)
- **README, linha do RF6:** "validado (na metade de baixo do potenciómetro a luz apaga 30 s depois
  do último toque no BOOT ou no potenciómetro; na metade de cima fica sempre acesa)".
- **README, linha do RF11:** "luz de fundo com janela de 30 s" passa a "luz de fundo com janela de
  30 s na metade de baixo do potenciómetro".
- **README, limitações (linha 123):** "A luz de fundo acesa pelo potenciómetro às escuras não foi
  medida." passa a "O consumo com a luz sempre acesa (metade de cima do potenciómetro) não foi
  medido; o RNF8 foi medido com a luz apagada (metade de baixo)."
- **`docs/evidences/RNF8/v2/README.md`:**
  - a linha "Potenciómetro" passa a "na metade de baixo; a luz de fundo apaga 30 s depois do
    arranque e fica apagada";
  - em "O que não foi medido", "o potenciómetro que acende a luz às escuras" passa a "a luz sempre
    acesa na metade de cima do potenciómetro".

## Teste em placa (2 min)
1. Rodar para o mínimo e esperar 30 s: a luz apaga.
2. Rodar para o máximo: a luz acende e fica acesa mais de 1 min.
3. Voltar ao mínimo: a luz continua acesa ~30 s e depois apaga.
