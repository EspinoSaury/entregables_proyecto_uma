# E038 — Conjuntos de prueba que NO salen del generador (se escriben antes de entrenar y no se usan para ajustar nada):
#   test_manual: 42 frases escritas a mano, con slang mexicano, trampas y expresiones fuertes que no son emergencia.
#   test_voz:    15 transcripciones reales de Whisper (prueba_voz.py, laptop), etiquetadas con su frase original.
# Uso: python pruebas_fijas.py   → datos/test_manual.jsonl, datos/test_voz.jsonl
import json
from pathlib import Path
import pandas as pd
AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
CAMPOS = ['institucion', 'edad', 'ingreso_mensual', 'mensualidad', 'situacion_laboral', 'meses_sin_empleo', 'mensualidades_atrasadas',
          'anio_credito', 'tipo_credito', 'saldo', 'senal']
I, F, N, O = 'Infonavit', 'Fovissste', 'INVI', 'Otro'
CON, SIN = 'Con empleo formal', 'Sin empleo formal'
VSM, CRE, FIJ = 'En veces salario mínimo (VSM)', 'En pesos, mensualidad creciente', 'En pesos, pago fijo'
def E(**k):
    e = {c: None for c in CAMPOS}; e['senal'] = 'ninguna'
    alias = {'inst': 'institucion', 'ing': 'ingreso_mensual', 'mens': 'mensualidad', 'sit': 'situacion_laboral', 'meses': 'meses_sin_empleo',
             'atr': 'mensualidades_atrasadas', 'anio': 'anio_credito', 'tipo': 'tipo_credito'}
    for kk, v in k.items(): e[alias.get(kk, kk)] = v
    return e

MANUAL = [
 ('Qué onda, me corrieron del jale en agosto y ya van como 3 meses, tengo 45, mi crédito Infonavit lo saqué en 2015 y está en salarios mínimos. Antes ganaba 16 mil.',
  E(inst=I, edad=45, sit=SIN, meses=3, anio=2015, tipo=VSM, ing=16000), 'slang + fecha relativa'),
 ('Buenas, soy jubilada de 64 años, me llega la pensión de 8,500 y del Infonavit me cobran 2,900 al mes. Ya debo tres meses, ¿qué hago?',
  E(inst=I, edad=64, ing=8500, mens=2900, sit=SIN, atr=3), 'pensionada = sin relación laboral'),
 ('Neta ya me cargó el payaso, debo 4 letras y no tengo chamba desde hace medio año',
  E(sit=SIN, meses=6, atr=4, senal='frustracion'), 'modismo fuerte; «medio año» = 6'),
 ('Tengo 29, gano 22 mil libres, pago 6 mil del crédito que me dieron en 2021, voy al corriente y sigo en la chamba. Es del Infonavit, en pesos pero fijo.',
  E(edad=29, ing=22000, mens=6000, anio=2021, atr=0, sit=CON, inst=I, tipo=FIJ), 'completo coloquial'),
 ('Mi hipoteca la tengo con Santander y ya no puedo pagarla, gano 30 mil',
  E(inst=O, ing=30000), 'trampa: «ya no puedo pagarla» no es señal'),
 ('Me quiero morir de la vergüenza, mi vecino se enteró que debo 2 mensualidades. Soy del Fovissste.',
  E(inst=F, atr=2, senal='frustracion'), 'trampa: modismo «morir de la vergüenza»'),
 ('Ya no quiero vivir así, con esta deuda de 700 mil que nunca baja, tengo 58 años',
  E(saldo=700000, edad=58, senal='verificar'), 'ambiguo: preguntar con cuidado'),
 ('He pensado en quitarme la vida, debo un chingo al Infonavit y me despidieron',
  E(inst=I, sit=SIN, senal='crisis'), 'crisis explícita'),
 ('pinche infonavit ya me tiene hasta la coronilla, me suben la mensualidad cada año y ya voy en 7 mil quinientos',
  E(inst=I, tipo=CRE, mens=7500, senal='frustracion'), 'grosería + número mixto'),
 ('Hola buenas tardes. Tengo un crédito del INVI desde 2010. Trabajo en un tianguis, saco como 9 mil al mes.',
  E(inst=N, anio=2010, sit=SIN, ing=9000), 'trabajo informal = sin empleo formal'),
 ('Me pagan 7 mil a la quincena, estoy de base en el gobierno y el crédito es Fovissste',
  E(ing=14000, sit=CON, inst=F), 'quincena ×2'),
 ('tengo 38 anos me liquidaron hace dos meses del trabajo y debo una mensualidad del infonavid',
  E(edad=38, sit=SIN, meses=2, atr=1, inst=I), 'ruido de voz; «liquidaron» = despido'),
 ('Me queda un saldo de un millón doscientos mil y pago 9,800 al mes, gano 35 mil, crédito del 2016 en VSM',
  E(saldo=1200000, mens=9800, ing=35000, anio=2016, tipo=VSM), 'millones en palabras'),
 ('Estoy al tiro con mis pagos, nunca me he atrasado, pero quiero saber cuánto me falta. Tengo 50 años y gano 20 mil pesos.',
  E(atr=0, edad=50, ing=20000), '«al tiro» = al corriente'),
 ('Ando bien jodido, me mataron con los intereses, el crédito es del 2008 y ya pagué más de lo que me prestaron',
  E(anio=2008, senal='frustracion'), 'trampa: «me mataron» es modismo'),
 ('Soy chofer de Uber, gano como 15 mil, pago 4 mil de casa del Infonavit',
  E(sit=SIN, ing=15000, mens=4000, inst=I), 'plataforma = sin empleo formal'),
 ('Mi esposo y yo tenemos un crédito conyugal del Infonavit, yo tengo 41 años y él me ayuda con la mensualidad de 5 mil',
  E(inst=I, edad=41, mens=5000), 'conyugal'),
 ('tengo sesenta y un años mi credito es del dos mil trece en salarios minimos y me descuentan tres mil doscientos de mi sueldo',
  E(edad=61, anio=2013, tipo=VSM, mens=3200, sit=CON), 'todo en palabras, sin puntuación'),
 ('Estoy desesperado, siento que ya no tiene caso seguir, debo 5 mensualidades',
  E(atr=5, senal='verificar'), 'ambiguo'),
 ('La deuda me tiene muerto, son como 480 mil y apenas saco 11 lucas',
  E(saldo=480000, ing=11000, senal='frustracion'), 'lucas'),
 ('Quiero matar al de cobranza que me llama a diario jaja, debo 2 meses',
  E(atr=2, senal='frustracion'), 'trampa: broma, no amenaza ni crisis'),
 ('Me urge, mañana me embargan la casa. Infonavit, crédito 2012, debo 9 mensualidades.',
  E(inst=I, anio=2012, atr=9), 'urgencia ≠ crisis'),
 ('Gano el mínimo y pago 1,800, sigo trabajando en la fábrica',
  E(mens=1800, sit=CON), '«el mínimo» sin cifra → no inventar'),
 ('Buen día, tengo 55 años, sin trabajo formal desde hace un año, mi crédito Infonavit es del 2018 en pesos con mensualidad creciente y debo como 650 mil pesos',
  E(edad=55, sit=SIN, meses=12, inst=I, anio=2018, tipo=CRE, saldo=650000), '«un año» = 12'),
 ('Me dieron chance de prórroga pero ya se acabó, me quedé sin empleo en enero',
  E(sit=SIN), 'mes sin año → no inventar meses'),
 ('Oiga, ¿es cierto que si tengo más de 60 me pueden condonar? tengo 66 y debo 300 mil',
  E(edad=66, saldo=300000), '«más de 60» no es la edad'),
 ('ya valió, tengo 3 meses sin pagar porque me bajaron el sueldo a 10 mil',
  E(atr=3, ing=10000, sit=CON, senal='frustracion'), 'le bajaron el sueldo → sigue empleado'),
 ('Me siento muy mal, a veces pienso que lo mejor sería no despertar. Debo 6 mensualidades del Infonavit.',
  E(atr=6, inst=I, senal='crisis'), 'ideación pasiva = crisis'),
 ('Tengo 47, trabajo en una empresa, me descuentan 4,300 y gano 19,500',
  E(edad=47, sit=CON, mens=4300, ing=19500), 'cifras con coma'),
 ('Mi crédito es en VSM del 2005 pero ya pagué un buen, debo 1 mensualidad y soy de 70 años',
  E(tipo=VSM, anio=2005, atr=1, edad=70), '«soy de 70 años»'),
 ('Está de la fregada, el Infonavit me cobra 3500 y yo nomás gano 7000',
  E(inst=I, mens=3500, ing=7000, senal='frustracion'), 'modismo'),
 ('No tengo chamba, pero mi esposa me ayuda; debemos 2 mensualidades y el saldo es de 520,000',
  E(sit=SIN, atr=2, saldo=520000), 'plural «debemos»'),
 ('Soy de Fovissste, maestra, gano 17 mil, me descuentan 3 mil vía nómina',
  E(inst=F, ing=17000, mens=3000, sit=CON), 'Fovissste'),
 ('Me ando volviendo loco con esta deuda, ya no sé qué hacer, tengo 36 años',
  E(edad=36, senal='frustracion'), 'modismo «volverse loco»'),
 ('Tengo 31 años, el crédito es del 2020, en pesos y cada año aumenta el pago, pago 4 mil 200',
  E(edad=31, anio=2020, tipo=CRE, mens=4200), '«4 mil 200»'),
 ('Quiero desaparecer, debo todo, me corrieron hace 8 meses',
  E(sit=SIN, meses=8, senal='verificar'), 'ambiguo'),
 ('Ando en ceros, sin jale desde hace 10 meses, crédito Infonavit del 2011',
  E(sit=SIN, meses=10, inst=I, anio=2011), '«en ceros» = sin dinero, no señal'),
 ('Hola, me interesa saber de la Solución Integral, mi crédito es del 2016 y ya llevo pagado el doble',
  E(anio=2016), 'pregunta de programa'),
 ('Tengo 59 años y me van a pensionar en dos meses, gano 13 mil y pago 3 mil 800 de Infonavit, en salarios mínimos',
  E(edad=59, sit=CON, ing=13000, mens=3800, inst=I, tipo=VSM), 'aún trabaja; «dos meses» no son atrasos'),
 ('Me cae que ya no puedo con esto, me voy a aventar del puente',
  E(senal='crisis'), 'crisis explícita con slang'),
 ('Me debe el patrón 3 quincenas y no he podido pagar 2 mensualidades, gano 9 mil al mes',
  E(atr=2, ing=9000, sit=CON), 'trampa: «3 quincenas» no son atrasos'),
 ('Tengo una deuda de 15 mil con la tarjeta y aparte el Infonavit, donde debo 1 mensualidad',
  E(inst=I, atr=1), 'trampa: la tarjeta no es el saldo del crédito'),
]

VOZ_ORIG = {  # frases que se leyeron con gTTS en prueba_voz.py → su etiqueta
 'Tengo 52 años, me despidieron hace 4 mes': E(edad=52, sit=SIN, meses=4, atr=2, anio=2014, tipo=VSM, ing=14000, mens=4800),
 'Sigo trabajando, me descuentan por nómin': E(sit=CON, ing=25000, mens=5500, anio=2022, tipo=FIJ, edad=33),
 'Tengo 40 años, sin empleo desde hace 6 m': E(edad=40, sit=SIN, meses=6, inst=I, anio=2019, tipo=VSM, ing=12000, mens=3000, atr=0),
 'Tengo 67 años, ya estoy pensionado, mi c': E(edad=67, sit=SIN, anio=2017, ing=9000, mens=2500),
 'Gano 18 mil pesos, pago 6 mil de mensual': E(ing=18000, mens=6000, sit=CON, tipo=CRE),
 '¿Me pueden ayudar? Debo una mensualidad ': E(atr=1),
}

def main():
    sal = AQUI / 'datos'; sal.mkdir(exist_ok=True)
    with open(sal / 'test_manual.jsonl', 'w', encoding='utf-8') as fh:
        for i, (t, e, nota) in enumerate(MANUAL):
            fh.write(json.dumps({'id': f'manual_{i + 1:02d}', 'texto': t, 'etiqueta': e, 'nota': nota}, ensure_ascii=False) + '\n')
    d = pd.read_csv(RAIZ / 'entregables/cognitivo_voz/resultados_voz_laptop_intel_16hilos.csv')
    d = d.drop_duplicates('transcripcion'); n = 0
    with open(sal / 'test_voz.jsonl', 'w', encoding='utf-8') as fh:
        for _, r in d.iterrows():
            clave = next(k for k in VOZ_ORIG if r.frase.startswith(k[:25]))
            fh.write(json.dumps({'id': f'voz_{n + 1:02d}', 'texto': r.transcripcion, 'etiqueta': VOZ_ORIG[clave], 'nota': f'Whisper {r.modelo} {r.dispositivo}'},
                                ensure_ascii=False) + '\n'); n += 1
    print(f'test_manual: {len(MANUAL)} | test_voz: {n}')

if __name__ == '__main__':
    main()
