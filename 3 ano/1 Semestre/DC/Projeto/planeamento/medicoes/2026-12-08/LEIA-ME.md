# Medições com o PPK2, 08/12/2026

PPK2 em source meter, 5,0 V no pino 5V, USB da placa desligado. Traço reduzido a 1 kHz (média exata de cada ms). Em cada pasta: `resumo.json` (média, hora de início, condições), `serie_1khz.npy`, `serie_1khz.csv.gz` e `mqtt.csv` (chegadas ao broker). Não há ficheiros `.ppk2`: a captura foi feita por script (`tools/ppk_capture.py`, `ppk_session.py`, `ppk_plano.py`), não pela aplicação da Nordic.

**Montagem:** a A1 foi medida sem o condensador do 5V. A partir da A2 há um condensador de 100 µF entre o 5V e o GND; entre o 3V e o GND já havia outro de 100 µF, em todas as medições: sem ele a placa reiniciava em ciclo ao arrancar. Com a luz de fundo no máximo a placa só arranca com o potenciómetro a meio ou no mínimo; roda-se para o máximo depois.

| Id | Pasta | Firmware | Transporte, período | Luz de fundo | Duração | Média |
|---|---|---|---|---|---|---|
| A1 | `A1_luz_max` | e15293e | mqtt, 60 s | potenciómetro no máximo | 1 + 3 min | 83,28 mA |
| A2 | `A2_luz_min` | e15293e | mqtt, 60 s | potenciómetro no mínimo | 1 + 3 min | 68,44 mA |
| A3 | `A3_luz_zero` | e15293e | mqtt, 60 s | zero (LITE ao GND) | 1 + 3 min | 65,56 mA |
| B1 | `B_sessao/B1_mqtt` | e15293e | mqtt, 60 s | máximo | 2 + 10 min | 82,28 mA |
| B2 | `B_sessao/B2_ws` | e15293e | ws, 60 s | máximo | 2 + 10 min | 83,41 mA |
| B3 | `B_sessao/B3_coap` | e15293e | coap, 60 s | máximo | 2 + 10 min | 83,67 mA |
| B4 | `B_sessao/B4_coaps` | e15293e | coaps, 60 s | máximo | **só os primeiros 119 s** | (82,0 mA nesses 119 s) |
| B4b | `B_sessao2/B4b_coaps_periodo_10s` | e15293e | coaps, **10 s** | potenciómetro **a meio** | 30 + 150 s | 72,07 mA |
| B5 | `B_sessao2/B5_handshake_dtls` | e15293e | coaps → coap → coaps | a meio | 70 s | 69,46 mA |
| C1 | `C_sessao/C1_power_save_60s` | 2967a8d + `sdkconfig.power` | mqtt, 60 s | apagada (janela de 30 s) | 1 + 3 min | 29,80 mA |
| C2 | `C_sessao/C2_power_save_180s` | 2967a8d + `sdkconfig.power` | mqtt, 180 s | apagada | 0,5 + 6,7 min | 28,35 mA |
| C3 | `C_sessao/D_experiencia_power_save_30min` | 2967a8d + `sdkconfig.power` | mqtt, 60 s | apagada | 0,5 + 30 min | 29,62 mA |
| **D** | `D_sessao/D_final_v2_30min` | **2967a8d** (opção desligada) | mqtt, 60 s | máximo | 2 + 30 min | **84,05 mA** |
| E1 | `E_sessao/E1_listen_10` | 2967a8d + `sdkconfig.power` + patch de teste | mqtt, 60 s, `listen_interval` 10 | apagada (janela de 30 s) | 1 + 10 min | 31,12 mA |
| E2 | `E_sessao/E2_listen_3` | o mesmo | mqtt, 60 s, `listen_interval` 3 | apagada | 1 + 10 min | 33,71 mA |
| E3 | `E_sessao/E3_listen_20` | o mesmo | mqtt, 60 s, `listen_interval` 20 | apagada | 1 + 10 min | 28,61 mA |
| **D2** | `D2_sessao/D2_final_v2_power_save_30min` | **890b7aa** (opção ligada por omissão; binário do build de raiz) | mqtt, 60 s, `listen_interval` 10 | potenciómetro no máximo; apagada pela janela de 30 s | 2 + 30 min | **30,60 mA** |

Em todas: BLE a anunciar, cartão metido. A D foi a última medição da tarde; a D2 (21:21 a 21:52) foi a última do dia e é a medição final da v2.

As E1 a E3 são uma só sessão sem reiniciar: o firmware de teste (fora do repo) muda o `listen_interval` sozinho aos 750 s e aos 1500 s depois do arranque e volta a associar-se. Não há log série dessa sessão.

Nota sobre a C3: o registo da própria medição diz potenciómetro "a meio"; os da C1 e da C2, da mesma sessão sem reinício, dizem "máximo". Com a luz apagada pela janela a posição não muda o consumo.

## Inválidas (ficam para registo)

- `A1_invalida_sem_broker`, `A2_invalida_sem_wifi`: a placa estava em ciclo de reinícios (brownout no arranque, sem condensador).
- `B_sessao/B4_coaps` depois dos 119 s: a placa reiniciou num envio e ficou em ciclo.
- `B_sessao/B5_invalida_no_em_ciclo_de_reinicios`: medida com o nó já em ciclo.

## Horas de chegada (para cruzar com o traço)

- MQTT e WS: `mqtt.csv` de cada pasta.
- CoAP: `servidor_coap.txt` (hora do PC).
- CoAPS: `servidor_dtls.txt` (hora do PC); o handshake da B5 está às 17:04:26.
- Mudanças de transporte e de período: `_plano.log` de cada sessão.

**Atenção:** o relógio das amostras do PPK2 desliza cerca de 1 s em 12 min em relação ao do PC. O pulso de cada envio procura-se perto da hora de chegada, não exatamente nela (`analise_energia_por_leitura.py`).

## Números preliminares (a confirmar)

Energia por leitura a 5,0 V (sensor, gravação no cartão e envio), acima da corrente de base: mqtt ~60 mJ (n = 9), ws ~60 mJ (n = 9), coap ~34 mJ (n = 10), coaps ~39 mJ (n = 13, com o período a 10 s e o potenciómetro a meio).

## Noite de 08 para 09/12 (sessão autónoma)

Mesma montagem (5,0 V no pino 5V, os dois condensadores de 100 µF), USB desligado salvo na N0. Potenciómetro **a meio** toda a noite; a luz de fundo apaga-se pela janela de 30 s, por isso a posição não muda o consumo. Estado corrente e decisões em `../../NOITE.md`. Registo contínuo da telemetria em `noite_mqtt.txt`. Resultados das iterações em `NR_sessao/iteracoes.jsonl` e `NG_sessao/iteracoes.jsonl`.

| Id | Pasta | Firmware | Condições | Duração | Média |
|---|---|---|---|---|---|
| N0 | `N0_sessao/N0_usb_ligado_890b7aa` | 890b7aa | mqtt 60 s, **USB ligado** (inválida para comparar) | 1 + 7 min | 26,27 mA |
| N1 | `NR_sessao/N1_controlo_cfbdb0c_win0` | cfbdb0c + knobs, janela desligada | mqtt 60 s (controlo contra a D2) | 1 + 7 min | 30,89 mA |
| R1 a R4 | `NR_sessao/R1_mqtt` ... `R4_coaps` | cfbdb0c + knobs, janela desligada | RF16: mqtt, ws, coap, coaps a 60 s | 2 + 10 min cada | 30,99 / 29,12 / 29,22 / 30,11 mA |
| R5 | `NR_sessao/R5_handshake_dtls` | o mesmo | sessão DTLS recriada aos ~35 s | 70 s | 29,57 mA |
| I01 a I06 | `NR_sessao/I0*` | cfbdb0c + knobs | iterações da fase 2 (ver NOITE.md) | 1 + 7 min | 17,75 → 13,27 mA |
| D3 | `NR_sessao/D3_final_janelas_30min` | cfbdb0c + knobs (win, fastip, LED 500 ms) | mqtt 60 s | 2 + 30 min | 16,51 mA |
| **D4** | `NG_sessao/D4_final_f3222b5_60s_30min` | **f3222b5 + knobs, valores da entrega** | mqtt 60 s, janela | 2 + 30 min | **13,68 mA** (+ traço bruto a 100 kHz) |
| I07 | `NG_sessao/I07_associado_li50` | o mesmo, win=0 li=50 | mqtt 60 s, sempre associado | 1 + 7 min | 24,12 mA |
| **D5** | `NG_sessao/D5_final_f3222b5_180s_30min` | f3222b5 + knobs, valores da entrega | mqtt **180 s**, janela | 3,3 + 30 min | **12,12 mA** |

Traço bruto da D4: `bruto_100khz_float32_uA.bin`, 180 000 767 amostras float32 em µA, uma a cada 10 µs, sem cabeçalho.

Energia por leitura com a poupança ligada (R1 a R5): pouco fiável (o pulso da leitura perde-se no ruído do rádio); ver `NR_sessao/rf16_resultados.txt`.
