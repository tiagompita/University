# TL;DR da noite de 08 para 09/12 (para o Tiago ler de manhã)

**Meta do RNF8 cumprida, mas só no branch.** Com o Wi-Fi ligado só ~3 s por leitura, a v2 gasta **13,68 mA** em 30 min a 60 s (repetida: 13,59 mA), **83,4 % abaixo da v1** (82,41 mA; meta 16,48 mA). A 180 s: **12,12 mA**. O master não mudou (continua nos 30,60 mA do 890b7aa). O código está no branch `rnf8-janelas`, sem push.

## O que tens de fazer de manhã
1. Cartão da placa no PC: leio o motivo de um reinício às 03:16 e guardo o oplog da noite.
2. Captura de 5 a 10 min com a app da Nordic (o `.ppk2` para o professor), como combinado.
3. Ligar o USB para gravar o firmware que decidirem (hoje está na placa o do branch, com parâmetros de teste).
4. Depois disso o PPK2 pode ser devolvido: não falta nenhuma medição.

## Testado (sem ti, durante a noite)
- 30 min a 60 s (duas vezes) e 30 min a 180 s, no código final, sem reinícios dentro das medições.
- Leituras todas entregues, por ordem e com confirmação; broker parado 3 min e entrega por ordem quando volta (6 vezes).
- `config/set` com resposta `ok` dentro da janela; `POST /config` por CoAP dentro da janela.
- A janela em mqtt, ws, coap e coaps (5 min cada), com troca de transporte.
- BLE sempre visível a partir do PC. BOOT a acordar o ecrã e a mudar de página (testado por ti).

## Não testado
- Hotspot do telemóvel (a rede da demo).
- Emparelhamento com passkey e escrita por BLE com a janela ligada.
- Provisionamento (RF10) e rede errada com reversão aos 60 s (RF7′) com a janela.
- Cartão fora com a janela; padrões do LED em erro e em provisionamento com o LED mais lento.
- Observe do CoAP: sabe-se que se perde quando o rádio desliga.

## Descobri
- **Com o USB ligado o PPK2 mede mal** (26 em vez de 30 mA): só se mede com o USB desligado.
- **O AP às vezes não aceita a ligação** à primeira; o nó insiste e entra ao fim de alguns segundos. Uma correção que desistia à primeira deixou o nó 6 min sem entrar: revertida.
- **O patamar de +8 mA de 7 em 7 min desaparece com a janela**: é do Wi-Fi associado (causa exata por confirmar).
- **O período real das leituras é ~65 s, não 60 s**, com a poupança ligada (62 s no master): os ticks do FreeRTOS atrasam-se em light sleep. Afeta o master.
- Manter o nó sempre associado com o rádio a acordar de 5 em 5 s gasta 24 mA: não serve.
- **Um reinício por explicar** às 03:16, logo depois de um teste do broker parado; não se repetiu em dois testes iguais.

## São precisas alterações?
Sim, antes de qualquer merge: tirar os parâmetros de teste (componente `tuning`), simplificar a função `window_step`, perceber o reinício das 03:16, e decidir o que fazer ao RF14 (Observe) e ao atraso do `config/set`.

## A minha opinião sobre a implementação
Funciona e está bem medida, mas **não a considero pronta para entregar como está**. Foi escrita de madrugada, acrescenta 557 linhas (130 só para os testes), tem uma função densa (`window_step`) e um truque no BOOT que é preciso saber justificar, e tu ainda não a leste. Recomendo: se hoje houver 3 a 4 horas para simplificar, rever função a função contigo e testar à mão o que ficou por testar, entra; se não, a entrega fica no master (30,60 mA, 62,9 % abaixo) e a fase 2 vai no relatório como experiência medida, com estes números. A decisão é vossa, na app.
