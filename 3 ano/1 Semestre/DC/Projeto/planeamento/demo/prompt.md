## Contexto
Projeto final de Dispositivos Conectados: o EcoNode, um nó ambiental com ESP32-C6 (ESP-IDF v6.1), DHT20, TFT, LED RGB e microSD, com MQTT, WebSocket, CoAP, CoAPS e BLE.
Defesa de 20 min: primeiro uma demonstração sem interrupções de todos os requisitos, feita por dois alunos.
Lê os dois enunciados, o firmware, os ADR e docs/evidences/. Não alteres o firmware.

## A demo
Um site em localhost em vez de slides, sincronizado com a placa: ao avançar, um servidor em Python executa as ações do slide (reset, broker, pedidos assinados, BLE, servidores CoAP).
Guião num JSON, abaixo dos 10 min. O que não dá ao vivo vai em imagens durante a espera de 60 s da reversão.
Um script que testa cada peça com a placa, modo de simulação, gravação de reserva e um atalho que abre tudo.

## No ecrã
Um painel curto "enviado → resposta" e um maior com a porta série, letra grande e as cores do ESP-IDF.
Uma caixa por requisito: abre com o nome, mostra o tempo que falta, espera pela prova da placa e destaca-a nos painéis.
No fim, os requisitos por âmbito (RF e RNF separados), os extras com imagens paradas e este prompt.

## Para nós
Notas no portátil: o que dizer no requisito atual, o que vem a seguir e uma miniatura do projetor.
Português de Portugal, crítico e sem inventar: o que se destaca vem dos logs reais.
As chaves nunca aparecem no ecrã nem nos logs. Antes de dizeres que está pronto, testa tudo num browser.
