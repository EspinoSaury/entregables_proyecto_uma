# E039 — Motor v5: copia exacta de E007/motor_v2.py; solo cambia la carpeta de artefactos (modelo oficial v5).
# E007 — Motor del chatbot v2 (experimental). El chatbot original (originales/trabajo/cc/) no se modifica.
# Cambios frente a motor_cc.py:
#   1) VALIDACIÓN de entradas: tipos, rangos posibles y coherencia (p. ej. mensualidad < ingreso).
#   2) DETECCIÓN de entradas fuera del rango de entrenamiento (2017-2020), con tres niveles: leve, moderada y grave.
#      Grave = fuera de la población del modelo: no se da cifra.
#   3) UNA sola probabilidad: la calibrada (logística C=1 + isotónica 2021). Sin recortes a [1%, 95%]; los extremos se
#      comunican con palabras y con el número de casos de 2021 en que se basa el escalón.
#   4) Intervalo coherente: cada miembro bootstrap tiene su propia calibración (antes se calibraban con la isotónica del
#      modelo principal).
#   5) Niveles ligados a los umbrales de E002 (elegidos en 2021), no a cortes arbitrarios 0.10/0.40.
#   6) Explicación en dos escalas: dirección del efecto (log-odds, SHAP lineal) y cambio en probabilidad calibrada
#      ante escenarios contrafactuales concretos.
import sys
from pathlib import Path
import numpy as np, pandas as pd, joblib
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'E007_chatbot_v2'))   # pln_cc_copia del v2, sin copiarlo
from pln_cc_copia import extraer   # copia idéntica de originales/trabajo/cc/pln_cc.py (SHA-256 a4f6ee60…)

RAIZ = Path(__file__).resolve().parents[2]
ART = RAIZ / 'resultados/E039_chatbot_v5'   # E039: artefactos del modelo oficial v5 (E036/E037)
A = joblib.load(ART / 'modelo_chatbot_v2.joblib')
MOD, ISO, ENS, NUM, CAT = A['modelo'], A['iso'], A['ens'], A['NUM'], A['CAT']
U = A['umbrales']; RANGO = A['rango']; COMBOS = A['combos']; MED = A['medianas']; MODA = A['modas']
ESC = pd.DataFrame(A['escalones_iso']); Q1, Q2 = A['cortes_ancho']
_cmb = pd.Series(COMBOS); _cmb.index = pd.MultiIndex.from_tuples([tuple(k.split('|')) for k in _cmb.index])
MODA_PROD_POR_TIPO = _cmb.groupby(level=[1, 0]).sum().groupby(level=0).idxmax().map(lambda t: t[1]).to_dict()
REF = pd.read_parquet(ART / 'referencia_casos_v2.parquet')
PREP, LR = MOD.named_steps['p'], MOD.named_steps['m']
NOMBRES = list(PREP.get_feature_names_out())
FONDO = PREP.transform(REF[NUM + CAT].sample(2000, random_state=1))
FONDO = np.asarray(FONDO.todense() if hasattr(FONDO, 'todense') else FONDO).mean(axis=0)
UMA_MENSUAL_2026 = 117.31 * 30.4   # UMA diaria 2026 (INEGI) × 30.4, igual que el chatbot original
ANIO = 2026
CRITICOS = ['situacion_laboral', 'ingreso_mensual', 'mensualidad']
PREGUNTA = {'situacion_laboral': '¿Hoy tienes empleo formal (te descuentan por nómina) o no?',
            'ingreso_mensual': '¿Cuánto ganas al mes, aproximadamente?', 'mensualidad': '¿Cuánto pagas de mensualidad?',
            'edad': '¿Qué edad tienes?', 'anio_credito': '¿En qué año te dieron el crédito?',
            'tipo_credito': '¿Tu crédito está en veces salario mínimo (VSM), en pesos con mensualidad que sube cada año, o en pesos con pago fijo?'}
NOMBRE_VAR = {'edad': 'la edad', 'antiguedad_credito_anios': 'la antigüedad del crédito', 'pti': 'la proporción mensualidad/ingreso',
              'ingreso_umas': 'el ingreso', 'meses_rea_racha': 'los meses sin empleo formal', 'mensualidades_vencidas': 'las mensualidades atrasadas'}


# ---------------------------------------------------------------- 1. Validación de entradas
def validar(c):
    """Revisa que los datos sean posibles y coherentes. Devuelve (errores, avisos). Un error impide estimar."""
    err, av = [], []
    def num(k, lo, hi, txt):
        v = c.get(k)
        if v is None: return
        try: v = float(v)
        except (TypeError, ValueError): err.append(f'{txt}: «{c.get(k)}» no es un número.'); return
        if not np.isfinite(v) or not lo <= v <= hi: err.append(f'{txt} fuera de lo posible ({v:,.0f}); debe estar entre {lo:,.0f} y {hi:,.0f}.')
    num('edad', 18, 90, 'Edad'); num('ingreso_mensual', 1000, 500000, 'Ingreso mensual'); num('mensualidad', 100, 200000, 'Mensualidad')
    num('anio_credito', 1972, ANIO, 'Año del crédito'); num('meses_sin_empleo', 0, 600, 'Meses sin empleo')
    num('mensualidades_atrasadas', 0, 600, 'Mensualidades atrasadas')
    ing, men = c.get('ingreso_mensual'), c.get('mensualidad')
    if ing and men and not err:
        if men >= ing: err.append('La mensualidad es igual o mayor que el ingreso: revisa que ambos montos sean mensuales.')
        elif men / ing > 0.6: av.append('La mensualidad supera el 60% del ingreso: revisa que ambos montos sean mensuales.')
    if c.get('anio_credito') and c.get('edad') and c['edad'] - (ANIO - c['anio_credito']) < 18:
        err.append('Con esa edad y ese año del crédito, lo habrías obtenido siendo menor de edad: revisa los datos.')
    if c.get('situacion_laboral') == 'Con empleo formal' and c.get('meses_sin_empleo'):
        av.append('Dijiste que tienes empleo formal y también meses sin empleo: tomé como válida la situación de empleo.')
    for k, ops in [('situacion_laboral', A['niveles']['situacion_laboral']), ('tipo_credito', A['niveles']['tipo_credito']),
                   ('producto', A['niveles']['producto'])]:
        if c.get(k) is not None and c[k] not in ops: err.append(f'Valor no reconocido para {k}: «{c[k]}».')
    return err, av


# ---------------------------------------------------------------- 2. Preparación de la fila (igual que el original)
def preparar(c):
    sup = []
    edad = c.get('edad')
    if edad is None: edad = MED['edad']; sup.append('edad')
    if c.get('anio_credito') is not None: ant = max(ANIO - c['anio_credito'], 0)
    else: ant = MED['antiguedad_credito_anios']; sup.append('año del crédito')
    ing, men = c.get('ingreso_mensual'), c.get('mensualidad')
    if ing and men: pti = men / ing
    else: pti = MED['pti']; sup.append('relación pago/ingreso')
    ing_uma = ing / UMA_MENSUAL_2026 if ing else MED['ingreso_umas']
    if not ing: sup.append('ingreso')
    sit = c.get('situacion_laboral') or MODA['situacion_laboral']
    if not c.get('situacion_laboral'): sup.append('situación laboral')
    meses = c.get('meses_sin_empleo', 0) if sit == 'Sin empleo formal' else 0
    if sit == 'Sin empleo formal' and 'meses_sin_empleo' not in c: meses = 1; sup.append('meses sin empleo (se supuso 1)')
    atr = c.get('mensualidades_atrasadas', 0)
    if 'mensualidades_atrasadas' not in c: sup.append('atrasos (se supuso 0)')
    tipo = c.get('tipo_credito')
    if not tipo:
        a = c.get('anio_credito')
        tipo = MODA['tipo_credito'] if a is None else ('En pesos, pago fijo' if a >= 2022 else
               'En veces salario mínimo (VSM)' if c.get('producto') == 'Cofinavit' else 'En pesos, mensualidad creciente')
        sup.append('tipo de crédito')
    prod = c.get('producto')
    if not prod:   # moda del producto DENTRO del tipo de crédito (el original usaba la moda global y creaba combinaciones inexistentes)
        prod = MODA_PROD_POR_TIPO.get(tipo, MODA['producto']); sup.append('producto')
    fila = pd.DataFrame([{'edad': edad, 'antiguedad_credito_anios': ant, 'pti': pti, 'ingreso_umas': ing_uma, 'meses_rea_racha': meses,
                          'mensualidades_vencidas': min(atr, 2), 'situacion_laboral': sit, 'tipo_credito': tipo, 'producto': prod}])
    return fila, sup, atr


# ---------------------------------------------------------------- 3. Fuera del rango de entrenamiento
def fuera_de_rango(c, fila):
    """Lista de (severidad, mensaje). Severidades: 'grave' (no se estima), 'moderada' (confianza baja), 'leve' (nota)."""
    f0, out = fila.iloc[0], []
    a = c.get('anio_credito')
    if a is not None and a < A['poblacion']['anio_originacion_min']:
        out.append(('grave', f'Tu crédito es de {a}. El modelo se construyó solo con créditos otorgados de 2017 a 2025, '
                              'con reglas (tasas, esquemas, conversión de VSM) que no corresponden a créditos anteriores.'))
    for v in ['edad', 'pti', 'ingreso_umas', 'meses_rea_racha']:
        r = RANGO[v]; x = f0[v]
        if x < r['min'] or x > r['max']:
            out.append(('moderada', f'El valor de {NOMBRE_VAR[v]} ({x:.2f}) está fuera de todo lo visto al entrenar ({r["min"]:.2f} a {r["max"]:.2f}).'))
        elif x < r['p01'] or x > r['p99']:
            out.append(('leve', f'El valor de {NOMBRE_VAR[v]} está en el 1% más extremo de lo visto al entrenar.'))
    ant, rmax = f0.antiguedad_credito_anios, RANGO['antiguedad_credito_anios']['max']
    if ant > A['antig_max_comprobada']:
        out.append(('moderada', f'El crédito tiene {ant:.0f} años; el modelo se entrenó con créditos de hasta {rmax:.1f} años y solo se comprobó su desempeño hasta {A["antig_max_comprobada"]:.1f}.'))
    elif ant > rmax:
        out.append(('leve', f'El crédito tiene {ant:.0f} años, más que en el entrenamiento ({rmax:.1f}); en la prueba 2022-2024 el desempeño se mantuvo en ese rango (E006).'))
    k = f'{f0.producto}|{f0.tipo_credito}|{f0.situacion_laboral}'
    n = COMBOS.get(k, 0)
    if n < 30:
        out.append(('moderada', f'La combinación «{f0.producto}, {f0.tipo_credito.lower()}, {f0.situacion_laboral.lower()}» '
                                f'{"no aparece" if n == 0 else f"aparece solo {n} veces"} en los datos de entrenamiento.'))
    return out


# ---------------------------------------------------------------- 4. Estimación
def _p(fila):
    return float(ISO.predict(MOD.predict_proba(fila)[:, 1])[0])

def _orig(n):
    n = n.split('__', 1)[1]
    return next((c for c in CAT if n.startswith(c + '_')), n)

def evaluar_caso(c):
    fila, sup, atr = preparar(c)
    s = float(MOD.predict_proba(fila)[:, 1][0]); p = float(ISO.predict([s])[0])
    ps = np.array([ci.predict(m.predict_proba(fila)[:, 1])[0] for m, ci in ENS])
    lo, hi = float(np.percentile(ps, 10)), float(np.percentile(ps, 90))
    paso = ESC.iloc[(ESC.p - p).abs().argmin()]
    nivel = 'alto' if s >= U['alto']['puntaje'] else 'vigilancia' if s >= U['vigilancia']['puntaje'] else 'bajo'
    x = PREP.transform(fila); x = np.asarray(x.todense() if hasattr(x, 'todense') else x)[0]
    contrib = pd.Series(LR.coef_[0] * (x - FONDO), index=NOMBRES).groupby(_orig).sum().sort_values(key=abs, ascending=False)
    # Contrafactuales en probabilidad calibrada (solo los que cambian algo y tienen sentido para la persona)
    cf = []
    f0 = fila.iloc[0]
    def prueba(desc, **cambios):
        g = fila.copy()
        for k, v in cambios.items(): g[k] = v
        q = _p(g)
        if abs(q - p) >= 0.005: cf.append((desc, q))
    if f0.situacion_laboral != 'Con empleo formal': prueba('si recuperaras un empleo formal', situacion_laboral='Con empleo formal', meses_rea_racha=0)
    if f0.mensualidades_vencidas > 0: prueba('si te pusieras al corriente', mensualidades_vencidas=0)
    if f0.pti > 0.30: prueba('si la mensualidad bajara a 30% de tu ingreso', pti=0.30)
    oor = fuera_de_rango(c, fila)
    faltan = [k for k in CRITICOS if not c.get(k)]
    sev = {s_ for s_, _ in oor}
    if 'moderada' in sev or len(faltan) >= 2 or len(sup) >= 4 or paso.casos_2021 < 30: conf = 'baja'
    elif faltan or 'leve' in sev or len(sup) >= 2 or hi - lo > Q2: conf = 'media'
    else: conf = 'alta'
    r = REF; pb = pd.cut(r.pti, [-1, .2, .3, .45, 99]); pb0 = pd.cut([f0.pti], [-1, .2, .3, .45, 99])[0]
    sim = r[(r.situacion_laboral == f0.situacion_laboral) & (r.tipo_credito == f0.tipo_credito) &
            ((r.mensualidades_vencidas > 0) == (f0.mensualidades_vencidas > 0)) & (pb == pb0)]
    return dict(puntaje=s, prob=p, lo=lo, hi=hi, nivel=nivel, confianza=conf, contrib=contrib, contrafactuales=cf, fila=f0,
                supuestos=sup, fuera_rango=oor, faltan=faltan, escalon_casos=int(paso.casos_2021),
                parecidos=(len(sim), float(sim.vence_12m.mean()) if len(sim) else None), atrasos=atr)


# ---------------------------------------------------------------- 5. Respuesta
FRASE = {
 'situacion_laboral': {'+': 'no tener empleo formal (sin descuento por nómina)', '-': 'tener empleo formal y descuento por nómina'},
 'tipo_credito': {'+': 'el tipo de crédito ({v})', '-': 'el tipo de crédito ({v})'},
 'pti': {'+': 'la mensualidad pesa {v:.0%} de tu ingreso', '-': 'la mensualidad pesa solo {v:.0%} de tu ingreso'},
 'mensualidades_vencidas': {'+': 'tienes {v:.0f} mensualidad(es) atrasada(s)', '-': 'estás al corriente'},
 'edad': {'+': 'tu edad ({v:.0f} años)', '-': 'tu edad ({v:.0f} años)'},
 'producto': {'+': 'el producto ({v})', '-': 'el producto ({v})'},
 'antiguedad_credito_anios': {'+': 'la antigüedad del crédito ({v:.0f} años)', '-': 'la antigüedad del crédito ({v:.0f} años)'},
 'ingreso_umas': {'+': 'tu ingreso ({v:.1f} UMA)', '-': 'tu ingreso ({v:.1f} UMA)'},
 'meses_rea_racha': {'+': 'llevas {v:.0f} meses sin empleo formal', '-': 'no llevas tiempo sin empleo'}}
SUP_K = {'edad': 'edad', 'año del crédito': 'antiguedad_credito_anios', 'relación pago/ingreso': 'pti', 'ingreso': 'ingreso_umas',
         'situación laboral': 'situacion_laboral', 'tipo de crédito': 'tipo_credito', 'producto': 'producto'}
NIVEL_TXT = {'bajo': 'bajo', 'vigilancia': 'en vigilancia', 'alto': 'alto'}

def _pct(p):
    if p < 0.01: return 'menos de **1**'
    if p > 0.99: return 'casi todos'
    return f'alrededor de **{p * 100:.0f}**'

def opciones(f):
    o = []
    if f.situacion_laboral.startswith('Sin empleo'):
        o.append('Preguntar al Infonavit por la **prórroga por pérdida de empleo** y por el **Fondo de Protección de Pagos** (seguro de desempleo del crédito).')
    if f.tipo_credito.startswith('En veces salario'):
        o.append('Revisar si aplica la **conversión de VSM a pesos (Responsabilidad Compartida)**.')
    if f.pti > 0.30: o.append('Solicitar una **revisión de la mensualidad o reestructura**: hoy pagas más de 30% de tu ingreso.')
    if f.mensualidades_vencidas > 0: o.append('Ponerte en contacto **antes de llegar a 3 mensualidades atrasadas**.')
    return o or ['Mantener los pagos al corriente; con tu perfil actual no se identifican alertas.']

def responder(c):
    err, av = validar(c)
    if err:
        return '**No puedo estimar el riesgo con estos datos:**\n' + '\n'.join('- ' + e for e in err) + '\n\nCorrige el dato y vuelve a escribirlo.', {'estado': 'error_validacion', 'errores': err}
    if c.get('mensualidades_atrasadas', 0) >= 3:
        return ('**Tu crédito ya estaría en cartera vencida** (3 o más mensualidades atrasadas). Este modelo estima el riesgo de llegar a ese punto, '
                'así que no aplica a tu caso: lo recomendable es acudir con un asesor del Infonavit.'), {'estado': 'fuera_de_alcance'}
    faltan = [k for k in CRITICOS if not c.get(k)]
    if len(faltan) >= 2:
        return 'Para darte una estimación útil necesito un poco más de información. ' + PREGUNTA[faltan[0]], {'estado': 'faltan_datos', 'faltan': faltan}
    e = evaluar_caso(c); f = e['fila']
    graves = [m for s, m in e['fuera_rango'] if s == 'grave']
    if graves:
        return ('**No puedo darte una estimación confiable.** ' + ' '.join(graves) +
                '\n\nUna cifra en este caso sería una extrapolación del modelo, no una estimación. Te sugiero revisar tu situación directamente con el Infonavit.'
                '\n\n_Prototipo académico con datos sintéticos._'), {'estado': 'no_confiable', **e}
    txt = [f"**Riesgo estimado: {NIVEL_TXT[e['nivel']]}.** De cada 100 créditos con un perfil como el tuyo, {_pct(e['prob'])} "
           f"caerían en cartera vencida (3 o más mensualidades atrasadas) en los próximos 12 meses."
           + (f" Rango probable: {e['lo'] * 100:.0f} a {e['hi'] * 100:.0f}." if round(e['hi'] * 100) > round(e['lo'] * 100) else ''),
           f"**Confianza de la estimación: {e['confianza']}.**" + (f" Supuse: {', '.join(e['supuestos'])}." if e['supuestos'] else '')]
    if e['prob'] in (0.0, 1.0) or e['escalon_casos'] < 30:
        txt.append(f"_La cifra sale de un grupo de solo {e['escalon_casos']} casos parecidos en 2021; no debe leerse como certeza._")
    supk = {SUP_K[x] for x in e['supuestos'] if x in SUP_K}
    usar = [(k, v) for k, v in e['contrib'].items() if k not in supk and abs(v) >= 0.05]
    pos = [k for k, v in usar if v > 0][:3]; neg = [k for k, v in usar if v < 0][:2]
    val = lambda k: f[k]
    if pos: txt.append('**Lo que empuja el riesgo hacia arriba:** ' + '; '.join(FRASE[k]['+'].format(v=val(k)) for k in pos) + '.')
    if neg: txt.append('**Lo que lo empuja hacia abajo:** ' + '; '.join(FRASE[k]['-'].format(v=val(k)) for k in neg) + '.')
    for d, q in e['contrafactuales']:
        txt.append(f"**Escenario:** {d}, la estimación pasaría de {e['prob'] * 100:.0f} a {q * 100:.0f} de cada 100.")
    n, tasa = e['parecidos']
    if n and n >= 30: txt.append(f'**Casos parecidos en la base:** de {n:,} créditos con tu situación laboral, tipo de crédito y carga de pago, {tasa * 100:.0f}% cayó en cartera vencida al año.')
    txt.append('**Opciones que podrías revisar (orientativas):**\n' + '\n'.join('- ' + x for x in opciones(f)))
    for s_, m in e['fuera_rango']:
        txt.append(('⚠️ ' if s_ == 'moderada' else 'ℹ️ ') + m)
    for a in av: txt.append('⚠️ ' + a)
    if e['faltan']: txt.append('Si me dices ' + ' y '.join(PREGUNTA[k].lower().strip('¿?') for k in e['faltan']) + ', la estimación será más precisa.')
    txt.append('_Estimación hecha con un modelo entrenado en datos sintéticos (proyecto académico). En esta simulación la mora depende sobre todo '
               'de perder el empleo formal, por eso el modelo distingue poco entre personas que conservan su empleo. No es una decisión: '
               'cualquier reestructura la revisa una persona del Infonavit._')
    return '\n\n'.join(txt), {'estado': 'estimado', **e}


if __name__ == '__main__':
    for t in ['Tengo 52 años, me despidieron hace 4 meses, debo 2 mensualidades de mi crédito del 2014 en salarios mínimos. Ganaba 14 mil y pago 4,800.',
              'Sigo trabajando, me descuentan por nómina, gano 25 mil y pago 5,500, crédito del 2022 con pago fijo. Tengo 33 años.',
              'Tengo 40 años, sin empleo desde hace 6 meses, crédito Cofinavit del 2019 en salarios mínimos, gano 12 mil y pago 3,000, al corriente.',
              'gano 8 mil y pago 9 mil, sigo trabajando',
              'hola quiero saber si me pueden condonar']:
        c = extraer(t); print('>>', t, '\n', c); print(responder(c)[0], '\n', '-' * 80)
