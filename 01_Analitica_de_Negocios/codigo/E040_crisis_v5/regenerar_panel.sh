#!/bin/bash
# Regenera el panel mensual de la v5 oficial (mismos parámetros que produjeron datos_generados/v5/s42; ver PREREGISTRO.md)
cd "$(dirname "$0")/../.."
python experimentos/E034_v5/generador_infonavit_v5.py --entrada originales/trabajo/v2/base_sintetica_infonavit_cdmx_2017_2025.csv \
  --salida /tmp/v5_panel_s42 --guardar_panel 1 --transiciones enoe --etiqueta v5 --semilla 42 \
  --p_paga_rea_base 0.5703 --stayer_frac 0.386 --p_ponerse_roa 0.156
md5sum /tmp/v5_panel_s42/fotos_anuales_infonavit_v5.csv datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv   # deben coincidir (6f7910e9…)
mkdir -p datos_generados/v5_panel/s42 && cp /tmp/v5_panel_s42/panel_mensual_infonavit_v5.parquet datos_generados/v5_panel/s42/
