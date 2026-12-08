# Uso (dentro de WSL):
#   make            compila main.pdf
#   make figuras    regenera figuras/*.pdf desde el repo de simulaciones
#   make comprimido compila y genera main_comprimido.pdf, más liviano (calidad: CALIDAD=screen|ebook|printer)
#   make comprimir  empaqueta el PDF y las fuentes en informe.tar.gz
#   make clean      borra logs y el paquete

TECTONIC ?= $(or $(shell command -v tectonic 2>/dev/null),$(HOME)/envs/photonic-latex/bin/tectonic)
PY       ?= /opt/miniforge3/envs/photonic-crystals/bin/python
SIM_ROOT ?= $(CURDIR)/../ElectroII_PhotonicCrystals
export SIM_ROOT

CALIDAD  ?= ebook
PDF_MIN  := main_comprimido.pdf
PAQUETE  := informe.tar.gz
FUENTES  := main.tex $(wildcard secciones/*.tex) $(wildcard figuras/*.pdf) $(wildcard figuras/*.tex)
CONTENIDO := main.pdf main.tex secciones figuras scripts README.md Makefile environment-latex.yml

.PHONY: all pdf comprimido figuras comprimir clean

all: pdf

pdf: main.pdf

main.pdf: $(FUENTES)
	@test -x "$(TECTONIC)" || { echo "No se encontró tectonic. Instálalo (ver README) o usa make TECTONIC=/ruta/a/tectonic"; exit 1; }
	"$(TECTONIC)" --keep-logs main.tex

comprimido: $(PDF_MIN)

$(PDF_MIN): main.pdf
	@if command -v gs >/dev/null; then \
		gs -q -dNOPAUSE -dBATCH -dSAFER -sDEVICE=pdfwrite -dCompatibilityLevel=1.5 \
		   -dPDFSETTINGS=/$(CALIDAD) -dDetectDuplicateImages=true -sOutputFile=$@ $<; \
	elif command -v pdftk >/dev/null; then \
		pdftk $< output $@ compress; \
	else \
		echo "Falta ghostscript o pdftk: sudo apt install ghostscript"; exit 1; \
	fi
	@ls -lh main.pdf $@ | awk '{print $$5, $$NF}'

figuras:
	"$(PY)" scripts/generar_figuras.py
	"$(PY)" scripts/plot_fig_s1.py > /dev/null
	"$(PY)" scripts/plot_formas.py > /dev/null

comprimir: $(PAQUETE)

$(PAQUETE): main.pdf
	tar --exclude='__pycache__' -czf $@ $(CONTENIDO)
	@echo "Paquete: $(CURDIR)/$@"

clean:
	rm -f *.log *.aux *.toc *.out *.synctex.gz $(PAQUETE) $(PDF_MIN)
