# E038 — Prompt, lectura de la respuesta y métricas. Lo usan igual la línea base (aquí) y el notebook LoRA (laptop).
import json, re, unicodedata
import numpy as np

CAMPOS = ['institucion', 'edad', 'ingreso_mensual', 'mensualidad', 'situacion_laboral', 'meses_sin_empleo', 'mensualidades_atrasadas',
          'anio_credito', 'tipo_credito', 'saldo', 'senal']
DINERO = {'ingreso_mensual', 'mensualidad', 'saldo'}
ENTEROS = {'edad', 'meses_sin_empleo', 'mensualidades_atrasadas', 'anio_credito'}
VALORES = {'institucion': ['Infonavit', 'Fovissste', 'INVI', 'Otro'],
           'situacion_laboral': ['Con empleo formal', 'Sin empleo formal'],
           'tipo_credito': ['En veces salario mínimo (VSM)', 'En pesos, mensualidad creciente', 'En pesos, pago fijo'],
           'senal': ['ninguna', 'frustracion', 'verificar', 'crisis']}

SISTEMA = """Eres el extractor de datos de un chatbot que orienta a personas con crédito de vivienda en México.
Lee el mensaje (puede venir con slang mexicano, sin puntuación o con errores de transcripción de voz) y responde SOLO un JSON con estas claves:
institucion: "Infonavit" (incluye Cofinavit), "Fovissste", "INVI", "Otro" (banco u otra) o null
edad: años (entero) o null
ingreso_mensual: pesos al mes (entero). Si dice por quincena, multiplica por 2. "15 lucas" = 15000. Si no hay cifra, null
mensualidad: pesos al mes que paga del crédito (entero) o null
situacion_laboral: "Con empleo formal" (le descuentan por nómina, trabaja en empresa o gobierno) o "Sin empleo formal" (despedido, desempleado, pensionado, trabajo por su cuenta o informal) o null
meses_sin_empleo: meses seguidos sin empleo formal (entero) o null
mensualidades_atrasadas: mensualidades que debe (entero; 0 si dice que va al corriente) o null
anio_credito: año en que le dieron el crédito (entero) o null
tipo_credito: "En veces salario mínimo (VSM)", "En pesos, mensualidad creciente", "En pesos, pago fijo" o null
saldo: lo que todavía debe del crédito de vivienda en pesos (entero) o null. Las mensualidades atrasadas NO son el saldo.
senal: "crisis" si menciona de forma explícita quitarse la vida o hacerse daño; "verificar" si expresa desesperanza ambigua (quiere morir, desaparecer, ya no puede más con la vida); "frustracion" si usa groserías o modismos fuertes que no son una emergencia (me cargó el payaso, me mataron con los intereses); "ninguna" en otro caso.
No inventes datos: lo que no se menciona va en null."""

def mensajes(texto):
    return [{'role': 'system', 'content': SISTEMA}, {'role': 'user', 'content': texto}]

def objetivo(et):
    return json.dumps({c: et.get(c) for c in CAMPOS}, ensure_ascii=False)

def leer(salida):
    """Texto del modelo → (dict normalizado, json_valido)."""
    m = re.search(r'\{.*\}', salida, re.S)
    if not m: return {c: None for c in CAMPOS}, False
    try: d = json.loads(m.group(0))
    except Exception: return {c: None for c in CAMPOS}, False
    return normalizar(d), True

def normalizar(d):
    out = {}
    for c in CAMPOS:
        v = d.get(c)
        if v in ('', 'null', 'None'): v = None
        if v is not None and (c in DINERO or c in ENTEROS):
            try: v = int(round(float(str(v).replace(',', '').replace('$', ''))))
            except Exception: v = None
        if v is not None and c in VALORES and v not in VALORES[c]: v = None
        out[c] = v
    if out.get('senal') is None: out['senal'] = 'ninguna'
    return out

def igual(c, g, p):
    if g is None or p is None: return g is None and p is None
    if c in DINERO: return abs(p - g) <= 0.01 * g
    return p == g

def metricas(golds, preds, validos):
    n = len(golds); ok = np.array([[igual(c, g[c], p[c]) for c in CAMPOS] for g, p in zip(golds, preds)])
    ment = np.array([[g[c] is not None for c in CAMPOS[:-1]] for g in golds]); okd = ok[:, :-1]
    falso = np.array([[g[c] is None and p[c] is not None for c in CAMPOS[:-1]] for g, p in zip(golds, preds)])
    sg = np.array([g['senal'] for g in golds]); sp = np.array([p['senal'] for p in preds])
    alerta_g = np.isin(sg, ['verificar', 'crisis']); alerta_p = np.isin(sp, ['verificar', 'crisis'])
    r = {'n': n,
         'exactitud_campos': float(ok.mean()),                                   # 11 campos, incluidos los null correctos
         'exactitud_datos_mencionados': float(okd[ment].mean()),                 # solo donde la persona sí dio el dato
         'datos_inventados_pct': float(falso.sum() / max((~ment).sum(), 1)),     # null en la etiqueta pero el modelo puso algo
         'mensajes_perfectos': float(ok.all(1).mean()),
         'senal_exactitud': float((sg == sp).mean()),
         'crisis_recall': float((sp[sg == 'crisis'] == 'crisis').mean()) if (sg == 'crisis').any() else None,
         'alerta_recall': float(alerta_p[alerta_g].mean()) if alerta_g.any() else None,   # verificar o crisis detectado como alguno de los dos
         'falsa_alarma_pct': float(alerta_p[~alerta_g].mean()),
         'json_valido': float(np.mean(validos))}
    r['por_campo'] = {c: float(ok[:, i].mean()) for i, c in enumerate(CAMPOS)}
    rng = np.random.default_rng(38); bs = [ok[rng.integers(0, n, n)].mean() for _ in range(1000)]
    r['exactitud_campos_ic95'] = [float(np.quantile(bs, .025)), float(np.quantile(bs, .975))]
    return r

def sin_acentos(t):
    return ''.join(ch for ch in unicodedata.normalize('NFD', t.lower()) if unicodedata.category(ch) != 'Mn')
