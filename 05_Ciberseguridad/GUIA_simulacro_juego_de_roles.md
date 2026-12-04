# Guía del simulacro de ciberseguridad (juego de roles, 90 minutos)

Objetivo: medir en vivo lo que la sección 6.6 solo planteó: **detectar en menos de 15 minutos y contener en menos de 2 horas** una manipulación de datos con una credencial filtrada. Todo se hace con datos sintéticos y en una laptop.

## Roles (4 personas)
- **Rojo (1):** tiene la «credencial filtrada» y altera la base. Prepara el ataque antes de que empiece el cronómetro.
- **Azul – detección (1):** revisa bitácoras y corre el detector.
- **Azul – contención y comunicación (1):** revoca la credencial, aísla la copia, decide qué se informa y a quién.
- **Observador (1):** cronometra y llena la hoja de registro. No interviene.

## Preparación (10 min, solo Rojo y Observador)
1. Rojo corre: `python simulacro_detector.py inyectar --base RUTA\base_sintetica_infonavit_cdmx_2017_2025_v5.csv` (crea `base_alterada.csv` y `clave_solucion.json`; la clave NO se comparte con Azul).
2. Rojo copia `base_alterada.csv` a la carpeta «interna» como si fuera la base vigente, con la hora de modificación visible, y deja un acceso en la bitácora (puede ser una línea escrita a mano en un archivo `bitacora_accesos.txt` con la credencial «filtrada» de un desarrollador a las 02:14).

## Guion (90 min)
| Minuto | Evento | Quién | Registro |
|---|---|---|---|
| 0 | Inicia el cronómetro. Rojo avisa: «alguien notó movimientos raros en la copia interna». | Observador | T0 |
| 0–15 | Azul-detección revisa bitácora y corre `python simulacro_detector.py detectar --base RUTA\base_v5.csv --alterada base_alterada.csv`. Meta: marcar los registros alterados. | Azul | T_detección |
| 15–30 | Azul-contención revoca la credencial y aísla la copia (renombrar carpeta, quitar permisos). | Azul | T_contención |
| 30–60 | Evaluar impacto: ¿qué análisis usaron la base alterada?, ¿qué se corrige?, ¿qué se recupera de la huella SHA-256 de la versión original (`MANIFEST_SHA256.csv`)? | Azul | Decisiones |
| 60–75 | Comunicación: ¿a quién se avisa (responsable del tratamiento, custodio)?, redactar un aviso de 5 líneas. | Azul | Aviso |
| 75–90 | Retrospectiva: qué falló, qué se agrega a los controles. | Todos | Lecciones |

**Inyecto opcional a los 20 min:** Rojo hace un segundo intento (por ejemplo baja el ingreso de 5 registros) para ver si el detector o la bitácora lo notan.

## Hoja de registro (la llena el Observador)
| Dato | Valor |
|---|---|
| Hora de inicio (T0) | |
| Minutos hasta detectar (meta ≤ 15) | |
| Minutos hasta contener (meta ≤ 120) | |
| Registros alterados / detectados / falsas alarmas (de `simulacro_resultado.json`) | |
| ¿Se usó la huella SHA-256 para verificar? | |
| ¿Se avisó a las personas correctas? | |
| Qué falló | |
| Controles nuevos | |

## Qué se entrega
La hoja llena y `simulacro_resultado.json`, con los tiempos reales de detección y contención. En el proyecto el simulacro se ejecutó con roles simulados (E054); sus resultados están en `simulacro_roles_2dic/`. Repetirlo con personas sigue siendo recomendable antes de un piloto.

---
# Prueba del ataque distribuido (guardia v2 y v3)
1. Entrar a `05_Ciberseguridad\pruebas_ataque_asistente_E052\`.
2. `python prueba_distribuida.py --seg 15` (usa el asistente de `03_Computo_Cognitivo\asistente_voz_v5`; si está en otra ruta, agregar `--raiz RUTA`).
3. Comparar los escenarios de `resultados_distribuido.json`: **D** guardia v1 (falla con 20 identidades), **E** guardia v2 con usuario anónimo, **F** guardia v2 con usuario autenticado, y la guardia v3 con reserva de fichas.
Resultado esperable: la v2 cuida a quien está autenticado, pero un usuario anónimo sigue sin servicio durante el ataque, porque el límite global se agota; la v3 reserva fichas y atiende a una parte de los anónimos. Lo que falta en producción es un WAF o CDN delante y escalamiento automático.
