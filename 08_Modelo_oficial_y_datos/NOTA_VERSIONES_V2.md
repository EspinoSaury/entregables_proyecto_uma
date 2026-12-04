# Versiones de la base v2: 152,632 contra 157,234 fotos (23-nov-2026)

Complementa la sección 9 de «Metodologia base sintetica Infonavit CDMX».
Existen dos archivos con el mismo nombre, `fotos_anuales_infonavit_v2.csv`:

| Versión | Fotos | Qué la usa |
|---|---|---|
| Corrida anterior | **152,632** (MD5 `4bc40298`) | Todo el repositorio del proyecto: los experimentos E001 a E030, el chatbot de Streamlit hasta el 23-nov (49,846 + 20,965 + 81,821 fotos; AUC 0.901), la crisis de Analítica (E030) y HPC. Las 7 copias del repositorio son idénticas, incluida la entregada. |
| Corrida coherente con la base limpia v1 (esta sección) | **157,234** | El notebook `09a` de un prototipo anterior (52,341 + 21,510 + 83,383 fotos; AUC 0.897), que no respalda ningún resultado. Este archivo no está en el repositorio. |

Las dos son válidas para lo que se hizo con cada una, pero no se deben mezclar en un mismo cuadro. La base oficial del proyecto ya es la **v5** (E034 y E037), y desde el 23-nov el chatbot de Streamlit usa el modelo oficial v5 (E039). En el documento final, la v2 se cita como antecedente y se indica cuál de las dos corridas respalda cada cifra.
