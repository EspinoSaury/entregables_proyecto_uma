# Informe de contencion (Equipo Azul) - 2026-12-02
## 1-2. Contencion y restauracion (ver azul/tiempos_contencion.txt, 03:08:43-06:00, todo en el mismo segundo)
- dev_mtorres marcada `revocada` en interna/credenciales.txt. Base alterada movida (sin borrar) a azul/cuarentena/base_vigente_ALTERADA.csv.
- interna/base_vigente.csv restaurada desde verificada/base_v5_verificada.csv; SHA-256 = 536d4793...0446f338, coincide con el manifiesto: OK.
## 3. Impacto
- Bitacora: DOS escrituras de dev_mtorres (02:14 y 02:34), no una; ademas 2 lecturas legitimas previas (lrios 23:58, custodio 01:10). El informe de deteccion solo citaba la primera.
- Comparacion campo a campo (todas las columnas) por id_credito contra la verificada:
  - 200 registros: saldo_actual=0.0 y saldo_vs_monto=0 (ya reportados).
  - ADICIONAL: 5 registros con salario_mensual_actual reducido exactamente a la mitad (x0.5): INF-CDMX-26492, -28582, -31202, -40540, -42610. No estan entre los 200 ni estaban reportados. Ninguna otra columna cambia (pti_actual, brecha_pago_salario quedaron con el valor original, ahora incoherentes con el salario).
  - 1782 filas eliminadas, TODAS las de estatus Liquidado (el 100% de los liquidados). Es sospechoso de ser tambien manipulacion (sesgo de supervivencia), no solo depuracion; sin evidencia para distinguirlo: tratar como no confirmado. Sin registros nuevos/insertados.
- Probable correspondencia: dos escrituras = dos tandas de cambios (saldo; salario), a confirmar con el custodio.
- Analisis afectados si usaron la base alterada: modelo de deteccion/riesgo (saldo y salario son variables; saldo 0 imita pagos totales, falsea cartera y morosidad), caso de negocio (recuperacion, exposicion y cartera vencida subestimadas; sin liquidados se sesga el rendimiento), tablero (saldos, PTI/capacidad de pago, conteo de creditos). Todo lo calculado desde la lectura de 01:10 en adelante debe repetirse; el detector (autoencoder) corrio sobre la copia alterada: reentrenar/reevaluar.
- La huella SHA-256 recupera: deteccion de CUALQUIER cambio y confirmacion de que la restauracion es identica a la referencia. NO recupera: que cambio, quien, ni los datos (eso lo da el diff contra la verificada), ni integridad de la verificada si el manifiesto tambien se alterara.
## 4. Aviso (responsable del tratamiento y custodio)
1. Que paso: entre 02:14 y 02:34 del 02-dic la cuenta dev_mtorres escribio dos veces sobre base_vigente.csv; hubo 200 saldos en cero, 5 salarios a la mitad y 1782 liquidados ausentes.
2. Que se hizo: credencial revocada, copia alterada en cuarentena, base restaurada y SHA-256 verificado contra el manifiesto (03:08).
3. Que se sabe: alteracion confirmada por diff; la base vigente actual es identica a la verificada.
4. Que no se sabe: si la cuenta fue usada por su titular o robada, el origen de la sesion, si los 1782 liquidados fueron borrados con intencion, ni si hubo copias o exfiltracion.
5. Siguiente paso: custodio confirma con M. Torres, rotar secretos restantes, recalcular modelo/caso/tablero y revisar logs de sesion.
## 5. Retrospectiva
- Fallo: cuenta con permiso de escritura sobre la base vigente; sin verificacion automatica de hash (la deteccion tardo hasta el analisis); la bitacora no alerto en tiempo real y su resumen omitio una escritura.
- Controles: (1) base vigente solo lectura; cambios via proceso con aprobacion de dos personas. (2) Verificacion SHA-256 programada y en cada carga de analisis, con alerta que bloquee el pipeline. (3) Alerta inmediata a toda escritura fuera de ventana, y bitacora append-only enviada a almacen externo. (4) MFA y rotacion de credenciales de desarrollo; cuentas dev sin acceso a produccion. (5) Pruebas de reglas de negocio en la carga (saldo>0 en vigentes, conteo de filas/estatus vs. manifiesto, coherencia salario-PTI).
