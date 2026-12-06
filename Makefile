# Uso (dentro de WSL):
#   make            compila main.pdf
#   make figuras    regenera figuras/*.pdf desde el repo de simulaciones
#   make comprimir  empaqueta el PDF y las fuentes en informe.tar.gz
#   make clean      borra logs y el paquete

TECTONIC ?= $(HOME)/envs/photonic-latex/bin/tectonic
PY       ?= /opt/miniforge3/envs/photonic-crystals/bin/python
SIM_ROOT ?= $(CURDIR)/../ElectroII_PhotonicCrystals
export SIM_ROOT

PAQUETE  := informe.tar.gz
FUENTES  := main.tex $(wildcard secciones/*.tex) $(wildcard figuras/*.pdf)
CONTENIDO := main.pdf main.tex secciones figuras scripts README.md Makefile environment-latex.yml

.PHONY: all pdf figuras comprimir clean

all: pdf

pdf: main.pdf

main.pdf: $(FUENTES)
	"$(TECTONIC)" --keep-logs main.tex

figuras:
	"$(PY)" scripts/generar_figuras.py
	"$(PY)" scripts/plot_fig_s1.py > /dev/null

comprimir: $(PAQUETE)

$(PAQUETE): main.pdf
	tar --exclude='__pycache__' -czf $@ $(CONTENIDO)
	@echo "Paquete: $(CURDIR)/$@"

clean:
	rm -f *.log *.aux *.toc *.out *.synctex.gz $(PAQUETE)
