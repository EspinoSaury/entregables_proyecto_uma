# Simulacro de manipulación de saldos (E054) y ataque distribuido con nginx (E052d) — 2 de diciembre de 2026

## Cómo se hizo
- **Equipo rojo:** el script del proyecto (`simulacro_detector.py inyectar`) puso en cero 200 saldos de la base v5 y escribió en la bitácora la línea de la credencial «filtrada» de `dev_mtorres` (02:14). Un segundo intento posterior (02:34) bajó a la mitad el salario de 5 registros. Un agente de IA se negó a planear la evasión de la detección, así que el rojo fue mecánico y no un adversario que busca pasar inadvertido.
- **Equipo azul:** dos agentes de IA (detección; contención y comunicación) que no tenían acceso a la carpeta del rojo ni a la clave. Usaron la copia verificada, el manifiesto SHA-256 y el detector del proyecto.
- **Observador:** el cronómetro y esta hoja los llevó el asistente. **No participaron personas.**

## Hoja de registro
| Dato | Valor |
|---|---|
| T0 (cronómetro) | 03:06:43 |
| Ataque ejecutado | 03:07:11 a 03:07:14 |
| Detección (informe del azul) | 03:08:02 → **1 min 19 s** desde T0 (meta ≤ 15 min) |
| Segundo intento del rojo | 03:08:27 |
| Contención y restauración | 03:08:43 → **2 min** desde T0 (meta ≤ 120 min) |
| Detector del proyecto | marcó 657 de 43,218; 199 de 200 alterados (recall 0.995) y 458 falsas alarmas (1.1%) |
| ¿Se usó la huella SHA-256? | Sí: no coincidía con el manifiesto antes de restaurar y coincide después |
| ¿Se avisó a las personas correctas? | El azul redactó el aviso de 5 líneas para el responsable del tratamiento y el custodio |
| Qué falló | El detector solo da el conteo de marcados, no los índices; el informe de detección omitió la segunda escritura de la bitácora y la encontró la contención; la cuenta de desarrollo tenía permiso de escritura sobre la base vigente |
| Controles nuevos | Base vigente de solo lectura con aprobación de dos personas; verificación SHA-256 en cada carga que bloquee el pipeline; alerta inmediata y bitácora append-only; MFA y rotación de credenciales de desarrollo; pruebas de reglas de negocio en la carga |

## Límites (importantes)
- **Los tiempos son de agentes de IA y no representan a personas**; un equipo humano tardaría más. Sirven para comprobar que el procedimiento y las herramientas funcionan de punta a punta, no para medir la respuesta humana.
- El azul marcó como «posible manipulación» la ausencia de 1,782 créditos liquidados. Fue un defecto de la herramienta de inyección (descartaba las filas liquidadas al escribir la base alterada), no un ataque. Ya se corrigió en `simulacro_detector.py`: la base alterada conserva las 45,000 filas y el resultado se repite igual (199 de 200, 458 falsas alarmas).
- El segundo intento (5 salarios) lo halló la comparación campo por campo del azul, no el detector, que no se volvió a correr sobre esa versión.
- El rojo no intentó evadir la detección. No es una prueba contra un adversario adaptativo.

## Ataque distribuido con nginx delante de la guardia (E052d)
nginx hizo de proxy inverso por IP (2 peticiones por segundo por IP, ráfaga de 4, 4 conexiones por IP) con 20 atacantes de IP distintas (unas 50 peticiones por segundo cada uno) y 20 usuarios legítimos de otras IP (un mensaje cada 8 s), 40 s por escenario. Resultados en `resultados_waf.json`:
| Escenario | Ataque bloqueado | Legítimos atendidos |
|---|---|---|
| Sin nginx, guardia v3 | 99.2% | 47 de 88 (53%) |
| nginx + guardia v1 | 99.6% | 5 de 98 (5%) |
| nginx + guardia v3 | 99.7% | 40 de 89 (45%) |
Los rechazos a legítimos son sobre todo 503 (plazas de concurrencia ocupadas): el atacante, nginx, la guardia y el motor comparten 2 núcleos, así que la prueba no distingue más. nginx no es un WAF comercial (sin reglas OWASP ni red de distribución); es el mismo tipo de control, el límite por IP en el borde.
