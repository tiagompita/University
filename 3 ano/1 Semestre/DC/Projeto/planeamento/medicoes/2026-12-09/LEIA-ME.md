# Captura com a app da Nordic (09/12, manhã)

- Ficheiro: `ppk2-mediçao-11.82mA avg.ppk2` (Power Profiler, formato 2, 100 kHz, 600,0 s, 08:48:41 a 08:58:41).
- Firmware: f3222b5 + sdkconfig.knobs (janela do Wi-Fi, valores da entrega do branch rnf8-janelas), mqtt, 60 s.
- Montagem: 5,0 V no pino 5V, dois condensadores de 100 µF, USB desligado, potenciómetro a meio.
- Média dos 600 s (calculada do session.raw): **14,38 mA**. O "11,82 mA" do nome é o valor que a app mostrou numa seleção, não a média da captura inteira.
- Por minuto: 16,74 13,86 13,77 15,65 13,60 13,45 13,85 15,04 14,54 13,30 mA. O 1.º minuto apanha o fim do arranque (boot 8805 às 08:47:52). Minutos 2 a 10: 14,12 mA.
- Mínimo 8,80 mA, máximo 368 mA.
- Telemetria durante a captura: 9 leituras (seq 90502 a 90510), por ordem, sem reinícios (boot_id 8805 sempre).
- Comparação: D4 (mesmo firmware, 30 min) 13,68 mA; D4b 13,59 mA.
- O salto de seq 90337 -> 90500 antes da captura são dois arranques (8804 e 8805), com a reserva por blocos de 100 do sensor.c.
