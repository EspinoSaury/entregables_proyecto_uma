# Dashboard del Producto 4 en Power BI

## Versión final: `dashboard_p4_v5.pbix` (página «Resumen»)

La versión que se presenta es la página **Resumen** de `dashboard_p4_v5.pbix` (captura: `captura_pagina_resumen.png`; documento final, sección 7.6). Cuenta la historia en una vista: titular con la conclusión, tres indicadores (mora real 21.7%, cartera vencida 2030 con A5 de 19.3% contra 27% sin cambios, y valor para el Infonavit de +$21 mdp en valor presente) y cuatro gráficas numeradas:

> Cifras corregidas el 27-nov-2026 (E046: el simulador ahora incluye la regularización de quien se atrasa y la prórroga vigente). La versión anterior (`v3`) decía 67% → 40% y +$416 mdp con A3; esas cifras venían de un simulador en el que nadie se ponía al corriente.

1. Líneas con índice 2017 = 100: salario mínimo +294% contra UMA +55%.
2. Barras apiladas al 100%: quien no tiene empleo formal es 30% de los créditos y 82% del saldo vencido.
3. Dispersión mora contra valor presente: A5 (punto azul) queda cerca de la mora de A3 (19.3% contra 17.6%) sin perder valor (+$21 mdp); A1 es la más cara y A2 la que más valor da.
4. Barras pareadas por grupo: A0 contra A5 (sin empleo formal 39% → 26%; ingreso ≤ 2.6 UMA 37% → 16%; 60 años o más 27% → 19%; resto 15% → 12%).

**Única tabla capturada a mano:** la de la gráfica 2 (`p0_concentracion`, en Inicio → Introducir datos), con los porcentajes de la base v5 s42 (créditos vivos y saldo de la cartera vencida por situación laboral al corte). Si la base cambia, se actualiza a mano. Todo lo demás viene de `dashboard_p4_datos.xlsx`, que genera `construir_datos_p4.py`.

Las páginas de detalle que se describen abajo siguen en el archivo como respaldo; no se presentan.

---

## Construcción de las páginas de detalle (guía original)


El dashboard responde las 6 preguntas guía del proyecto, una por página, más una portada. Todas las cifras salen de la base v5 (calibrada con el Infonavit real a dic-2025) y de los experimentos del repositorio. En estas páginas no se escribe ningún número a mano: todo viene de `dashboard_p4_datos.xlsx`.

**Qué hay en la carpeta:**
- `dashboard_p4_datos.xlsx`: 21 tablas, una por visual.
- `tema_proyecto_uma.json`: los colores del proyecto.
- Esta guía.

---

## 0. Preparación (10 min, una sola vez)

1. **Instala Power BI Desktop** (es gratis) desde Microsoft Store.
2. **Apaga las relaciones automáticas.** Las tablas son independientes, y si Power BI las relaciona solo, los filtros se cruzan mal.
   - Ve a **Archivo → Opciones y configuración → Opciones → Archivo actual → Carga de datos**.
   - Desmarca **"Detectar automáticamente nuevas relaciones después de cargar los datos"**.
3. **Activa los mapas** (solo para el mapa de alcaldías).
   - Ve a **Opciones → Global → Seguridad**.
   - Marca **"Usar objetos visuales de mapa y de mapa coroplético"**.
4. **Carga los datos.**
   - Ve a **Inicio → Obtener datos → Libro de Excel → `dashboard_p4_datos.xlsx`**.
   - Marca **las 21 hojas** y da clic en **Cargar**.
5. **Aplica el tema:** **Vista → Temas → Examinar temas → `tema_proyecto_uma.json`**.
6. **Ordena las categorías por su columna `orden`** (si no, salen en orden alfabético).
   - En la vista de **Datos**, selecciona la tabla `p2_mora_por_grupo`, luego la columna `grupo`.
   - Ve a **Herramientas de columnas → Ordenar por columna → `orden`**.
   - Haz lo mismo con `p3_mora_por_factor[grupo]` y `p3_edad_observada_vs_modelo[edad]`.
7. **Guarda** el archivo (la versión final es `dashboard_p4_v5.pbix`).

### Formato común de cada página
- **Arriba, un cuadro de texto** (Insertar → Cuadro de texto) con la pregunta como título, por ejemplo: **"1. ¿Cuál es el problema?"**
- **Debajo, otro cuadro de texto con la respuesta en una o dos frases.** Las tienes listas en cada sección; es lo que dirán en la exposición.
- **Abajo, una nota pequeña:** *"Base sintética Infonavit CDMX v5, calibrada con cifras reales del Infonavit (dic-2025). Prototipo académico."*

### Cómo hacer una tarjeta con un indicador
1. Inserta el visual **Tarjeta**.
2. Arrastra **`kpis[texto]`**. Si aparece "Primero texto", está bien.
3. En el panel **Filtros → Filtros en este objeto visual**, arrastra **`kpis[indicador]`**, elige **Filtrado básico** y marca solo el indicador que quieres.
4. En **Formato → General → Título**, escribe un título corto (por ejemplo, "Mora Infonavit").

**Truco:** cuando tengas una tarjeta lista, cópiala (Ctrl+C, Ctrl+V) y solo cambia el filtro y el título.

---

## Portada
- **Título:** "Riesgo en créditos hipotecarios indexados · Infonavit CDMX".
- **Subtítulo:** el nombre del proyecto y los integrantes.
- **4 tarjetas:**
  - "Mora del Infonavit, % del saldo (real, dic-2025)";
  - "Mora de la banca en vivienda (sept-2023)";
  - "Cartera vencida en 2030 sin cambios (A0)";
  - "Cartera vencida en 2030 con la alternativa recomendada (A5)".
- **Una línea:** "6 preguntas: problema · dónde · factores · escenarios · alternativa · impacto".

## 1. ¿Cuál es el problema?
**Respuesta:**
> *El 21.7% del saldo del Infonavit está en mora: ocho veces la de la banca (2.6%). Perder el empleo formal es el detonante: la mora pasa de 5% a 65%. En el INVI es más grave: 83% de los créditos en mora. Los créditos en salarios mínimos se actualizaban con un salario que creció 294% desde 2017, contra 55% de la UMA.*

**Visuales:**
1. **4 tarjetas:**
   - "Mora del Infonavit, % del saldo (real, dic-2025)";
   - "Mora con empleo formal (real, dic-2025)";
   - "Mora sin empleo formal (real, dic-2025)";
   - "Casos de cobros excesivos que cita el problema".
2. **Gráfico de líneas** con la tabla `p1_salario_minimo_vs_uma`:
   - Eje X: `anio`.
   - Eje Y: `indice_salario_minimo` e `indice_uma`. Si los suma, cámbialos a "No resumir".
   - Título: "Salario mínimo contra UMA (2017 = 100)".
3. **Gráfico de barras agrupadas** con la tabla `p1_real_vs_sintetica`:
   - Eje Y: `indicador`.
   - Eje X: `infonavit_real_dic2025` y `sintetica_v5`.
   - Título: "La simulación reproduce al Infonavit real".
   - Agrega `se_uso_para_calibrar` a la información sobre herramientas.
   - Explica en la exposición que la **mora total (21.3% contra 21.7%) no se usó para calibrar**: es la prueba de que la simulación funciona.

## 2. ¿Dónde se concentra?
**Respuesta:**
> *En quienes no tienen empleo formal (65.7% del saldo en mora), en personas de 60 años o más (52.4%) y en los créditos antiguos con mensualidad creciente o convertidos de salarios mínimos (40–44%). Los créditos nuevos de pago fijo (2021 en adelante) tienen 8.6%. Por alcaldía, Iztapalapa (27.1%) e Iztacalco/Tláhuac (24%) están arriba; Álvaro Obregón y Benito Juárez abajo (18–19%).*

**Visuales:**
1. **Segmentación** (slicer) con `p2_mora_por_grupo[dimension]`.
   - En **Formato → Configuración de la segmentación**, activa **Selección única** y elige "Situación laboral".
2. **Gráfico de barras agrupadas** con `p2_mora_por_grupo`:
   - Eje Y: `grupo`.
   - Eje X: `mora_pct_saldo`.
   - Información sobre herramientas: `creditos` y `saldo_vencido_mdp`.
   - Activa las **etiquetas de datos**.
   - Título: "Mora (% del saldo) por grupo".
3. **Mapa coroplético** (Mapa relleno) con `p2_mora_por_alcaldia`:
   - Ubicación: `ubicacion`.
   - En **Formato → Rellenar colores → fx**, elige *Escala de colores* según `mora_pct_saldo`, de claro a oscuro con un solo color.
   - **Si el mapa no aparece:** en su lugar pon un **gráfico de barras** con `alcaldia` y `mora_pct_saldo`, ordenado de mayor a menor.
4. **Gráfico de columnas** con `p2_mora_por_institucion`:
   - Eje X: `institucion`.
   - Eje Y: `mora_pct`.
   - Título: "Mora por institución".
5. **Tabla pequeña** con `p2_invi_fidere` (`indicador`, `valor`, `unidad`), titulada "INVI / FIDERE (nov-2025)".

**Cuidado al exponer:** la diferencia por tipo de crédito también refleja la antigüedad. Los de pago fijo son los más nuevos y han tenido menos tiempo para atrasarse.

## 3. ¿Qué factores se relacionan?
**Respuesta:**
> *El factor dominante es el empleo formal: sin él, 77% cae en mora en los siguientes 12 meses, contra 4.5% con empleo. Le siguen los meses sin empleo, la edad (riesgo más alto antes de los 30 y después de los 60) y los atrasos actuales. El modelo oficial, una regresión logística, detecta 82% de las moras y empata con las redes neuronales y el Random Forest, con la ventaja de que se puede explicar.*

**Visuales:**
1. **Gráfico de barras** con `p3_importancia_factores`:
   - Eje Y: `factor`.
   - Eje X: `caida_auc_puntos`.
   - Leyenda: `esta_en_el_modelo`.
   - Título: "Importancia de cada factor (Random Forest, 26 variables)".
2. **Segmentación** con `p3_mora_por_factor[factor]`, de selección única.
3. **Gráfico de columnas** con `p3_mora_por_factor`:
   - Eje X: `grupo`.
   - Eje Y: `cae_en_mora_12m_pct`.
   - Etiquetas de datos activadas.
   - Título: "% que cae en mora en 12 meses".
4. **Gráfico de líneas y columnas agrupadas** con `p3_edad_observada_vs_modelo`:
   - Eje X: `edad`.
   - Columnas: `mora_observada_pct`.
   - Líneas: `modelo_oficial_pct`.
   - Título: "Mora real por edad contra el modelo".
5. **Tabla** con `p3_comparacion_modelos` (`modelo`, `papel`, `auc`, `alertas_pct`, `detecta_pct`, `precision_pct`):
   - En **Formato condicional → Escala de colores**, aplícalo a `auc` y a `precision_pct`.
   - Título: "Modelos comparados (base v5, prueba 2022–2024)".

## 4. ¿Qué escenarios se analizaron?
**Respuesta:**
> *Se simuló la cartera hasta 2030 con 6 alternativas en 3 escenarios económicos: base, estable y estrés inflacionario. Sin cambios, 27% de la cartera estaría vencida en 2030 (hoy es 21.7%). Convertir todo a pesos al 4% baja la mora a 20.6%, pero el Infonavit pierde $3,106 mdp. Dar la reestructura amplia a todos (A3) da la menor mora (17.6%) pero cuesta $205 mdp; la propuesta A5, que por regla se la da solo a los vulnerables, llega a 19.3% sin que el Infonavit pierda valor (+$21 mdp).*

**Visuales:**
1. **Segmentación** con `p4_escenarios_alternativas[escenario]`, de selección única, con "Base" por omisión.
2. **Gráfico de columnas** con `p4_escenarios_alternativas`:
   - Eje X: `alternativa`.
   - Eje Y: `cartera_vencida_2030_pct`.
   - Título: "Cartera vencida en 2030 (%)".
3. **Gráfico de columnas** con la misma tabla:
   - Eje X: `alternativa`.
   - Eje Y: `delta_vpn_mdp`.
   - Título: "Cambio en el valor presente para el Infonavit (mdp)".
   - Los valores negativos salen hacia abajo. Así se ve que A1 pierde valor.
4. **Matriz** con `p4_impacto_por_grupo`:
   - Filas: `grupo`.
   - Columnas: `codigo`.
   - Valores: `cartera_vencida_2030_pct` (sin resumir o "Promedio").
   - **Formato condicional → Color de fondo** con escala de verde (bajo) a rojo (alto).
   - Título: "Cartera vencida en 2030 por grupo vulnerable".
5. **Tabla** con `p4_escenarios_descripcion`.

## 5. ¿Qué alternativa se recomienda?
**Respuesta:**
> *Se recomienda A5, la regla decide y el modelo prioriza:*
> - *a todos: tasa según el ingreso, plazo hasta 30 años y mensualidad de no más de 25% del ingreso (A2);*
> - *a los vulnerables (sin empleo formal, ingreso ≤ 2.6 UMA o 60 años o más) por regla: además, prórroga automática, tope de 20% y condonación solo de lo que no pueden pagar en el plazo (A3). Son 53.3% de los créditos. El modelo no decide quién recibe qué.*
>
> *Para que llegue a cada persona: el modelo prioriza a quién contactar, el chatbot le dice qué le corresponde y una persona revisa solo las condonaciones.*

**Visuales:**
1. **Tabla** con `p5_alternativas` (`codigo`, `alternativa`, `que_es`, `se_recomienda`).
   - Activa **Ajustar texto**.
   - Con formato condicional en `se_recomienda`, colorea de verde la fila de A5.
2. **Gráfico de dispersión** con `p4_escenarios_alternativas`:
   - Eje X: `cartera_vencida_2030_pct`.
   - Eje Y: `delta_vpn_mdp`.
   - Leyenda: `codigo`.
   - Detalles: `escenario`.
   - Título: "Menos mora (izquierda) y más valor (arriba)". A5 queda cerca de la mora de A3 sin perder valor.
3. **Tabla** con `p5_ruta_de_atencion` (`paso`, `etapa`, `que_hace`, `como`), titulada "Cómo llega la alternativa a cada persona".
4. Si quieres, agrega una **captura del chatbot** (Insertar → Imagen).

## 6. ¿Cuál sería su impacto?
**Respuesta:**
> *Con A5, la cartera vencida de 2030 baja de 27% a 19.3%, nadie paga más de 25% de su ingreso y el Infonavit no pierde valor (+$21 mdp en valor presente en la cartera simulada de la CDMX). El caso de negocio completo (E047b) da un ROI de 492% a 5 años en el escenario base. El sistema de detección y orientación se paga solo con el ahorro de contactar a las personas correctas: ROI de 25% a 5 años y recupera la inversión en 10 meses. Basta evitar 71 moras al año, de las 114 mil que detecta.*

**Visuales:**
1. **6 tarjetas** de `kpis`:
   - "Cartera vencida en 2030 sin cambios (A0)";
   - "…con la alternativa recomendada (A5)";
   - "Costo neto para el Infonavit con A5…" (se muestra como «Valor para el Infonavit con A5»);
   - "ROI a 5 años…";
   - "Se recupera la inversión en";
   - "Moras que hay que evitar…".
2. **Gráfico de líneas** con `p6_flujo_5_anios`:
   - Eje X: `anio`.
   - Eje Y: `acumulado`.
   - Leyenda: `escenario`.
   - Agrega una **línea constante en 0** (Análisis → Línea Y constante).
   - Título: "Flujo acumulado a 5 años (fase de 917 mil casos)".
3. **Tabla** con `p6_fases_escalamiento` (`fase`, `creditos`, `costo_total_anio`, `costo_por_credito_anio`, `ahorro_contacto_anio`, `revisores_tiempo_completo`), titulada "Plan de escalamiento".
4. **Gráfico de columnas** con `p6_fases_escalamiento`:
   - Eje X: `fase`.
   - Eje Y: `costo_por_credito_anio`.
   - Título: "Costo por crédito al año: baja al crecer".

---

## Al terminar
- **Archivo → Exportar → PDF**: sirve de respaldo para el documento final y por si falla la computadora en la exposición.
- **Si van a publicar el dashboard en el servicio de Power BI:** los datos son sintéticos y no hay datos personales.
- **Para actualizar las cifras:** corre `python experimentos/P4_dashboard/construir_datos_p4.py`, que regenera el Excel, y en Power BI da clic en **Inicio → Actualizar**.
