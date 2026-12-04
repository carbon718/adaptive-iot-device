# latexmk: pdfLaTeX + biber (biber wybierany automatycznie przez biblatex)
$pdf_mode = 1;            # 1 = pdflatex, 4 = lualatex
$pdflatex = 'pdflatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
$lualatex = 'lualatex -synctex=1 -interaction=nonstopmode -file-line-error %O %S';
$bibtex_use = 2;
@default_files = ('main.tex');
$clean_ext = 'bbl run.xml synctex.gz lol';
