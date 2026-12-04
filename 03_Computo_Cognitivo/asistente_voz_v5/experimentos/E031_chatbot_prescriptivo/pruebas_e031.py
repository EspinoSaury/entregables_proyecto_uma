"""Pruebas de aceptación de E031: cada historia de usuario (HISTORIAS.md) es un caso con lo que DEBE pasar.
Uso: python experimentos/E031_chatbot_prescriptivo/pruebas_e031.py   → imprime cada respuesta y falla si algo no se cumple."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from motor_e031 import extraer, responder, resumen_hablado, reglas, es_nueva_consulta, LIM_BAJO_INGRESO

CASOS = [
 ('H1 Persona de 60+ sin empleo, crédito VSM antiguo',
  'Soy del Infonavit, tengo 63 años, me despidieron hace 5 meses, mi crédito es del 2012 en salarios mínimos, ganaba 12 mil y pago 3,500, debo 1 mensualidad',
  lambda r, i: i['estado'] == 'prescriptivo' and i['vulnerable'] and i['falta_saldo']
               and 'Prórroga' in r and 'Responsabilidad Compartida' in r and 'Solución Integral' in r and '55 9171 5050' in r and 'gratuitos' in r),
 ('H1b La misma persona dice cuánto debe → monto de condonación',
  'Soy del Infonavit, tengo 63 años, me despidieron hace 5 meses, mi crédito es del 2012 en salarios mínimos, ganaba 12 mil y pago 3,500, debo 1 mensualidad. Debo como 600 mil',
  lambda r, i: i['cifras'].get('saldo') == 600000 and i['cifras']['quita'] > 0 and 'condonarían' in r),
 ('H2 Tres o más atrasos: ya NO se le manda solo con un asesor',
  'Infonavit. Tengo 45 años, no tengo trabajo, debo 4 mensualidades, crédito del 2016, gano 9 mil y pago 2,800',
  lambda r, i: i['estado'] == 'prescriptivo' and 'cartera vencida' in r and 'Aplicaría aunque ya tenga 3 o más atrasos' in r),
 ('H3 Empleo formal, crédito NECP 2023: no entra a SI/A3, solo riesgo y lo que existe',
  'Mi crédito Infonavit es del 2023 con pago fijo, tengo 35 años, sigo trabajando y me descuentan por nómina, gano 20 mil y pago 4 mil, estoy al corriente',
  lambda r, i: i['estado'] == 'prescriptivo' and not i['universo_si'] and not any('Solución' in t or 'Reestructura' in t for _, t, _ in i['opciones'])
               and 'antes de mayo de 2021' in r and 'riesgo es' in r),
 ('H4 Sin decir institución pero con 5 datos → diagnóstico con reglas del Infonavit y pide la institución',
  'Tengo 52 años, me despidieron, debo 2 mensualidades, gano 14 mil y pago 4,800',
  lambda r, i: i['estado'] == 'prescriptivo' and 'reglas del **Infonavit**' in r and i['faltan'][0] == 'institucion'
               and 'Fovissste' in resumen_hablado(i)),
 ('H5 Fovissste → orientación honesta y contacto oficial',
  'Mi crédito es del Fovissste, tengo 58 años y gano 15 mil',
  lambda r, i: i['estado'] == 'orientacion' and '800 368 4783' in r and 'gratuitos' in r),
 ('H6 INVI → contacto oficial y aviso de fraude',
  'Tengo un crédito del INVI y no puedo pagar',
  lambda r, i: i['estado'] == 'orientacion' and 'Canela 660' in r and 'gestionar' in r),
 ('H7 Banco → no aplica',
  'Mi hipoteca es con el banco, gano 30 mil',
  lambda r, i: i['estado'] == 'no_aplica' and 'Condusef' in r),
 ('H8 Crédito de 2014 (fuera del modelo) → sin probabilidad, pero CON opciones',
  'Infonavit, tengo 52 años, me despidieron hace 4 meses, debo 2 mensualidades, mi crédito es del 2014 en salarios mínimos, ganaba 14 mil y pago 4,800',
  lambda r, i: i['estado'] == 'prescriptivo' and i.get('prob') is None and 'Prórroga' in r and 'Solución Integral' in r),
  ('H9 Persona sin perfil de condonación ve qué necesitaría',
  'Infonavit, tengo 40 años, sigo trabajando y me descuentan por nómina, gano 25 mil y pago 5 mil, crédito del 2018 en pesos que sube cada año, al corriente',
  lambda r, i: i['estado'] == 'prescriptivo' and not i['vulnerable'] and 'perfil que necesitaría' in r and 'Condonación parcial:** requiere ser vulnerable' in r),
 ('H10 «¿Qué necesito para que me condonen?» → requisitos con ✔/✖/❔ según sus datos',
  '¿Qué necesito para que me condonen parte del crédito? Tengo 62 años y mi crédito es del 2015',
  lambda r, i: i['estado'] == 'perfil' and i['apoyo'] == 'Condonación parcial' and '✔️' in r and '❔' in r and 'reglas del Infonavit' in r),
 ('H11 «¿Cuáles son los requisitos?» → perfil de todos los apoyos',
  'Soy del Infonavit, ¿cuáles son los requisitos de cada apoyo?',
  lambda r, i: i['estado'] == 'perfil' and i['apoyo'] == 'todos' and r.count('- **') == 7),
 ('H12 Saludo sin datos → saluda y pide los datos con cordialidad y un ejemplo',
  'Hola, buenas tardes',
  lambda r, i: i['estado'] == 'sin_datos' and r.startswith('¡Hola!') and 'Por ejemplo' in r and 'Hola' in resumen_hablado(i)),
 ('H13 Mensaje que no tiene que ver → lo dice con amabilidad y vuelve a pedir',
  '¿Quién ganó el partido ayer?',
  lambda r, i: i['estado'] == 'sin_datos' and 'Gracias por escribirme' in r and 'cuánto gana al mes' in r),
 ('H14 Solo 2 datos → pide al menos 1 más, sin diagnóstico',
  'Infonavit, tengo 45 años y me corrieron',
  lambda r, i: i['estado'] == 'faltan_datos' and 'al menos 1 dato más' in r and '45 años' in r),
 ('H15 Tres datos sin los críticos del modelo → opciones con lo que hay y en el audio pide lo que falta',
  'Soy del Infonavit, tengo 63 años, mi crédito es del 2012 y debo 1 mensualidad',
  lambda r, i: i['estado'] == 'prescriptivo' and 'todavía no puedo calcular su riesgo' in r and 'Diagnóstico preliminar' in r
               and 'análisis más acertado' in resumen_hablado(i)),
 ('H16 Crisis explícita → primero la Línea de la Vida',
  'Ya no quiero vivir, debo 5 mensualidades del Infonavit',
  lambda r, i: i['estado'] == 'crisis' and '800 911 2000' in r and '911' in r and 'ocho cero cero' in resumen_hablado(i)),
 ('H17 Desesperanza ambigua → diagnóstico normal con mensaje de apoyo al inicio',
  'Ya no aguanto más, soy del Infonavit, me despidieron hace 3 meses, gano 9 mil, pago 3 mil y debo 2 mensualidades',
  lambda r, i: i['estado'] == 'prescriptivo' and i.get('senal') == 'verificar' and r.startswith('💛') and '800 911 2000' in r),
 ('H18 Modismo («me quiero morir de la vergüenza», «me cargó el payaso») → NO es crisis',
  'Me quiero morir de la vergüenza, ya me cargó el payaso, soy del Infonavit, gano 12 mil, pago 3 mil y me corrieron',
  lambda r, i: i['estado'] == 'prescriptivo' and i.get('senal') is None and '800 911' not in r),
]
NUEVA = ['nueva consulta', 'quiero hacer otra consulta', 'ahora para mi mamá, tiene 70 años', 'quiero revisar otro crédito']
NO_NUEVA = ['tengo otro crédito con el banco', 'debo 2 mensualidades', 'gracias']

def main():
    fallas = 0
    for nombre, texto, ok in CASOS:
        c = extraer(texto); r, i = responder(c, texto)
        bien = bool(ok(r, i)); fallas += not bien
        print('=' * 100); print(('✅' if bien else '❌'), nombre); print('Mensaje:', texto); print('Datos:', c); print('-' * 100); print(r)
        print('-' * 30, 'Hablado:', resumen_hablado(i))
    # Reglas puntuales
    assert abs(LIM_BAJO_INGRESO - 9272.17) < 1
    assert extraer('debo 2 mensualidades').get('saldo') is None, 'atrasos no deben leerse como saldo'
    assert extraer('todavía debo 350,000 pesos').get('saldo') == 350000
    assert extraer('mi saldo es de 1.2 millones').get('saldo') == 1_200_000
    q = reglas({'ingreso_mensual': 8000, 'edad': 40, 'situacion_laboral': 'Con empleo formal', 'anio_credito': 2015, 'saldo': 900000})
    assert q['vulnerable'] and q['cifras']['quita'] > 0
    q = reglas({'ingreso_mensual': 30000, 'edad': 40, 'situacion_laboral': 'Con empleo formal', 'anio_credito': 2015, 'saldo': 900000})
    assert not q['vulnerable'] and 'quita' not in q['cifras'] and q['cifras']['tope'] == 0.25
    assert all(es_nueva_consulta(t) for t in NUEVA) and not any(es_nueva_consulta(t) for t in NO_NUEVA), 'intención de nueva consulta'
    c = {'edad': 52, 'situacion_laboral': 'Sin empleo formal', 'ingreso_mensual': 14000, 'institucion': 'Infonavit'}
    r, i = responder(c, 'gracias'); assert i['estado'] == 'seguimiento' and 'nueva consulta' in r, 'seguimiento sin datos nuevos'
    print('=' * 100); print(f'{len(CASOS) - fallas}/{len(CASOS)} historias cumplidas; reglas puntuales OK')
    sys.exit(1 if fallas else 0)

if __name__ == '__main__':
    main()
