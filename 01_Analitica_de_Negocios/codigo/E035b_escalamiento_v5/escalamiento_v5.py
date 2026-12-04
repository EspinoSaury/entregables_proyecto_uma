# E035b — Misma cuenta de E035, con las métricas del modelo OFICIAL en la base v5 (E037, s42). No modifica E035.
# Cambian solo 3 supuestos: prevalencia de alerta, sensibilidad y tasa de mora a 12 meses (las 3 del mismo conjunto de prueba de E037).
# Todas las cifras salen de SUPUESTOS explícitos (tabla SUP) con su fuente; cambiar un supuesto y volver a correr recalcula todo.
# Salidas: resultados/E035b_escalamiento_v5/{fases.csv, flujo_5_anios.csv, resumen.json}
import json
from pathlib import Path
import pandas as pd
RAIZ = Path(__file__).resolve().parents[2]; SAL = RAIZ / 'resultados/E035b_escalamiento_v5'; SAL.mkdir(parents=True, exist_ok=True)
FX = 19.0228   # FIX Banxico 20-nov-2026

SUP = {   # supuesto: (valor, fuente)
 'prevalencia_alerta': (0.2710064948271888, 'E037 s42: la logística lineal oficial en v5 alerta a 27.10% de las fotos de prueba 2022-2024 (umbral 0.0599)'),
 'sensibilidad': (0.8194855247826477, 'E037 s42: con esas alertas detecta 81.95% de quienes caen en mora en 12 meses (v5)'),
 'tasa_mora_12m': (11157 / 73751, 'E037 s42: 11,157 eventos en 73,751 fotos de prueba 2022-2024 (15.13%), el mismo conjunto de las otras 2 cifras'),
 'costo_contacto': (20000 / 438, 'Moody\'s Local 2023: 438 cuentas por asesor telefónico al mes; costo de asesor junior $20,000/mes (clase 13-15)'),
 'min_revision_caso': (10, 'Incidente de Analítica: 10 minutos por expediente'),
 'costo_hora_analista': (30000 / 160, 'Clase 13-15: analista junior $25-35 mil al mes de costo empresa; 160 h'),
 'tokens_entrada_conv': (3000, 'Supuesto: conversación de 4 turnos con contexto de herramientas'),
 'tokens_salida_conv': (800, 'Supuesto'),
 'usd_millon_entrada': (0.59, 'Groq, Llama 3.3 70B (CloudZero, oct-2026)'),
 'usd_millon_salida': (0.79, 'Groq, Llama 3.3 70B (CloudZero, oct-2026)'),
 'fraccion_voz': (0.30, 'Supuesto: 30% de conversaciones por voz (personas mayores)'),
 'min_audio_conv': (1.5, 'Supuesto: 1.5 minutos de audio por conversación'),
 'veces_tiempo_real_gpu': (21.8, 'Prueba de voz en RTX 5060: Whisper small transcribe 21.8 veces más rápido que el tiempo real'),
 'usd_hora_gpu': (1.006, 'AWS g5.xlarge (A10G), on-demand us-east-1'),
 'quita_vpn_por_credito_base': (415.73e6 / 21482, 'E029 S4 (v5): ΔVPN de A3 en escenario Base / créditos del universo'),
 'quita_vpn_por_credito_estres': (61.75e6 / 21482, 'E029 S4 (v5): ΔVPN de A3 en estrés inflacionario'),
 'fraccion_universo_si': (21482 / 43218, 'Base v5: créditos anteriores a mayo de 2021 / créditos activos'),
 'saldo_promedio': (1_773_266_127e3 / 5_559_594, 'Infonavit mar-2024: cartera total / número de créditos hipotecarios'),
 'perdida_dado_incumplimiento': (0.7678, 'Infonavit mar-2024: cobertura de la cartera en etapa 3 (reserva / saldo vencido)'),
 'mora_evitada_por_alerta': (0.01, 'SUPUESTO conservador: 1 de cada 100 alertas correctas evita caer en mora gracias al contacto temprano'),
}
S = {k: v for k, (v, _) in SUP.items()}

# Salarios mensuales de costo empresa (clase 13-15, punto medio del rango)
SAL_MES = {'Project manager de datos': 70000, 'Científico de datos': 90000, 'Ingeniero de datos': 70000, 'Analista de datos': 30000,
           'Especialista en seguridad': 80000, 'Ingeniero MLOps': 85000}
FASES = {
 'F0 Académico (hoy)': dict(creditos=45000, conversaciones_mes=0, equipo={}, infra_mes=0, licencias_mes=0, alcance='Prototipo con datos sintéticos de la CDMX'),
 'F1 Piloto CDMX con datos reales': dict(creditos=100000, conversaciones_mes=5000,
     equipo={'Project manager de datos': 0.5, 'Científico de datos': 1, 'Ingeniero de datos': 1, 'Analista de datos': 1, 'Especialista en seguridad': 0.25},
     infra_mes=15000, licencias_mes=10 * 365, alcance='Una delegación del Infonavit en la CDMX; validar con datos reales antes de crecer'),
 'F2 917 mil casos (requisito del problema)': dict(creditos=917000, conversaciones_mes=40000,
     equipo={'Project manager de datos': 1, 'Científico de datos': 2, 'Ingeniero de datos': 2, 'Analista de datos': 2, 'Especialista en seguridad': 0.5, 'Ingeniero MLOps': 1},
     infra_mes=60000, licencias_mes=40 * 365, alcance='Los 917 mil casos de cobros excesivos que cita el problema prototípico'),
 'F3 Nacional Infonavit': dict(creditos=5559594, conversaciones_mes=250000,
     equipo={'Project manager de datos': 2, 'Científico de datos': 4, 'Ingeniero de datos': 4, 'Analista de datos': 4, 'Especialista en seguridad': 1, 'Ingeniero MLOps': 2},
     infra_mes=250000, licencias_mes=150 * 365, alcance='5.56 millones de créditos hipotecarios (Infonavit, mar-2024)'),
}

filas = []
for nom, f in FASES.items():
    n = f['creditos']
    alertas_anio = n * S['prevalencia_alerta']
    revision_anio = alertas_anio * S['min_revision_caso'] / 60 * S['costo_hora_analista']           # revisión humana de cada alerta
    revisores = alertas_anio * S['min_revision_caso'] / 60 / (160 * 12)                              # analistas de tiempo completo
    personal_anio = sum(SAL_MES[p] * k for p, k in f['equipo'].items()) * 12
    llm_anio = f['conversaciones_mes'] * 12 * (S['tokens_entrada_conv'] * S['usd_millon_entrada'] + S['tokens_salida_conv'] * S['usd_millon_salida']) / 1e6 * FX
    horas_audio_mes = f['conversaciones_mes'] * S['fraccion_voz'] * S['min_audio_conv'] / 60
    gpu_horas_mes = horas_audio_mes / S['veces_tiempo_real_gpu']
    voz_anio = max(gpu_horas_mes, 730 if f['conversaciones_mes'] else 0) * S['usd_hora_gpu'] * FX * 12     # mínimo: 1 GPU encendida todo el mes
    infra_anio = f['infra_mes'] * 12; lic_anio = f['licencias_mes'] * 12
    operacion = personal_anio + infra_anio + lic_anio + llm_anio + voz_anio
    mantenimiento = 0.20 * operacion if operacion else 0                                              # clase: 15-25% anual
    total = operacion + mantenimiento + revision_anio if operacion else 130500
    # Valor (clase 13-15: ahorros + ingresos/recuperación)
    ahorro_contacto = (S['sensibilidad'] - S['prevalencia_alerta']) * n * S['costo_contacto']   # contactar 27% en vez de 82% al azar, 1 vez al año
    verdaderos_positivos = n * S['tasa_mora_12m'] * S['sensibilidad']
    perdida_por_credito = S['saldo_promedio'] * S['perdida_dado_incumplimiento']
    perdida_evitada = verdaderos_positivos * S['mora_evitada_por_alerta'] * perdida_por_credito
    equilibrio_creditos = (total / perdida_por_credito) if f['conversaciones_mes'] else None
    valor_a3 = n * S['fraccion_universo_si'] * S['quita_vpn_por_credito_base']
    valor_a3_estres = n * S['fraccion_universo_si'] * S['quita_vpn_por_credito_estres']
    real = bool(f['conversaciones_mes'])          # F0 es sintético: no se le atribuye valor económico
    filas.append({'fase': nom, 'alcance': f['alcance'], 'creditos': n, 'alertas_al_anio': round(alertas_anio), 'revisores_tiempo_completo': round(revisores, 1),
                  'personal_anio': personal_anio, 'infra_anio': infra_anio, 'licencias_anio': lic_anio, 'llm_anio': round(llm_anio), 'voz_gpu_anio': round(voz_anio),
                  'gpu_horas_mes': round(gpu_horas_mes, 1), 'revision_humana_anio': round(revision_anio), 'mantenimiento_anio': round(mantenimiento),
                  'costo_total_anio': round(total), 'costo_por_credito_anio': round(total / n, 2),
                  'ahorro_contacto_anio': round(ahorro_contacto) if real else None, 'moras_detectadas_anio': round(verdaderos_positivos),
                  'perdida_evitada_1pct_anio': round(perdida_evitada) if real else None,
                  'moras_a_evitar_para_pagarse': round(equilibrio_creditos, 1) if real else None,
                  'contexto_valor_politica_A3_vpn_base': round(valor_a3) if real else None,
                  'contexto_valor_politica_A3_vpn_estres': round(valor_a3_estres) if real else None})
F = pd.DataFrame(filas); F.to_csv(SAL / 'fases.csv', index=False)

# Flujo de caja a 5 años de la fase F2 (método de la clase 13-15): año 0 = construcción; años 1-5 = operación.
f2 = F.iloc[2]
inversion0 = 0.5 * f2.personal_anio + 0.25 * f2.infra_anio + 1_255_808          # medio año de equipo + infraestructura inicial + corrección de datos (IC Analítica)
salidas = [inversion0] + [f2.costo_total_anio] * 5
# Beneficio anual atribuible al SISTEMA (no a la política A3, que es decisión institucional):
#   (1) ahorro operativo por focalizar el contacto; (2) pérdida evitada con el supuesto conservador de 1%.
ent_base = [0] + [f2.ahorro_contacto_anio + f2.perdida_evitada_1pct_anio] * 5
ent_estres = [0] + [f2.ahorro_contacto_anio] * 5           # escenario pesimista: solo el ahorro operativo, sin ninguna mora evitada
def metricas(ent, sal, tasa=0.10):
    neto = [e - s for e, s in zip(ent, sal)]; acum = pd.Series(neto).cumsum().tolist()
    be = next((i - 1 + abs(acum[i - 1]) / neto[i] for i in range(1, len(acum)) if acum[i - 1] < 0 <= acum[i]), None)
    roi = (sum(ent) - sum(sal)) / sum(sal) * 100
    vpn = sum(x / (1 + tasa) ** t for t, x in enumerate(neto))
    return neto, acum, be, roi, vpn
res = {}
flujo = []
for esc, ent in [('Ahorro operativo + 1% de moras evitadas', ent_base), ('Solo ahorro operativo', ent_estres)]:
    neto, acum, be, roi, vpn = metricas(ent, salidas)
    res[esc] = {'break_even_anios': None if be is None else round(be, 2), 'roi_5_anios_pct': round(roi, 1), 'vpn_10pct': round(vpn)}
    for t in range(6): flujo.append({'escenario': esc, 'anio': t, 'salidas': round(salidas[t]), 'entradas': round(ent[t]), 'neto': round(neto[t]), 'acumulado': round(acum[t])})
pd.DataFrame(flujo).to_csv(SAL / 'flujo_5_anios.csv', index=False)
json.dump({'tipo_cambio': FX, 'supuestos': {k: {'valor': v, 'fuente': s} for k, (v, s) in SUP.items()}, 'salarios_mes': SAL_MES,
           'F2_metricas': res}, open(SAL / 'resumen.json', 'w'), indent=1, ensure_ascii=False)
pd.set_option('display.width', 250)
print(F.drop(columns=['alcance']).T.to_string()); print(pd.DataFrame(flujo).to_string(index=False)); print(res)
