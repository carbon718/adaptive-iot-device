.PHONY: all lua watch clean

all:            ## kompilacja pdfLaTeX -> main.pdf
	latexmk main.tex

lua:            ## kompilacja LuaLaTeX
	latexmk -lualatex main.tex

watch:          ## automatyczna rekompilacja po zapisie
	latexmk -pvc main.tex

clean:          ## usunięcie plików pomocniczych
	latexmk -c main.tex
