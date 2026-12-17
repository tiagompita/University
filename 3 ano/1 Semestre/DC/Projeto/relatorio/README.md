# Relatório do projeto EcoNode

Template LaTeX do relatório final de Dispositivos Conectados (2026/27), adaptado do
[template de teses da UA](https://github.com/detiuaveiro/ua-thesis-template) (MIT, ver `LICENSE-template-UA`).

## O que mudou face ao template de tese

| Tirado (específico de tese) | Mantido / acrescentado |
|---|---|
| `uaThesisTemplate.sty` e as 5 páginas de capa (capa, rosto, júri, agradecimentos, resumos) | Capa única com o logótipo da UA (`capa.tex`) |
| Orientadores, grau, programa MAP, apoios financeiros, "DOCUMENTO PROVISÓRIO" | Grupo, NMEC, UC, ano letivo, link para a tag do repo |
| Abstract em inglês, listas de figuras e de tabelas | Resumo em PT, índice, acrónimos (só os usados) |
| `minted` (obriga a `--shell-escape`), `pdfcomment`, `custom-theme.tex`, scripts de print/ebook/lint | `listings` para código, `booktabs`, `siunitx` com vírgula decimal |
| Capítulos de demonstração | Esqueleto de 7 capítulos + 2 apêndices com notas de escrita |
| Palatino, capítulos ao estilo de livro | Aspeto moderno em `estilo.tex`: Source Sans/Code Pro, cor de acento, capa com a placa |
| Redefinições de `\section` com `\FloatBarrier` (partiam `\section*`) | `placeins [section]` faz o mesmo |

## Estrutura

```
relatorio.tex          documento principal (dados da capa, pacotes, comandos)
estilo.tex             aspeto: fontes, cores, títulos, índice, legendas, código
capa.tex  resumo.tex  acronimos.tex
capitulos/             01-introducao ... 07-conclusoes
apendices/             a-hardware, b-formatos
bib/referencias.bib    referências (IEEE)
exemplos/              folha de consulta de LaTeX (não entra no PDF)
```

## Comandos próprios

| Comando | Resultado |
|---|---|
| `\adr{0009-fila-persistente-no-cartao}` | "ADR 0009" com link para o ficheiro na tag |
| `\evid{RF17/fila-do-cartao}` | link para `docs/evidences/RF17/fila-do-cartao` |
| `\repo{docs/rf16-transportes.md}` / `\repo[texto]{caminho}` | link para qualquer ficheiro ou pasta do repo |
| `\guia{...}` | nota cinzenta com o que escrever na secção; some com `\modorascunho` = 0 |
| `\cab{...}` | célula de cabeçalho de tabela |
| `\figuraporfazer{texto}` | retângulo cinzento no lugar de uma figura ainda por fazer |
| `\ac{ble}` | acrónimo por extenso na 1.ª vez |

Os links apontam para a tag definida em `\repotag` (`v2.0`); só funcionam depois de a tag existir no GitHub.

## Compilar

- Local: `make` (precisa de TeX Live com `biber`, `biblatex`, `babel-portuges`, `siunitx` e `texlive-fonts-extra` para as fontes Source). PDF em `build/`.
- Overleaf: carregar a pasta, compilador **pdfLaTeX**, documento principal `relatorio.tex`.
- Na entrega: `\newcommand{\modorascunho}{0}` em `relatorio.tex`.

A imagem da capa (`figs/placa-esp32c6.png`) foi tirada do *ESP32-C6-DevKitC-1 User Guide* da Espressif, com o fundo recortado; o crédito está na capa. Para usar uma foto vossa, trocar `\imagemcapa` em `relatorio.tex` (PNG com fundo transparente fica melhor).

## Overleaf gratuito (limite de 10 s)

O plano gratuito corta a compilação aos 10 s. Para ficar abaixo:
- Pacotes leves: `tcolorbox` só com a biblioteca `skins`, sem `todonotes`.
- Enquanto escrevem: *Recompile ▾ → Compile mode → Fast [draft]* (não desenha imagens).
- Se ainda assim passar: comentar `\input{capa}` enquanto escrevem, ou compilar localmente (`make`).
