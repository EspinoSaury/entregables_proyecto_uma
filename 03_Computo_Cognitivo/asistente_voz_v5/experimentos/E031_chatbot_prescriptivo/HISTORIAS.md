# E031 — Historias de usuario (criterios de aceptación)

Formato de la clase 11-12 de Analítica de Negocios: *Como [rol], necesito [dato + especificación], para [decisión + métrica]*.
Cada historia tiene su prueba en `pruebas_e031.py`. Las 9 pasan.

| # | Historia de usuario | Qué debe pasar (prueba) |
|---|---|---|
| H1 | Como **acreditada de 60 años o más sin empleo formal y con crédito en salarios mínimos**, necesito saber qué apoyos existen hoy y cuáles propone el proyecto, con un teléfono oficial, para pedirlos antes de llegar a 3 mensualidades atrasadas. | Prórroga, paso a pesos y Solución Integral marcados "Existe hoy"; reestructura y posible condonación marcadas "Propuesta"; Infonatel; aviso de que los trámites son gratuitos; pide el saldo |
| H1b | Como la misma acreditada, necesito saber **cuánto** se me condonaría si digo cuánto debo, para decidir si vale la pena el trámite. | Con "debo como 600 mil" calcula la condonación (saldo − valor presente de lo que puede pagar con 20% de su ingreso) |
| H2 | Como **acreditado con 3 o más atrasos**, necesito opciones concretas y no solo "acuda con un asesor", para salir de la cartera vencida. | Dice que ya está en cartera vencida, no da probabilidad y sí da opciones; la reestructura aplica aunque tenga 3 o más atrasos |
| H3 | Como **acreditado con empleo formal y crédito en pesos de 2023**, necesito conocer mi riesgo sin que me ofrezcan programas que no me aplican, para no perder tiempo. | Da el riesgo; no ofrece Solución Integral ni la propuesta A3 (solo cubren créditos anteriores a mayo de 2021) |
| H4 | Como **persona que no dijo su institución**, necesito que me pregunten primero, para no recibir reglas de otra institución. | Pregunta: Infonavit, Fovissste, INVI o banco |
| H5 | Como **acreditado del Fovissste**, necesito orientación honesta y el contacto oficial, aunque esta versión no estime mi riesgo. | Dice que esta versión no estima; da 800 368 4783; aviso de fraude |
| H6 | Como **acreditada del INVI**, necesito saber a dónde acudir sin caer en gestores fraudulentos. | Da la dirección oficial, el sitio y Locatel; advierte que nadie puede cobrar por gestionar |
| H7 | Como **persona con hipoteca bancaria**, necesito saber que la herramienta no aplica y a dónde ir. | Responde que no aplica y remite a su banco o a la Condusef |
| H8 | Como **acreditado con crédito de 2014** (fuera del rango del modelo), necesito orientación aunque no haya probabilidad. | No da probabilidad; sí da las opciones |

## Fuentes de los contactos (verificados el 22-nov-2026)
- **Infonavit:** Infonatel 55 9171 5050 y 800 008 3900; horarios. *Guía de autoservicio de Infonatel*, portal del Infonavit (portalmx.infonavit.org.mx).
- **Fovissste:** 800 368 4783; Miguel Noreña 28. Sitio oficial fovissste.gob.mx (página de oficinas).
- **INVI:** Canela 660, Granjas México, Iztacalco; invi.cdmx.gob.mx; Locatel 55 5658 1111; "los formatos y los trámites a cargo del INVI son gratuitos". Reglas de Operación, *Gaceta Oficial de la CDMX*, 17-feb-2026.
- No se usó ningún teléfono que solo aparezca en prensa.

## Perfil que se necesita para cada apoyo (agregado el 22-nov)

| # | Historia de usuario | Qué debe pasar (prueba) |
|---|---|---|
| H9 | Como **acreditado que no califica a un apoyo**, necesito saber qué perfil tendría que tener, para entender por qué no me toca. | Sección "¿Quiere otro apoyo?" con solo los requisitos que no cumple (p. ej., condonación: "requiere ser vulnerable…") |
| H10 | Como **persona que pregunta "¿qué necesito para que me condonen?"**, necesito los requisitos marcados con lo que ya cumplo, para saber qué me falta. | Lista de requisitos con ✔️ (cumple), ✖️ (no cumple) y ❔ (falta el dato), según lo que dijo |
| H11 | Como **persona que pregunta por los requisitos de todo**, necesito el perfil de cada apoyo en un solo lugar. | Los 7 apoyos con sus requisitos |

Perfiles por apoyo (los mismos de las reglas):

| Apoyo | Origen | Perfil que se necesita |
|---|---|---|
| Prórroga por pérdida de empleo | Existe hoy | Crédito del Infonavit; haber perdido el empleo formal |
| Pasar de salarios mínimos a pesos | Existe hoy | Crédito en VSM |
| Solución Integral: liquidación | Existe hoy | Crédito anterior a mayo de 2021; haber pagado 2.7 veces o más lo prestado |
| Solución Integral: reestructura automática | Existe hoy | Crédito anterior a mayo de 2021; 0 o 1 atraso |
| Reestructura según ingreso | Propuesta | Crédito anterior a mayo de 2021 (con cualquier número de atrasos) |
| Tope de 20% del ingreso | Propuesta | Crédito anterior a mayo de 2021; ser vulnerable: ingreso ≤ 2.6 UMA, 60 años o más, o sin empleo formal |
| Condonación parcial | Propuesta | Lo anterior **y** deber más de lo que alcanza a pagar con el 20% de su ingreso en el plazo restante |
