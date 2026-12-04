# Respostas - Guião 10: Interfaces Gráficas (TFT Adafruit 0.96" 160x80, ST7735S)

> Fontes principais: `tft_st7735/README.md`, `components/st7735_driver/{include,src}`, ficha técnica do display (eLearning, Recursos), `Recursos/dht20.pdf`.

---

## 3.1 Funcionamento elementar

### Questão 1
> Compile e descarregue o exemplo `main/main.c`. A sequência de operações visível no display TFT é a esperada?

- **Fonte:**
- **Resposta:**
  - Sequência observada:
  - Corresponde ao código / ao log? (repara nos tempos do log: 1386 -> 6466 ms)
  - O texto "Dispositivos Conectados" cabe numa linha?

### Questão 2
> Que dimensão, em píxeis, ocupa cada carácter com tamanho 1 e com tamanho 2? Quantos caracteres cabem numa linha do ecrã em cada caso?

- **Fonte:** `graphics.c`, `draw_char()` e `draw_string()`
- **Resposta:**
  - Tamanho 1: ___ x ___ px (glifo) / ___ x ___ px (célula com espaçamento)
  - Tamanho 2: ___ x ___ px / ___ x ___ px
  - Caracteres por linha (160 px): tamanho 1 = ___ ; tamanho 2 = ___
  - Linhas de texto (80 px): tamanho 1 = ___ ; tamanho 2 = ___

### Questão 3 (projeto `q3_led/`)
> Como se obtém o amarelo em RGB565?

- **Fonte:** README, secção "Formato de Cor RGB565"
- **Resposta:**
  - Verde = 0x____ ; Vermelho = 0x____ ; Amarelo = 0x____
  - Justificação (bits por canal):

### Questão 4 (projeto `hmi/`, `QUESTAO 4`)
- **Resposta:**
  - Que zonas são estáticas e quais são redesenhadas:
  - Como garantes que o texto antigo não fica visível:

### Questão 5 (`QUESTAO 5`)
- **Resposta:**
  - Teste com a mão: temperatura inicial ___ C, máxima ___ C, estados observados:

### Questão 6 (`QUESTAO 6`)
> Como evita que uma única pressão seja detetada várias vezes (bounce)?

- **Resposta:**
  - Estratégia (flanco + janela temporal):
  - Valor de `DEBOUNCE_MS` escolhido e porquê:
  - Porque o polling a cada `LOOP_PERIOD_MS` sozinho já filtra parte do bounce (ou não):

### Questão 7 (`QUESTAO 7`)
- **Resposta:**
  - Escala dos eixos e mapeamento valor -> píxel:
  - O que acontece quando o gráfico chega à largura máxima:

### Questão 8 (`QUESTAO 8`)
- **Resposta:**
  - Escala do 2.º eixo (humidade):

### Questão 9 (`QUESTAO 9`)
> Que estrutura de dados é adequada para guardar as medições?

- **Resposta:**
  - Estrutura:
  - N = ___ (de onde vem):
  - Porque não um array simples com deslocamento (`memmove`) a cada medição:
