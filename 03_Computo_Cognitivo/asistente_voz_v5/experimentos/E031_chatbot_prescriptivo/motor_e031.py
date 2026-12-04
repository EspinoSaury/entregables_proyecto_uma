# E031 — Chatbot prescriptivo: además del riesgo (motor v2, sin cambios), dice QUÉ OPCIÓN le corresponde a cada persona.
# - Las opciones salen de REGLAS explícitas (Producto 3, propuesta A3, E029), no del modelo: transparentes y auditables.
# - Cada opción dice si EXISTE HOY en la institución o si es PROPUESTA del proyecto.
# - También responde a quien ya tiene 3 o más atrasos (el v2 solo lo mandaba con un asesor).
# - Pregunta con quién es el crédito (Infonavit, Fovissste, INVI u otro) y, si hace falta para la condonación, cuánto debe.
# - Respuesta en 4 partes: su situación · lo que le corresponde · qué hacer hoy (contactos oficiales) · aviso contra fraudes.
# El motor v2 (experimentos/E007_chatbot_v2/motor_v2.py) se importa sin modificarlo.
import os, re, sys, unicodedata
from pathlib import Path
import numpy as np

AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / 'experimentos/E007_chatbot_v2'))
# E039: el modelo de riesgo se elige con UMA_MODELO ('v5' = oficial E037, 'v2' = E007). El v2 no se modifica.
MODELO = os.environ.get('UMA_MODELO', 'v5').lower()   # E039 cumplió su regla: v5 por omisión
if MODELO == 'v5':
    sys.path.insert(0, str(RAIZ / 'experimentos/E039_chatbot_v5'))
    import motor_v5 as V2                   # noqa: E402  (mismo motor, artefactos del modelo oficial v5)
else:
    MODELO = 'v2'
    import motor_v2 as V2                   # noqa: E402  (carga el modelo calibrado del v2)
from pln_cc_copia import extraer as extraer_v2   # noqa: E402

ANIO = 2026
UMA_M_2026 = 117.31 * 30.4                  # igual que P3 y el chatbot v2
LIM_BAJO_INGRESO = 2.6 * UMA_M_2026         # ≈ $9,272 al mes
# Tabla oficial de tasas 2026 del Infonavit por ingreso en UMA (la misma de P3 / E029)
TABLA_UMA = [2.6, 2.7, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.6]
TABLA_TASA = [3.69, 3.88, 4.45, 5.40, 6.34, 7.29, 8.19, 8.90, 9.60, 10.45]
PLAZO_MAX_MESES = 360                       # 30 años
G_SALARIAL = 0.03                           # escenario Base de P3
ING_SIN_EMPLEO = 0.70                       # supuesto de P3: sin empleo formal se vive con ~70% del último ingreso
TOPE, TOPE_VULNERABLE = 0.25, 0.20

# Contactos verificados en fuentes oficiales el 22-nov-2026 (ver informe E031)
CONTACTO = {
    'Infonavit': ('**Infonatel:** 55 9171 5050 (CDMX) o 800 008 3900 (sin costo), de lunes a viernes de 7:30 a 21:00 y fines de semana '
                  'de 9:00 a 15:00. En línea: *Mi Cuenta Infonavit* en portalmx.infonavit.org.mx.',
                  'a Infonatel, cincuenta y cinco, noventa y uno, setenta y uno, cincuenta, cincuenta'),
    'Fovissste': ('**Fovissste:** 800 368 4783 (sin costo). Oficinas: Miguel Noreña 28, colonia San José Insurgentes, Benito Juárez, CDMX. '
                  'En línea: fovissste.gob.mx.', 'al Fovissste, ochocientos, trescientos sesenta y ocho, cuarenta y siete, ochenta y tres'),
    'INVI': ('**INVI:** Canela 660, colonia Granjas México, Iztacalco, CDMX. En línea: invi.cdmx.gob.mx. '
             'Si no sabe a dónde acudir, Locatel: 55 5658 1111.', 'a Locatel, cincuenta y cinco, cincuenta y seis, cincuenta y ocho, once, once'),
}
FRAUDE = ('🔒 **Cuidado con los fraudes:** los trámites del Infonavit, el Fovissste y el INVI son **gratuitos** y se hacen solo por sus '
          'canales oficiales. Nadie puede cobrarle por "gestionar" una reestructura o una condonación, y nunca dé su contraseña.')
NO_DECISION = '_Esto es una orientación, no una decisión: cada caso lo revisa una persona de la institución. Prototipo académico con datos sintéticos._'

# ---------------------------------------------------------------- 0. Conversación (22-nov-2026, pedido del usuario)
# - Si el mensaje no trae datos del crédito, se vuelven a pedir con cordialidad (sin regañar).
# - Con 3 o más datos se da el diagnóstico con lo que hay y se piden los que faltan "para un análisis más acertado" (también en el audio).
# - Se pueden hacer varias consultas en la misma sesión ("nueva consulta").
# - Si el mensaje expresa una crisis, lo primero es la ayuda (Línea de la Vida, verificada el 22-nov-2026).
DIAG = ['situacion_laboral', 'ingreso_mensual', 'mensualidad', 'mensualidades_atrasadas', 'anio_credito', 'edad', 'tipo_credito']  # orden en que se piden
MIN_DATOS = 3
NIVEL = {'bajo': 'bajo', 'vigilancia': 'medio (conviene vigilarlo)', 'alto': 'alto'}   # el v2 decía «en vigilancia»
PIDE = {'institucion': 'con quién es su crédito (Infonavit, Fovissste, INVI o un banco)', 'edad': 'su edad',
        'ingreso_mensual': 'cuánto gana al mes', 'mensualidad': 'cuánto paga de mensualidad',
        'situacion_laboral': 'si hoy tiene empleo formal (si le descuentan por nómina) o no',
        'mensualidades_atrasadas': 'si va al corriente o cuántas mensualidades debe', 'anio_credito': 'en qué año le dieron el crédito',
        'tipo_credito': 'si su crédito está en salarios mínimos o en pesos', 'saldo': 'cuánto debe en total, aproximadamente'}
EJEMPLO = ('_Por ejemplo: "Mi crédito es del Infonavit, del 2016, tengo 52 años, me despidieron hace 4 meses, ganaba 14 mil, '
           'pago 4,800 y debo 2 mensualidades"._')
AYUDA_CRISIS = ('💛 **Lo que me cuenta es importante y no tiene que pasarlo solo.** Si está pensando en hacerse daño, llame ahora a la '
                '**Línea de la Vida: 800 911 2000**, gratuita, confidencial y disponible las 24 horas. Si está en peligro inmediato, llame al **911**.')
AYUDA_VERIFICAR = ('💛 Noto que está pasando por un momento muy pesado. Si en algún momento siente que no puede más o piensa en hacerse daño, '
                   'la **Línea de la Vida (800 911 2000)** atiende gratis las 24 horas. Una deuda tiene soluciones, y aquí van algunas.')
_CRISIS = r'quitarme la vida|quitarse la vida|suicid|matarme\b|no quiero (?:seguir )?vivir|aventar(?:me)? (?:del|de un|al) puente|acabar con mi vida|' \
          r'no despertar|hacerme dano|colgarme|tirarme (?:del|de un|al)'
_VERIFICAR = r'me quiero morir(?! de (?:la )?(?:verguenza|risa|hambre|sueno|pena))|ya no puedo mas(?! con (?:los|las|el|la) pago)|no aguanto mas|' \
             r'(?:quiero|quisiera) desaparecer|no tiene caso seguir|no veo salida|ya no quiero seguir|no vale la pena nada'
_SALUDO = r'^\s*(?:hola|buen(?:as|os)? (?:dias|tardes|noches)|buen dia|que tal|que onda|saludos|oiga|disculpe)\b'
_NUEVA = (r'\b(?:nueva|otra) consulta\b|(?:consultar|revisar|ver|checar) (?:otro credito|otra persona|el (?:credito|caso) de)|'
          r'ahora (?:es )?(?:para|por|de) mi (?:mama|papa|esposa|esposo|hij[oa]|herman[oa]|suegr[oa]|abuel[oa]|tia|tio)|empezar de nuevo|desde cero')

def senal(texto):
    """'crisis' | 'verificar' | None, con reglas conservadoras (E038 evalúa un modelo para esto; mientras, reglas)."""
    t = _norm(texto or '')
    if re.search(_CRISIS, t): return 'crisis'
    if re.search(_VERIFICAR, t): return 'verificar'
    return None

def es_nueva_consulta(texto):
    return bool(re.search(_NUEVA, _norm(texto or '')))

def datos_diag(c):
    return [k for k in DIAG if c.get(k) is not None]

def faltantes(c, con_inst=True):
    f = ([] if c.get('institucion') or not con_inst else ['institucion']) + [k for k in DIAG if c.get(k) is None]
    return f

def _lista(ks):
    xs = [PIDE[k] for k in ks]
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]

def _ya_tengo(c):
    from_ = {'institucion': 'crédito del {}', 'edad': '{} años', 'ingreso_mensual': 'gana ${:,.0f}', 'mensualidad': 'paga ${:,.0f}',
             'situacion_laboral': '{}', 'mensualidades_atrasadas': '{} mensualidades atrasadas', 'anio_credito': 'crédito de {}',
             'tipo_credito': '{}', 'saldo': 'debe ${:,.0f}'}
    xs = ['va al corriente' if k == 'mensualidades_atrasadas' and c[k] == 0 else from_[k].format(c[k]).replace('Sin empleo formal', 'sin empleo formal')
          .replace('Con empleo formal', 'con empleo formal') for k in from_ if c.get(k) is not None]
    return ('; '.join(xs)) if xs else ''

def pedir_datos(c, texto, motivo):
    """Respuesta cordial cuando no hay datos suficientes para el diagnóstico."""
    t = _norm(texto or ''); inicio = '¡Hola! Con gusto le ayudo. ' if re.search(_SALUDO, t) else ''
    if motivo == 'sin_datos' and not inicio:
        inicio = 'Gracias por escribirme. En su mensaje no encontré datos de su crédito, y los necesito para darle un diagnóstico. '
    tengo = _ya_tengo(c); f = faltantes(c)
    txt = inicio + (f'Hasta ahora sé esto: {tengo}. ' if tengo else '')
    n = len(datos_diag(c)); minimo = max(MIN_DATOS - n, 1)
    txt += (f'Para orientarle, **cuénteme {"al menos " + str(minimo) + " dato" + ("s" if minimo > 1 else "") + " más" if n else "por favor"}**: '
            + _lista(f[:5]) + '.\n\n' + EJEMPLO + '\n\n_No me diga su nombre, CURP ni número de crédito: no los necesito._')
    return txt, {'estado': motivo, 'faltan': f, 'saludo': bool(re.search(_SALUDO, t))}


# ---------------------------------------------------------------- 1. Extracción adicional (institución y saldo)
def _norm(t):
    t = unicodedata.normalize('NFKD', t.lower()); return re.sub(r'\s+', ' ', ''.join(c for c in t if not unicodedata.combining(c)))

def _monto(v, mil):
    v = float(re.sub(r'[,.](?=\d{3}\b)', '', v)) if re.search(r'[,.]\d{3}\b', v) else float(v.replace(',', '.'))
    return v * (1000 if mil == 'mil' else 1_000_000 if mil and mil.startswith('millon') else 1)

def extraer(texto):
    """Campos del v2 + institución + saldo (deuda total). No cambia el extractor del v2: solo agrega dos campos."""
    r = extraer_v2(texto); t = _norm(texto)
    if re.search(r'fovissste|issste', t): r['institucion'] = 'Fovissste'
    elif re.search(r'\binvi\b|instituto de vivienda', t): r['institucion'] = 'INVI'
    elif re.search(r'infonavit|cofinavit|infonatel', t): r['institucion'] = 'Infonavit'
    elif re.search(r'\bbanco\b|bancari|hipoteca con (?:el )?(?:banco|bbva|banorte|santander|hsbc|scotiabank)', t): r['institucion'] = 'Otro'
    MON = r'\$?\s*(\d{1,3}(?:[,.]\d{3})+|\d+(?:[.,]\d+)?)\s*(millon(?:es)?|mil)?'
    for m in re.finditer(r'(?:debo|adeudo|saldo|me falta(?:n)? (?:por )?pagar|todavia debo|aun debo|deuda)\D{0,25}?' + MON, t):
        sig = t[m.end():m.end() + 25]
        if re.match(r'\s*(?:mensualidad|pagos?\b|mes(?:es)?\b|letras?|abonos?)', sig): continue   # «debo 2 mensualidades»
        v = _monto(m.group(1), m.group(2))
        if 20_000 <= v <= 10_000_000: r['saldo'] = round(v); break
    return r


# ---------------------------------------------------------------- 2. Reglas (las mismas de P3 / E029)
def _anualidad(saldo, r, n):
    return saldo * r / (1 - (1 + r) ** -n) if r > 0 else saldo / n

def reglas(c):
    """Devuelve los apoyos que corresponden, con su origen ('hoy' o 'propuesta') y las cifras que se pueden calcular."""
    ing = c.get('ingreso_mensual'); edad = c.get('edad'); anio = c.get('anio_credito'); atr = c.get('mensualidades_atrasadas')
    sin = str(c.get('situacion_laboral', '')).startswith('Sin empleo'); vsm = str(c.get('tipo_credito', '')).startswith('En veces')
    motivos = []
    if ing and ing <= LIM_BAJO_INGRESO: motivos.append(f'gana hasta 2.6 UMA (${LIM_BAJO_INGRESO:,.0f} al mes)')
    if edad and edad >= 60: motivos.append('tiene 60 años o más')
    if sin: motivos.append('no tiene empleo formal')
    vulnerable = bool(motivos)
    universo_si = anio is None or anio <= 2021        # A3 y Solución Integral: créditos otorgados antes del 21-may-2021
    out = dict(vulnerable=vulnerable, motivos=motivos, universo_si=universo_si, opciones=[], cifras={}, falta_saldo=False)
    O = out['opciones']
    # --- Lo que EXISTE HOY
    if sin:
        O.append(('hoy', 'Prórroga por pérdida de empleo',
                  'Mientras no tenga empleo formal, puede pedir que **no se le cobre** hasta 12 meses por cada vez que lo pierda (24 en total), '
                  'sin intereses ordinarios (Ley del Infonavit, art. 41). Pregunte también por el **Fondo de Protección de Pagos**.'))
    if vsm:
        O.append(('hoy', 'Pasar su crédito de salarios mínimos a pesos',
                  'Con *Responsabilidad Compartida* su deuda deja de crecer con el salario mínimo y la mensualidad se vuelve predecible.'))
    if universo_si:
        O.append(('hoy', 'Solución Integral',
                  'Si ya pagó **2.7 veces o más** lo que le prestaron, su crédito puede darse por liquidado. Si no, y tiene 0 o 1 atraso, '
                  'aplica una reestructura automática; con 2 o más atrasos, se atiende por cobranza social.'))
    # --- PROPUESTA del proyecto (A3, Producto 3)
    if universo_si and ing:
        r_anual = float(np.interp(ing / UMA_M_2026, TABLA_UMA, TABLA_TASA)); tope = TOPE_VULNERABLE if vulnerable else TOPE
        n = max(PLAZO_MAX_MESES - ((ANIO - anio) * 12 if anio else 0), 12)
        out['cifras'].update(tasa=r_anual, tope=tope, plazo_meses=n, pago_max=tope * ing)
        O.append(('propuesta', 'Reestructura según su ingreso',
                  f'Tasa de {r_anual:.2f}% según su ingreso, plazo hasta 30 años y una mensualidad que **no pase de {tope:.0%} de su ingreso** '
                  + (f'(con su último sueldo, unos **${tope * ing:,.0f}** al mes; mientras no tenga empleo formal, aplica la prórroga), '
                     if sin else f'(hoy serían unos **${tope * ing:,.0f}** al mes), ') + 'recalculada cada año. '
                  + ('Aplicaría aunque ya tenga 3 o más atrasos: en lugar de mandarlo a cobranza, se reestructura.' if atr and atr >= 3 else '')))
        if vulnerable:
            saldo = c.get('saldo')
            r = r_anual / 100 / 12; gm = (1 + G_SALARIAL) ** (1 / 12) - 1
            ing_ref = ing * (1 + G_SALARIAL) * (ING_SIN_EMPLEO if sin else 1)
            cap = TOPE_VULNERABLE * ing_ref * (1 - ((1 + gm) / (1 + r)) ** n) / (r - gm)   # valor presente de lo que puede pagar
            out['cifras']['capacidad'] = cap
            if saldo:
                quita = max(0.0, saldo - cap); out['cifras'].update(saldo=saldo, quita=quita)
                if quita > 0:
                    O.append(('propuesta', 'Condonación parcial',
                              f'Con el tope de 20% puede pagar, en el plazo que le queda, unos **${cap:,.0f}**. Como debe **${saldo:,.0f}**, '
                              f'se le **condonarían unos ${quita:,.0f}** ({quita / saldo:.0%} de su deuda) y el resto lo paga con el tope.'))
                else:
                    O.append(('propuesta', 'Sin condonación',
                              f'Con el tope de 20% le alcanza para pagar lo que debe (${saldo:,.0f}) en el plazo, así que no se condona nada: '
                              'su apoyo es la mensualidad más baja.'))
            else:
                out['falta_saldo'] = True
                O.append(('propuesta', 'Posible condonación parcial',
                          f'Por su situación ({", ".join(motivos)}) podría calificar. Se condona solo lo que no alcance a pagar con el 20% de su ingreso: '
                          f'unos **${cap:,.0f}** en el plazo. Si debe más que eso, se perdona la diferencia.'))
        if sin:
            O.append(('propuesta', 'Prórroga automática',
                      'La prórroga se aplicaría sin que tenga que pedirla cada vez que pierda el empleo formal.'))
    return out


ETQ = {'hoy': '✅ Existe hoy', 'propuesta': '💡 Propuesta del proyecto'}

# ---------------------------------------------------------------- 2b. Perfil que se necesita para cada apoyo
def _sin(c): return str(c.get('situacion_laboral', '')).startswith('Sin empleo') if c.get('situacion_laboral') else None
def _antes_2021(c): return None if c.get('anio_credito') is None else c['anio_credito'] <= 2021
def _vulnerable(c):
    v = [c['ingreso_mensual'] <= LIM_BAJO_INGRESO if c.get('ingreso_mensual') else None,
         c['edad'] >= 60 if c.get('edad') else None, _sin(c)]
    return True if any(x is True for x in v) else (None if any(x is None for x in v) else False)
def _condonable(c):
    R = reglas(c); q = R['cifras'].get('quita')
    return None if q is None else q > 0

V_TXT = f'ser vulnerable: ganar hasta 2.6 UMA (${LIM_BAJO_INGRESO:,.0f} al mes), tener 60 años o más, o no tener empleo formal'
PERFILES = {   # apoyo: (origen, palabras con que la gente lo pide, [(requisito, cómo se verifica con sus datos)])
 'Prórroga por pérdida de empleo': ('hoy', r'prorroga|no pagar mientras|sin empleo.*pag', [
     ('crédito del Infonavit', lambda c: c.get('institucion') == 'Infonavit' if c.get('institucion') else None),
     ('haber perdido el empleo formal (que ya no le descuenten por nómina)', _sin)]),
 'Pasar su crédito de salarios mínimos a pesos': ('hoy', r'pasar(?:lo)? a pesos|convertir|responsabilidad compartida|salarios? minimos? a pesos', [
     ('crédito en veces salario mínimo (VSM)', lambda c: str(c['tipo_credito']).startswith('En veces') if c.get('tipo_credito') else None)]),
 'Solución Integral (liquidación)': ('hoy', r'liquid|solucion integral|ya pague|termine de pagar', [
     ('crédito otorgado antes de mayo de 2021', _antes_2021),
     ('haber pagado 2.7 veces o más lo que le prestaron (consúltelo en Mi Cuenta Infonavit)', lambda c: None)]),
 'Solución Integral (reestructura automática)': ('hoy', r'solucion integral|reestructura automatica', [
     ('crédito otorgado antes de mayo de 2021', _antes_2021),
     ('estar al corriente o con 1 atraso como máximo', lambda c: None if c.get('mensualidades_atrasadas') is None else c['mensualidades_atrasadas'] <= 1)]),
 'Reestructura según su ingreso': ('propuesta', r'reestructur|bajar (?:la|mi) mensualidad|pagar menos', [
     ('crédito otorgado antes de mayo de 2021 (incluso con 3 o más atrasos)', _antes_2021),
     ('decir cuánto gana', lambda c: bool(c.get('ingreso_mensual')) or None)]),
 'Tope de 20% del ingreso': ('propuesta', r'tope|20 ?%|veinte por ciento', [
     ('crédito otorgado antes de mayo de 2021', _antes_2021), (V_TXT, _vulnerable)]),
 'Condonación parcial': ('propuesta', r'condon|perdon|quita|descuento (?:al|en el|de) saldo', [
     ('crédito otorgado antes de mayo de 2021', _antes_2021), (V_TXT, _vulnerable),
     ('deber más de lo que alcanza a pagar con el 20% de su ingreso en el plazo que le queda (dígame cuánto gana y cuánto debe)', _condonable)]),
}
MARCA = {True: '✔️', False: '✖️', None: '❔'}

def perfil(c, apoyo):
    """Lista de (requisito, cumple: True/False/None) para un apoyo."""
    return [(txt, f(c)) for txt, f in PERFILES[apoyo][2]]

def apoyo_preguntado(texto):
    t = _norm(texto or '')
    if not re.search(r'que necesito|requisito|como (?:le hago|califico|puedo|obtengo|consigo|pido)|quien puede|para (?:que|cuando) me|me (?:pueden|podrian) (?:dar|condonar|perdonar)|califico', t):
        return None
    for nombre, (_, pat, _) in PERFILES.items():
        if re.search(pat, t): return nombre
    return 'todos'

def tabla_perfiles(c, solo=None):
    """Markdown: qué perfil se necesita para cada apoyo y si la persona lo cumple con lo que ha dicho."""
    nombres = [solo] if solo and solo != 'todos' else list(PERFILES)
    lineas = []
    for n in nombres:
        req = perfil(c, n); org = PERFILES[n][0]
        lineas.append(f'- **{n}** ({ETQ[org]}): ' + '; '.join(f'{MARCA[ok]} {txt}' for txt, ok in req))
    return '\n'.join(lineas)

def lo_que_falta(c, obtenidos):
    """Para los apoyos que NO obtuvo: qué perfil necesitaría (solo los requisitos que no cumple)."""
    if _antes_2021(c) is False:
        return ('- La reestructura según el ingreso, el tope de 20%, la condonación parcial y Solución Integral son para **créditos otorgados antes de mayo de 2021**. '
                'Su crédito es posterior, así que lo que aplica es la prórroga si pierde el empleo.')
    out = []
    for n in PERFILES:
        base = n.split(' (')[0]
        if any(base.lower() in o.lower() or o.lower() in base.lower() for o in obtenidos): continue
        falta = [txt for txt, ok in perfil(c, n) if ok is False]
        if not falta: continue
        if n.startswith('Prórroga'): out.append(f'- **{n}:** solo aplica si llega a perder el empleo formal. Si pasa, llame de inmediato.')
        else: out.append(f'- **{n}:** requiere {"; ".join(falta)}.')
    return '\n'.join(out)


# ---------------------------------------------------------------- 3. Respuesta en 4 partes
PREG_INST = ('Para orientarle bien, primero dígame: **¿su crédito es del Infonavit, del Fovissste, del INVI o de un banco?**')

def responder(c, texto=None):
    """c: datos acumulados de la consulta. texto: último mensaje (para detectar crisis, saludos, «¿qué necesito para…?» o mensajes sin datos)."""
    s = senal(texto)
    if s == 'crisis':
        return (AYUDA_CRISIS + '\n\nCuando usted quiera, seguimos con lo de su crédito: **sí hay opciones**, incluso si ya debe varias mensualidades.'
                ), {'estado': 'crisis', 'senal': s}
    txt, info = _responder(c, texto)
    if s == 'verificar':
        txt = AYUDA_VERIFICAR + '\n\n' + txt; info = {**info, 'senal': s}
    return txt, info

def _responder(c, texto=None):
    inst = c.get('institucion')
    q = apoyo_preguntado(texto)
    nuevos = extraer(texto) if texto else {}
    n = len(datos_diag(c)); infonavit = inst in (None, 'Infonavit')
    if not q and texto and not nuevos:                       # el mensaje no trajo ningún dato
        if infonavit and n < MIN_DATOS: return pedir_datos(c, texto, 'sin_datos')
        if not infonavit:
            return ('Con gusto sigo ayudándole. Si quiere revisar **otro crédito u otra persona**, diga "nueva consulta".'), {'estado': 'seguimiento', 'faltan': []}
        f = faltantes(c)
        return ('Con gusto sigo ayudándole. ' + (f'Para afinar el diagnóstico, todavía me puede decir {_lista(f[:4])}. ' if f else '')
                + 'Si quiere revisar **otro crédito u otra persona**, diga "nueva consulta".'), {'estado': 'seguimiento', 'faltan': f}
    if not q and infonavit and n < MIN_DATOS:
        return pedir_datos(c, texto, 'faltan_datos')
    nota_inst = ''
    if not inst and not q:                                   # con 3+ datos se responde con reglas del Infonavit y se pide la institución
        nota_inst = ('_(Le respondo con las reglas del **Infonavit**, que es el caso más común. Si su crédito es del Fovissste, del INVI '
                     'o de un banco, dígamelo y ajusto la orientación.)_\n\n')
        c = {**c, 'institucion': 'Infonavit'}; inst = 'Infonavit'
    if q and inst in (None, 'Infonavit'):
        nota = '' if inst else '_(Le respondo con las reglas del Infonavit; si su crédito es de otra institución, dígamelo.)_\n\n'
        titulo = 'cada apoyo' if q == 'todos' else q.lower()
        txt = (nota + f'**Perfil que se necesita para {titulo}** (✔️ ya lo cumple con lo que me dijo · ✖️ no lo cumple · ❔ me falta el dato):\n'
               + tabla_perfiles(c, q) + '\n\n' + ('Si me cuenta los datos que faltan (❔), le digo si califica.\n\n' if '❔' in tabla_perfiles(c, q) else '')
               + '**Qué hacer hoy:** ' + CONTACTO['Infonavit'][0] + '\n\n' + FRAUDE + '\n\n' + NO_DECISION)
        return txt, {'estado': 'perfil', 'apoyo': q, 'requisitos': {n: perfil(c, n) for n in ([q] if q != 'todos' else PERFILES)}}
    if not inst:
        return PREG_INST, {'estado': 'falta_institucion'}
    if inst == 'Otro':
        return ('Esta herramienta es para créditos del **Infonavit**, el **Fovissste** y el **INVI**, que son los indexados a salarios mínimos o UMA. '
                'Si su crédito es con un banco, acuda a su banco o, si tiene una queja, a la **Condusef**.\n\n' + NO_DECISION), {'estado': 'no_aplica'}
    if inst in ('Fovissste', 'INVI'):
        txt = [f'**Su situación.** Para créditos del {inst} todavía no tengo un modelo que estime su riesgo en esta versión'
               + ('.' if inst == 'Fovissste' else '; no hay datos públicos suficientes para construirlo.'),
               '**Lo que le corresponde revisar:**\n- ' + ('Si su crédito está en UMA o salarios mínimos, pregunte si puede **pasarlo a pesos** y si califica a la '
               '**reestructura o condonación** de créditos impagables.' if inst == 'Fovissste' else
               'Pregunte por los apoyos para acreditados con dificultades de pago y por la **reestructura de su crédito**.')
               + ('\n- Si no tiene empleo formal o gana poco, dígalo: esos son los casos que se atienden primero.'),
               '**Qué hacer hoy:** ' + CONTACTO[inst][0] + ' Lleve una identificación oficial y su número de crédito (no me los dé a mí).',
               FRAUDE, NO_DECISION]
        return '\n\n'.join(txt), {'estado': 'orientacion', 'institucion': inst}

    # ---- Infonavit
    err, _ = V2.validar(c)
    if err:
        return V2.responder(c)                                   # mismo manejo de errores que el v2
    atr = c.get('mensualidades_atrasadas', 0) or 0
    criticos = [k for k in V2.CRITICOS if not c.get(k)]
    R = reglas(c); info = {'estado': 'prescriptivo', 'institucion': inst, **R}
    # 1. Situación
    if atr < 3 and len(criticos) >= 2:                        # pocos datos para el modelo de riesgo: se dan las opciones con lo que hay
        sit = (f'**Su situación.** Con lo que me dijo todavía no puedo calcular su riesgo (me falta saber {_lista(criticos)}), '
               '**pero sí puedo decirle qué opciones revisar con sus datos.**')
        detalle = None; info['v2'] = {'estado': 'faltan_datos'}
    elif atr >= 3:
        sit = (f'**Su situación.** Con {atr} mensualidades atrasadas su crédito ya está en **cartera vencida**. El modelo no calcula una probabilidad '
               'en ese caso (estima el riesgo de llegar a ese punto), pero **sí hay opciones** para usted.')
        detalle = None
    else:
        resp_v2, e = V2.responder(c)
        info['v2'] = e
        if e.get('estado') == 'estimado':
            p = e['prob']; cifra = 'menos de 1' if p < 0.01 else 'casi todas' if p > 0.99 else f'alrededor de {p * 100:.0f}'
            sit = (f'**Su situación.** Su riesgo es **{NIVEL[e["nivel"]]}**: de cada 100 personas con una situación como la suya, {cifra} '
                   f'llegarían a deber 3 mensualidades en el próximo año. Confianza de la estimación: {e["confianza"]}.')
            info.update(prob=p, nivel=e['nivel'], contrafactuales=e['contrafactuales'])
        elif e.get('estado') == 'no_confiable':
            anio = c.get('anio_credito')
            sit = (f'**Su situación.** No puedo calcular su riesgo con confianza: su crédito es de {anio} y el modelo solo conoce créditos '
                   'otorgados de 2017 a 2025, con otras reglas. **Aun así, las opciones de abajo sí aplican a su caso.**')
        else:
            sit = ('**Su situación.** ' + resp_v2.split('\n\n')[0].replace('**', '') +
                   ' Aun así, las opciones de abajo sí aplican a su caso.')
        detalle = resp_v2
    # 2. Lo que le corresponde
    ops = '\n'.join(f'- **{titulo}** ({ETQ[orig]}). {texto}' for orig, titulo, texto in R['opciones'])
    corr = '**Lo que le corresponde:**\n' + (ops or '- Con su situación actual no se identifica un apoyo especial: mantenga sus pagos al corriente.')
    if R['falta_saldo']:
        corr += '\n\n👉 **Si me dice cuánto debe aproximadamente** (por ejemplo, "debo 600 mil"), le digo si calificaría a condonación y cuánto.'
    falta = lo_que_falta(c, [t for _, t, _ in R['opciones'] if not t.startswith('Sin ')])
    if falta:
        corr += '\n\n**¿Quiere otro apoyo? Este es el perfil que necesitaría:**\n' + falta
    # 3. Qué hacer hoy
    hoy = ('**Qué hacer hoy:** ' + CONTACTO['Infonavit'][0] + ' Pida específicamente: '
           + ', '.join(t for o, t, _ in R['opciones'] if o == 'hoy').lower() + '. Lleve identificación oficial y su número de crédito (no me los dé a mí).'
           if any(o == 'hoy' for o, _, _ in R['opciones']) else '**Qué hacer hoy:** ' + CONTACTO['Infonavit'][0])
    f = faltantes({**c, 'institucion': None if nota_inst else inst})
    info['faltan'] = f
    mas = (f'🔎 **Diagnóstico preliminar con {len(datos_diag(c))} de {len(DIAG)} datos.** Para un análisis más acertado, dígame también '
           f'{_lista(f[:4])}.') if f else ''
    txt = [nota_inst + sit, corr] + ([mas] if mas else []) + [hoy, FRAUDE, NO_DECISION,
           '_¿Quiere revisar otro crédito u otra persona? Diga "nueva consulta"._']
    return '\n\n'.join(txt), {**info, 'detalle_v2': detalle}


PIDE_VOZ = {**PIDE, 'institucion': 'si su crédito es del Infonavit, del Fovissste, del INVI o de un banco',
            'situacion_laboral': 'si hoy tiene empleo formal'}

def _lista_voz(ks):
    xs = [PIDE_VOZ[k] for k in ks]
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' y ' + xs[-1]

def resumen_hablado(info):
    """Versión corta para escuchar. Si el diagnóstico es preliminar, al final pide los datos que faltan (máximo 3, los más importantes)."""
    est = info.get('estado')
    if est == 'crisis':
        return ('Lo que me cuenta es importante y no tiene que pasarlo solo. Llame ahora a la Línea de la Vida: ocho cero cero, nueve uno uno, '
                'dos cero cero cero. Es gratuita y atiende las veinticuatro horas. Si está en peligro inmediato, llame al nueve uno uno. '
                'Cuando quiera, seguimos con lo de su crédito: sí hay opciones.')
    pre = ('Noto que está pasando por un momento muy pesado. Si piensa en hacerse daño, la Línea de la Vida, ocho cero cero, nueve uno uno, '
           'dos cero cero cero, atiende gratis las veinticuatro horas. ') if info.get('senal') == 'verificar' else ''
    base = _resumen_hablado(info)
    if est in ('sin_datos', 'faltan_datos'):
        f = info.get('faltan', [])
        base = (('Hola, con gusto le ayudo. ' if info.get('saludo') else
                 'Gracias por escribirme. No encontré datos de su crédito en su mensaje. ' if est == 'sin_datos' else 'Gracias. ')
                + f'Para darle un diagnóstico, dígame por favor {_lista_voz(f[:4])}.')
    elif est == 'seguimiento':
        f = info.get('faltan', [])
        base = 'Con gusto sigo ayudándole. ' + (f'Para afinar el diagnóstico, dígame {_lista_voz(f[:3])}. ' if f else '') + \
               'Si quiere revisar otro crédito, diga nueva consulta.'
    elif est == 'prescriptivo' and info.get('faltan'):
        base = (base or '') + f' Para darle un análisis más acertado, dígame también {_lista_voz(info["faltan"][:3])}.'
    return (pre + base) if base else None

def _resumen_hablado(info):
    est = info.get('estado')
    if est in ('falta_institucion',):
        return '¿Su crédito es del Infonavit, del Fovissste, del INVI o de un banco?'
    if est == 'orientacion':
        inst = info['institucion']
        return (f'Para créditos del {inst} todavía no puedo calcular su riesgo, pero puede pedir orientación. Llame {CONTACTO[inst][1]}. '
                'Los trámites son gratuitos: no le pague a ningún gestor.')
    if est == 'no_aplica':
        return 'Esta herramienta es para créditos del Infonavit, el Fovissste y el INVI. Si su crédito es con un banco, acuda a su banco o a la Condusef.'
    if est == 'perfil':
        partes = []
        for n, req in info['requisitos'].items():
            no = [t for t, ok in req if ok is False]; dud = [t for t, ok in req if ok is None]
            partes.append(f'Para {n.lower()} necesita: ' + '; '.join(t for t, _ in req) + '.'
                          + (' Con lo que me dijo, no cumple: ' + '; '.join(no) + '.' if no else ' Por lo que me dijo, sí lo cumple.' if not dud else ''))
        return re.sub(r'\$([\d,]+)', r'\1 pesos', ' '.join(partes[:3])) + f' Llame {CONTACTO["Infonavit"][1]}.'
    if est != 'prescriptivo':
        return None
    partes = []
    if info.get('prob') is not None:
        p = info['prob']; cifra = 'menos de una' if p < 0.01 else 'casi todas' if p > 0.99 else f'alrededor de {p * 100:.0f}'
        partes.append(f'Su riesgo es {NIVEL[info["nivel"]]}. De cada cien personas como usted, {cifra} se atrasarían tres mensualidades el próximo año.')
    elif info.get('v2') is None:
        partes.append('Su crédito ya está en cartera vencida, pero sí hay opciones para usted.')
    else:
        partes.append('Con sus datos no puedo calcular su riesgo con confianza, pero sí hay opciones para usted.')
    hoy = [t for o, t, _ in info['opciones'] if o == 'hoy']
    prop = [t for o, t, _ in info['opciones'] if o == 'propuesta']
    if hoy: partes.append('Hoy puede pedir: ' + (', '.join(hoy[:-1]) + ' y ' + hoy[-1] if len(hoy) > 1 else hoy[0]).lower() + '.')
    if 'quita' in info['cifras'] and info['cifras']['quita'] > 0:
        partes.append(f'Con nuestra propuesta, se le condonarían unos {info["cifras"]["quita"]:,.0f} pesos.')
    elif prop and 'pago_max' in info['cifras']:
        partes.append(f'Con nuestra propuesta, su mensualidad no pasaría de {info["cifras"]["pago_max"]:,.0f} pesos.')
    partes.append(f'Llame {CONTACTO["Infonavit"][1]}. Los trámites son gratuitos: no le pague a ningún gestor. '
                  'Esto es una orientación, no una decisión.')
    return ' '.join(partes)
