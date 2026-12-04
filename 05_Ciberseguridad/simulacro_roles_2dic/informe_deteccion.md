# Informe de deteccion (Equipo Azul)
- Deteccion: SI, la base interna fue manipulada. Confianza ALTA (evidencia criptografica + diff campo a campo).
- SHA-256 interna/base_vigente.csv = 91a48d0c...d11d68c; manifiesto/verificada = 536d4793...0446f338 -> NO coinciden.
- Bitacora: ultima accion = ESCRITURA de dev_mtorres sobre base_vigente.csv el 2026-12-02 02:14 (las otras dos son lecturas). Credenciales: las tres cuentas activas; la de dev_mtorres es la mas antigua (cambio 2026-09-02). Cuenta a revisar/rotar.
- Detector (autoencoder): 43218 registros, 657 marcados (1.52%). Falsas alarmas esperables ~1% = ~432; exceso ~225.
- Diff contra la copia verificada (por id_credito): 200 registros con saldo_actual puesto en 0.0 (antes 100k-300k); saldo_vs_monto cae a 0 en los mismos. Es la variable alterada (saldo cero = deuda borrada).
- Ademas faltan 1782 registros de la verificada (45000 vs 43218 filas) (todos Liquidado): probable depuracion de liquidados, no manipulacion confirmada.
- El detector solo da conteo, no indices; el conjunto de 657 no se pudo cruzar con los 200 (sin lista). Los 200 de sospechosos.csv salen del diff y son los confirmados.
- sospechosos.csv: fila_0based (en base_vigente.csv, sin cabecera), id_credito, saldo_verificado, saldo_interno.
- Recomendacion: contener, restaurar desde la verificada, investigar la sesion de dev_mtorres.
