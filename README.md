# Proyecto Prototípico: ciencia de datos para el riesgo en carteras hipotecarias indexadas a UMA

Entregables del proyecto de las cinco materias: documento final, avances por materia, códigos, datos sintéticos, figuras y resultados. Todas las cifras salen de una base sintética calibrada con datos públicos del Infonavit; ninguna fila corresponde a una persona real.

## Contenido

| Carpeta o archivo | Qué contiene |
|---|---|
| `00_Documento_final_proyecto_UMA.pdf` | Documento final del proyecto (114 páginas numeradas) |
| `00_Avance_final_por_materia/` | Avance final de cada materia, la visión general y el documento de bases de datos y glosario |
| `01_Analitica_de_Negocios/` | Analítica de Negocios: incidente de datos dañados, modelo de riesgo, Business Case, código de los experimentos |
| `02_Planeacion_y_Gestion_de_Proyectos/` | Planeación: plan de recuperación, control de cambios, valor ganado, matriz de herramientas |
| `03_Computo_Cognitivo/` | Cómputo Cognitivo: asistente con voz, ajuste fino LoRA, análisis de sentimientos con RoBERTuito |
| `04_Computo_de_Alto_Rendimiento/` | Cómputo de Alto Rendimiento: informe técnico, mediciones y código de paralelización |
| `05_Ciberseguridad/` | Ciberseguridad: estrategia, detector de integridad, pruebas de ataque al asistente |
| `06_Producto3_Propuesta_de_intervencion/` | Propuesta de reestructura y simulador del Producto 3 |
| `07_Dashboard_Producto4/` | Tablero ejecutivo del Producto 4 |
| `08_Modelo_oficial_y_datos/` | Modelo oficial, generador de la base v5, base sintética, registro de experimentos y huellas SHA-256 |

## Reproducibilidad

- La base oficial es la v5 (45 mil créditos sintéticos, 2017 a 2025). Su huella está en `08_Modelo_oficial_y_datos/MANIFEST_SHA256.csv`.
- Cada experimento (E000 a E055) se registra en `08_Modelo_oficial_y_datos/REGISTRO_EXPERIMENTOS.csv`, con su script, sus resultados y, cuando decide algo, su `PREREGISTRO.md`.
- Los experimentos fijan semilla y partición temporal (entrenamiento 2017 a 2020, calibración 2021, prueba 2022 a 2024).
