# Informe: cristales fotónicos 3D de prismas en capas

Este es el informe del proyecto de Electrodinámica II. Cubre la teoría de los modos de Bloch y
de las brechas de simetría, las bandas calculadas con MPB, el refinamiento de los bordes de las
brechas, la réplica de la Fig. S1 de Yang et al. (2026) con Meep y la optimización del muestreo
en k.

Las simulaciones están en un repositorio aparte (`ElectroII_PhotonicCrystals`). Este repositorio
solo contiene el texto, las figuras ya generadas y los scripts que las producen.

## Estructura

- `main.tex`: preámbulo, resumen y bibliografía.
- `secciones/`: un archivo por sección.
- `figuras/`: figuras en PDF, versionadas, de modo que el informe compila sin los datos.
- `scripts/generar_figuras.py`: figuras de bandas, márgenes, geometría y benchmark.
- `scripts/plot_fig_s1.py`: réplica de la Fig. S1 (bandas, reflectancia de Meep y
  superposición).
- `Makefile`: compila, regenera figuras y empaqueta el informe.
- `build.sh`: compila con Tectonic y escribe `main.pdf`.
- `main.pdf`: el informe compilado.
- `environment-latex.yml`: entorno conda con Tectonic.

## Compilar (WSL)

```bash
# Una sola vez: instalar Tectonic (no requiere sudo). Opción A, binario oficial en ~/.local/bin:
mkdir -p ~/.local/bin && cd ~/.local/bin && curl --proto '=https' --tlsv1.2 -fsSL https://drop-sh.fullyjustified.net | sh && cd -
# Opción B, con conda/mamba:
mamba env create -p ~/envs/photonic-latex -f environment-latex.yml

make               # compila main.pdf con las figuras versionadas
make figuras pdf   # antes regenera las figuras desde el repo de simulaciones
make comprimido    # además genera main_comprimido.pdf, más liviano (requiere ghostscript)
make comprimido CALIDAD=screen   # más pequeño, imágenes a 72 dpi (ebook=150, printer=300)
make comprimir     # empaqueta el PDF y las fuentes en informe.tar.gz
make clean         # borra logs y el paquete
```

`bash build.sh [--figuras]` sigue funcionando igual. `main.pdf` está versionado: después de
recompilar, hay que hacer commit del PDF nuevo.

La primera compilación descarga los paquetes LaTeX que Tectonic necesita, así que requiere
conexión a internet.

## Datos para regenerar las figuras

Los scripts leen los datos del repositorio de simulaciones. Lo buscan, en este orden:

1. en la ruta indicada con `--sim-root`;
2. en la variable de entorno `SIM_ROOT`;
3. en `../ElectroII_PhotonicCrystals`, junto a este repositorio.

Necesitan el entorno `photonic-crystals` (numpy, matplotlib, pyyaml), que se elige con la
variable `PY` en `build.sh`. Usan los siguientes archivos. Los de `runs/` están ignorados por
git en el repo de simulaciones, así que hay que conservarlos localmente:

- `configs/benchmarks/geometries_yang_fig1_ideal.yaml`
- `runs/bands/kparallel_benchmark_2026-12-05/` (bandas densas y tiempos del benchmark)
- `runs/bands/phase3_*` (márgenes de la fase 3 y barrido de materiales de la Fig. 2)
- `runs/scattering/fig_s1_G0_N5_r024/` (mapa de reflectancia de Meep)

Los valores numéricos citados en el texto, por ejemplo los bordes refinados de
`runs/bands/gap_edge_refinement_2026-12-05/refined_gap_edges.csv`, se copiaron a mano a las
tablas. Si los cálculos se repiten, hay que actualizarlos también a mano.
