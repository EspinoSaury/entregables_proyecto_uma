# Cómputo Cognitivo — PLN del chatbot
# Función concreta: EXTRAER de un texto libre en español las variables que necesita el modelo
# (edad, año del crédito, ingreso, mensualidad, situación laboral, meses sin empleo, atrasos, tipo de crédito, producto).
# Técnica: normalización + reglas léxicas y expresiones regulares por campo (enfoque clásico tipo NLTK; Bird et al., 2009).
import re, unicodedata

NUM_PAL = {'un': 1, 'una': 1, 'uno': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8,
           'nueve': 9, 'diez': 10, 'once': 11, 'doce': 12, 'trece': 13, 'catorce': 14, 'quince': 15, 'dieciseis': 16,
           'dieciocho': 18, 'veinte': 20, 'veinticuatro': 24, 'treinta': 30, 'cuarenta': 40, 'cincuenta': 50, 'sesenta': 60,
           'medio': 0.5}
NUMW = r'(\d+(?:[.,]\d+)?|' + '|'.join(sorted(NUM_PAL, key=len, reverse=True)) + r')'

def normaliza(t):
    t = unicodedata.normalize('NFKD', t.lower()); t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', t)

def a_num(s):
    s = s.strip()
    if s in NUM_PAL: return NUM_PAL[s]
    return float(s.replace(',', '')) if re.fullmatch(r'\d{1,3}(,\d{3})+(\.\d+)?', s) else float(s.replace(',', '.'))

MONTO = r'\$?\s*(\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?)\s*(mil|k)?(?:\s*pesos)?'
def monto(m):
    v = m.group(1); mil = m.group(2)
    v = float(re.sub(r'[,.](?=\d{3}\b)', '', v)) if re.search(r'[,.]\d{3}\b', v) else float(v)
    return v * 1000 if mil else v

def extraer(texto, anio_actual=2026):
    t = normaliza(texto); r = {}
    # edad
    m = re.search(r'(?:tengo|edad de|de edad|soy de)\s*' + NUMW + r'\s*anos', t) or re.search(r'\b(\d{2})\s*anos(?: de edad)?\b(?!\s*(?:de credito|pagando|de pagar|con el credito|con mi credito))', t)
    if m:
        v = a_num(m.group(1))
        if 18 <= v <= 90 and not re.search(r'hace\s*' + re.escape(m.group(1)) + r'\s*anos', t): r['edad'] = int(v)
    # año del crédito
    m = re.search(r'(?:credito|hipoteca|me lo dieron|lo saque|me dieron|lo tengo|desde|en el|en|del)\D{0,25}?\b(20[0-2]\d|19[89]\d)\b', t)
    if m and re.search(r'credito|hipoteca|infonavit|cofinavit|casa|vivienda|depa|pago|mensualidad', t): r['anio_credito'] = int(m.group(1))
    else:
        m = re.search(r'(?:credito|hipoteca|casa)[^.]{0,30}?hace\s*' + NUMW + r'\s*anos|hace\s*' + NUMW + r'\s*anos[^.]{0,30}?(?:credito|hipoteca|casa)', t)
        if m: r['anio_credito'] = int(anio_actual - a_num(m.group(1) or m.group(2)))
    # ingreso mensual (se revisan todas las menciones y se toma la primera válida)
    for m in re.finditer(r'(gano|ganaba|sueldo|salario|ingreso|ingresos|cobro|me pagan|percibo|pension)(?!\s*minimo)\D{0,25}?' + MONTO, t):
        if re.search(r'(?:mensualidad|pago|descuent|cuota|letra|abono)', t[m.start(1) + len(m.group(1)):m.start(2)]): continue
        v = monto(type('M', (), {'group': lambda self, k, m=m: m.group(k + 1)})())
        resto = t[m.end():m.end() + 20]
        if re.match(r'\s*(?:a la|por)\s*(?:quincena|catorcena)', resto): v *= 2
        if re.match(r'\s*(?:a la|por)\s*semana', resto): v *= 4.33
        if 1000 <= v <= 500000: r['ingreso_mensual'] = round(v, 2); break
    # mensualidad (todas las menciones; se descartan años, conteos y el propio ingreso)
    for m in re.finditer(r'(mensualidad|pago|pagamos|me descuentan|descuento|abono|cuota|letra)\D{0,30}?' + MONTO, t):
        if re.search(r'(?:gano|sueldo|salario|ingreso|me pagan|pension)', t[m.start(1) + len(m.group(1)):m.start(2)]): continue
        v = monto(type('M', (), {'group': lambda self, k, m=m: m.group(k + 1)})())
        es_anio = v.is_integer() and 1980 <= v <= 2030 and re.search(r'(?:del|de|en|desde)\s*' + str(int(v)), t)
        if 300 <= v <= 100000 and v != r.get('ingreso_mensual') and not es_anio: r['mensualidad'] = round(v, 2); break
    # situación laboral
    sin = r'(me despidieron|me corrieron|perdi (?:mi|el) (?:empleo|trabajo|chamba)|sin (?:empleo|trabajo|chamba)|desemplead|no tengo (?:empleo|trabajo|chamba)|me quede sin|cerro la empresa|ya no cotizo|deje de cotizar|trabajo por mi cuenta|trabajo informal|informal|me liquidaron|renuncie|estoy parad)'
    con = r'(trabajo en|tengo (?:empleo|trabajo|chamba)|sigo trabajando|me descuentan (?:por|de|en) (?:la )?nomina|descuento por nomina|cotizo|empleo formal|estoy empleado|trabajo de )'
    if re.search(r'prorroga', t): r['situacion_laboral'] = 'Sin empleo formal (en prórroga)'
    elif re.search(sin, t): r['situacion_laboral'] = 'Sin empleo formal'
    elif re.search(con, t): r['situacion_laboral'] = 'Con empleo formal'
    # meses sin empleo
    if r.get('situacion_laboral') == 'Sin empleo formal':
        m = re.search(r'(?:hace|desde hace|llevo|ya llevo|ya son)\s*' + NUMW + r'\s*(mes(?:es)?|anos?|semanas?)', t)
        if m:
            v = a_num(m.group(1)); u = m.group(2)
            r['meses_sin_empleo'] = int(round(v * 12 if u.startswith('ano') else v / 4.33 if u.startswith('semana') else v))
    # mensualidades atrasadas
    if re.search(r'al corriente|al dia|no debo|no me he atrasado|nunca me he atrasado|pago puntual', t): r['mensualidades_atrasadas'] = 0
    m = re.search(r'(?:debo|atrasad[oa]s?|me atrase|no he pagado|no pague|tengo|llevo|adeudo)\D{0,12}?' + NUMW + r'\s*(?:mensualidad(?:es)?|pagos?|mes(?:es)?|letras?|abonos?)(?!\s*sin (?:empleo|trabajo|chamba))(?!\s*de (?:edad|credito))', t)
    if m and not re.search(r'(?:hace|llevo|tengo)\s*' + re.escape(m.group(1)) + r'\s*meses\s*sin', t):
        v = int(a_num(m.group(1)))
        if v <= 24: r['mensualidades_atrasadas'] = v
    # tipo de crédito
    if re.search(r'salarios? minimos?|veces (?:el )?salario|\bvsm\b|\bvsmm?\b|en salarios', t): r['tipo_credito'] = 'En veces salario mínimo (VSM)'
    elif re.search(r'(?:sube|aumenta|crece)\w* (?:cada|todos los|cada ano|anualmente)|creciente|cada ano (?:sube|me sube|aumenta)', t): r['tipo_credito'] = 'En pesos, mensualidad creciente'
    elif re.search(r'pago fijo|pago es fijo|tasa fija|mensualidad fija|mensualidad es fija|no (?:me )?sube|siempre pago lo mismo|en pesos fijo', t): r['tipo_credito'] = 'En pesos, pago fijo'
    # producto
    if re.search(r'cofinavit', t): r['producto'] = 'Cofinavit'
    elif re.search(r'infonavit total', t): r['producto'] = 'Infonavit Total'
    elif re.search(r'tradicional', t): r['producto'] = 'Tradicional'
    return r

CAMPOS = ['edad', 'anio_credito', 'ingreso_mensual', 'mensualidad', 'situacion_laboral', 'meses_sin_empleo',
          'mensualidades_atrasadas', 'tipo_credito', 'producto']
