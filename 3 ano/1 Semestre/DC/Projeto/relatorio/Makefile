.PHONY: all build preview clean cleanall

# Simplificado do template da UA: sem print/ebook/lint, sem --shell-escape (usamos listings).
OUT := build

all: build

build:
	@mkdir -p "$(OUT)"
	latexmk -pdf -interaction=nonstopmode -file-line-error -outdir="$(OUT)" relatorio.tex

# Recompila sempre que um .tex muda
preview:
	@mkdir -p "$(OUT)"
	latexmk -pdf -pvc -interaction=nonstopmode -outdir="$(OUT)" relatorio.tex

clean:
	latexmk -c -outdir="$(OUT)" relatorio.tex

cleanall:
	rm -rf "$(OUT)"
