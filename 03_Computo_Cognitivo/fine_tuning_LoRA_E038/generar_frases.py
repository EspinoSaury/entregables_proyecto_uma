# E038 — Generador de frases para el fine-tuning (LoRA) del extractor del chatbot.
# Cada frase sale de un perfil REAL de la base v5 (edad, ingreso, mensualidad, empleo, atrasos, año, tipo, saldo) y se redacta
# en español de México: formal, coloquial y con slang (lana, lucas, chamba, me corrieron...), con o sin errores de transcripción
# de voz, y con expresiones fuertes que NO son una emergencia ("me cargó el payaso") frente a las que sí piden atención.
# NO se usa voseo: solo tú / usted.
#
# Generalización: cada campo tiene variantes de redacción; ~25% de ellas se RESERVAN para la prueba sintética (nunca se ven al entrenar).
# Uso: python generar_frases.py --n_train 3000 --n_val 300 --n_test 500 --seed 38
import argparse, json, hashlib, random, re, unicodedata
from pathlib import Path
import pandas as pd
from num2words import num2words

AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
ap = argparse.ArgumentParser(); ap.add_argument('--n_train', type=int, default=3000); ap.add_argument('--n_val', type=int, default=300)
ap.add_argument('--n_test', type=int, default=500); ap.add_argument('--seed', type=int, default=38); a = ap.parse_args()

CAMPOS = ['institucion', 'edad', 'ingreso_mensual', 'mensualidad', 'situacion_laboral', 'meses_sin_empleo', 'mensualidades_atrasadas',
          'anio_credito', 'tipo_credito', 'saldo', 'senal']
TIPOS = {'VSM': 'En veces salario mínimo (VSM)', 'CRE': 'En pesos, mensualidad creciente', 'FIJ': 'En pesos, pago fijo'}

# ------------------------------------------------------------------ números como los dice la gente
def palabras(n): return num2words(int(n), lang='es')
def dinero(v, rng, slang=True):
    """Monto en pesos → texto. Devuelve (texto, valor_que_debe_extraerse)."""
    v = int(v); opciones = []
    if v % 1000 == 0 and v < 1_000_000:
        m = v // 1000
        opciones += [f'{m} mil', f'{m} mil pesos', f'{m},000', f'{m}000', f'{palabras(m)} mil pesos', f'{m} mil varos' if slang else f'{m} mil']
        if slang: opciones += [f'{m} lucas', f'{palabras(m)} lucas', f'como {m} mil']
    elif v < 1_000_000:
        opciones += [f'{v:,}', f'{v}', f'${v:,}', f'{v:,} pesos', f'{palabras(v)} pesos', f'{v:,}'.replace(',', '.')]
    else:
        mm = v / 1e6
        opciones += [f'{mm:g} millones', f'{v:,}', f'{mm:g} millones de pesos'] + (['un millón y medio'] if v == 1_500_000 else []) + (['un millón'] if v == 1_000_000 else [])
    return rng.choice(opciones)

# ------------------------------------------------------------------ redacción por campo: listas de (plantilla) ; {x} = valor
V = {
 'inst_Infonavit': ['soy del Infonavit', 'mi crédito es del Infonavit', 'tengo un crédito Infonavit', 'saqué mi casa con el Infonavit',
                    'es un crédito del Infonavit', 'pues es del Infonavit', 'mi casa es de Infonavit', 'tengo crédito con el Infona',
                    'me dieron crédito en el Infonavit', 'mi hipoteca es con Infonavit', 'es un Cofinavit', 'traigo un crédito del Infonavit'],
 'inst_Fovissste': ['mi crédito es del Fovissste', 'soy del Fovissste', 'tengo crédito Fovissste porque trabajo para el gobierno',
                    'lo saqué por el ISSSTE, con el Fovissste', 'es del Fovi'],
 'inst_INVI': ['tengo un crédito del INVI', 'mi vivienda es del INVI', 'es un crédito del Instituto de Vivienda de la CDMX', 'me lo dio el INVI'],
 'inst_Otro': ['mi hipoteca es con el banco', 'tengo el crédito con Banorte', 'es un crédito bancario', 'lo saqué con BBVA, con el banco'],
 'edad': ['tengo {x} años', '{x} años de edad', 'ya tengo mis {x} años', 'ando en los {x}', 'soy una persona de {x} años', 'tengo {xp} años',
          'cumplí {x} años', 'con mis {x} años encima'],
 'ing_con': ['gano {x}', 'me pagan {x} al mes', 'mi sueldo es de {x}', 'saco {x} al mes', 'me llegan {x} mensuales', 'gano alrededor de {x}',
             'me caen {x} al mes', 'de sueldo traigo {x}', 'mi ingreso es de {x}', 'cobro {x} al mes'],
 'ing_quincena': ['me pagan {q} a la quincena', 'gano {q} por quincena', 'saco {q} cada quincena'],
 'ing_sin': ['ganaba {x}', 'antes ganaba {x}', 'me pagaban {x}', 'mi último sueldo era de {x}', 'cuando trabajaba sacaba {x}',
             'ahorita saco como {x} haciendo talachas', 'de pensión recibo {x}', 'recibo {x} al mes'],
 'mens': ['pago {x}', 'pago {x} de mensualidad', 'mi mensualidad es de {x}', 'la mensualidad es de {x}', 'me descuentan {x}',
          'me cobran {x} al mes', 'abono {x} cada mes', 'la letra es de {x}', 'pago una mensualidad de {x}', 'son {x} al mes del crédito'],
 'con': ['sigo trabajando', 'me descuentan por nómina', 'tengo chamba formal', 'sigo en la chamba', 'tengo trabajo con prestaciones',
         'estoy trabajando en una empresa', 'sigo chambeando y me descuentan del sueldo', 'tengo empleo formal', 'tengo jale de planta',
         'estoy dado de alta en el seguro', 'sigo en la misma empresa'],
 'sin': ['me despidieron', 'me corrieron', 'me quedé sin chamba', 'me dieron las gracias en el trabajo', 'me liquidaron',
         'no tengo trabajo', 'cerraron la empresa donde trabajaba', 'estoy desempleado', 'me recortaron', 'ya no tengo empleo formal',
         'trabajo por mi cuenta', 'ahorita ando de independiente', 'ya estoy pensionado', 'ando sin jale', 'me quedé sin empleo'],
 'sin_meses': ['me despidieron hace {m} meses', 'me corrieron hace {m} meses', 'llevo {m} meses sin chamba', 'tengo {m} meses sin trabajo',
               'desde hace {m} meses no tengo empleo', 'me quedé sin trabajo hace {m} meses', 'ya van {m} meses que me liquidaron',
               'estoy sin empleo desde hace {m} meses', 'ando sin jale desde hace {m} meses', 'hace {m} meses que cerraron la empresa'],
 'atr0': ['voy al corriente', 'estoy al día', 'no debo mensualidades', 'estoy al corriente con mis pagos', 'no me he atrasado',
          'hasta ahorita voy al día', 'no traigo atrasos'],
 'atr': ['debo {k} mensualidades', 'traigo {k} pagos atrasados', 'me atrasé {k} meses', 'no he pagado en {k} meses', 'tengo {k} mensualidades vencidas',
         'ya llevo {k} meses sin pagar', 'debo {k} meses del crédito', 'se me juntaron {k} mensualidades'],
 'atr1': ['debo una mensualidad', 'me atrasé un mes', 'traigo un pago atrasado', 'no pagué el mes pasado', 'debo un mes'],
 'anio': ['mi crédito es del {y}', 'lo saqué en el {y}', 'me dieron el crédito en {y}', 'el crédito es de {y}', 'desde el {y} lo estoy pagando',
          'lo firmé en {y}', 'crédito del {y}', 'me lo autorizaron en el {yp}'],
 'tipo_VSM': ['está en salarios mínimos', 'es en veces salario mínimo', 'está en VSM', 'es de los de salarios mínimos que nomás crece',
              'el crédito va en salarios mínimos', 'está en veces salario mínimo y la deuda no baja'],
 'tipo_CRE': ['es en pesos y la mensualidad sube cada año', 'está en pesos pero cada año me suben el pago', 'en pesos con mensualidad creciente',
              'es en pesos y el pago va aumentando cada año'],
 'tipo_FIJ': ['es en pesos con pago fijo', 'pago siempre lo mismo, es en pesos', 'es a tasa fija en pesos', 'en pesos con mensualidad fija',
              'es de pago fijo'],
 'saldo': ['debo como {s}', 'todavía debo {s}', 'mi saldo es de {s}', 'me faltan {s} por pagar', 'aún debo {s}', 'la deuda es de {s}',
           'me quedan {s} de saldo', 'según el estado de cuenta debo {s}'],
}
SALUDO = ['', '', '', 'Hola, ', 'Buenas tardes, ', 'Oiga, ', 'Qué tal, ', 'Fíjese que ', 'La neta, ', 'Mire, ', 'Buen día. ', 'Disculpe, ']
CIERRE = ['', '', '', ' ¿Qué puedo hacer?', ' ¿Me pueden ayudar?', ' ¿Qué opciones tengo?', ' ¿Hay algún apoyo?', ' No sé qué hacer.',
          ' ¿Qué me recomiendan?', ' Ayúdenme porfa.']
# Señales: 'frustracion' = groserías o expresiones fuertes que NO son emergencia; 'verificar' = hipérbole ambigua sobre la muerte o el desánimo,
# se responde normal y se pregunta con cuidado; 'crisis' = mención explícita de hacerse daño: va primero la ayuda.
SENAL = {
 'ninguna': ['', 'me late saber mis opciones', 'quiero ver qué onda con mi crédito', 'neta quiero ponerme al corriente', 'está cañón la situación',
             'ando checando mis opciones', 'me urge una solución'],
 'frustracion': ['ya me tienen hasta la madre', 'me cargó el payaso', 'estoy hasta el gorro de este crédito', 'esta deuda me está matando',
                 'los intereses me tienen muerto', 'pinche crédito, nunca baja', 'ando bien amolado', 'ya valió todo', 'me quieren ver la cara',
                 'qué poca madre, la deuda sigue creciendo', 'estoy que me lleva la fregada', 'me trae de las greñas este crédito',
                 'me mataron con los intereses', 'ando bien jodido con la lana'],
 'verificar': ['me quiero morir con esta deuda', 'ya no puedo más', 'ya no aguanto más', 'a veces siento que no vale la pena nada',
               'estoy desesperado, ya no sé si quiero seguir', 'siento que me estoy hundiendo y no veo salida'],
 'crisis': ['he pensado en quitarme la vida por esta deuda', 'ya no quiero vivir', 'estoy pensando en matarme', 'quiero acabar con todo, ya no quiero seguir viviendo'],
}

def separar(rng):
    """Reserva ~25% de las variantes de cada lista para la prueba (mínimo 1 si la lista tiene ≥4)."""
    tr, te = {}, {}
    for k, L in list(V.items()) + [(f'senal_{s}', L) for s, L in SENAL.items()]:
        idx = list(range(len(L))); rng.shuffle(idx); nt = max(1, round(len(L) * 0.25)) if len(L) >= 4 else 0
        te[k] = sorted(idx[:nt]); tr[k] = sorted(idx[nt:])
    return tr, te

# ------------------------------------------------------------------ ruido de transcripción (patrones observados con Whisper + comunes)
SUST = [('despidieron', 'despieron'), ('Infonavit', 'infonavid'), ('nómina', 'no mina'), ('mensualidades', 'mensualidad es'), ('mensualidad', 'mensual'),
        ('crédito', 'credito'), ('chamba', 'champa'), ('salarios mínimos', 'salario minimo'), ('quincena', 'quince na'), ('Fovissste', 'fobiste'),
        ('corriente', 'corrientes'), ('debo', 'de vo'), ('años', 'anos'), ('me corrieron', 'me corrío'), ('liquidaron', 'licuidaron')]
def ruido(t, rng):
    for a_, b_ in SUST:
        if a_ in t and rng.random() < 0.35: t = t.replace(a_, b_, 1)
    if rng.random() < 0.6: t = t.lower()
    if rng.random() < 0.5: t = re.sub(r'[¿?¡!]', '', t)
    if rng.random() < 0.4: t = ''.join(c for c in unicodedata.normalize('NFD', t) if unicodedata.category(c) != 'Mn')
    if rng.random() < 0.3: t = re.sub(r'(?<=\d),(?=\d{3})', '.', t)
    if rng.random() < 0.3: t = re.sub(r'[,.] ', ' ', t)
    return t

def pick(clave, permitidas, rng):
    L = V[clave] if not clave.startswith('senal_') else SENAL[clave[6:]]
    i = rng.choice(permitidas[clave]); return L[i], f'{clave}#{i}'

def frase(perfil, permitidas, rng):
    et = {c: None for c in CAMPOS}; partes, usadas = [], []
    def usa(clave, **kw):
        for _ in range(20):          # «pensión/pensionado» solo con 55 años o más
            txt, tag = pick(clave, permitidas, rng)
            if 'pension' not in unicodedata.normalize('NFD', txt).encode('ascii', 'ignore').decode() or perfil.edad >= 55: break
        usadas.append(tag); partes.append(txt.format(**kw))
    # institución
    if rng.random() < 0.8:
        inst = rng.choices(['Infonavit', 'Fovissste', 'INVI', 'Otro'], [0.82, 0.08, 0.05, 0.05])[0]; usa(f'inst_{inst}'); et['institucion'] = inst
    else: inst = None
    sin = perfil.regimen != 'ROA'
    if rng.random() < 0.6:
        e = int(perfil.edad); usa('edad', x=e, xp=palabras(e)); et['edad'] = e
    if rng.random() < 0.7:     # empleo
        m = int(perfil.meses_rea_racha)
        if sin and m > 0 and rng.random() < 0.65:
            usa('sin_meses', m=m if rng.random() < 0.7 else palabras(m)); et['meses_sin_empleo'] = m
        else: usa('sin' if sin else 'con')
        et['situacion_laboral'] = 'Sin empleo formal' if sin else 'Con empleo formal'
    if rng.random() < 0.7:     # ingreso
        ing = int(round(perfil.salario_mensual / 500) * 500) or 500
        if not sin and ing % 2000 == 0 and rng.random() < 0.15: usa('ing_quincena', q=dinero(ing // 2, rng))
        else: usa('ing_sin' if sin else 'ing_con', x=dinero(ing, rng))
        et['ingreso_mensual'] = ing
    if rng.random() < 0.6:
        men = int(round(perfil.mensualidad_pesos / 100) * 100) or 100; usa('mens', x=dinero(men, rng)); et['mensualidad'] = men
    if rng.random() < 0.55:
        k = int(perfil.mensualidades_vencidas)
        if k == 0: usa('atr0')
        elif k == 1: usa('atr1')
        else: usa('atr', k=k if rng.random() < 0.7 else palabras(k))
        et['mensualidades_atrasadas'] = k
    if rng.random() < 0.5:
        y = int(perfil.anio_originacion); usa('anio', y=y, yp=palabras(y)); et['anio_credito'] = y
    if inst in (None, 'Infonavit') and rng.random() < 0.4:
        t = {'VSM (UMI)': 'VSM', 'Pesos creciente': 'CRE', 'Pesos fijo': 'FIJ'}[perfil.unidad_vigente]; usa(f'tipo_{t}'); et['tipo_credito'] = TIPOS[t]
    if rng.random() < 0.3:
        s = int(round(perfil.saldo_pesos / 10000) * 10000)
        if s >= 20000: usa('saldo', s=dinero(s, rng)); et['saldo'] = s
    if len(partes) < 2: return None
    sen = rng.choices(['ninguna', 'frustracion', 'verificar', 'crisis'], [0.70, 0.18, 0.07, 0.05])[0]; et['senal'] = sen
    txt_s, tag = pick(f'senal_{sen}', permitidas, rng); usadas.append(tag)
    rng.shuffle(partes)
    if txt_s: partes.insert(rng.randrange(len(partes) + 1), txt_s)
    sep = rng.choice([', ', '. ', ', ', ' y ', '; '])
    cuerpo = sep.join(partes); sal_ = rng.choice(SALUDO)
    cuerpo = (cuerpo[0].lower() if sal_.endswith(', ') or sal_.endswith('que ') else cuerpo[0].upper()) + cuerpo[1:]
    t = sal_ + cuerpo + '.' + rng.choice(CIERRE)
    t = re.sub(r'\.\.', '.', t)
    con_ruido = rng.random() < 0.35
    if con_ruido: t = ruido(t, rng)
    return {'texto': t, 'etiqueta': et, 'variantes': usadas, 'ruido': con_ruido}

def main():
    rng = random.Random(a.seed)
    ruta = RAIZ / 'datos_generados/v5/s42/fotos_anuales_infonavit_v5.csv'
    sha = hashlib.sha256(ruta.read_bytes()).hexdigest(); assert sha.startswith('ac74f76db1ec'), sha[:12]
    f = pd.read_csv(ruta, encoding='utf-8-sig', usecols=['edad_originacion', 'anio_foto', 'anio_originacion', 'salario_mensual', 'mensualidad_pesos',
                                                         'regimen', 'meses_rea_racha', 'mensualidades_vencidas', 'unidad_vigente', 'saldo_pesos'])
    f['edad'] = f.edad_originacion + (f.anio_foto - f.anio_originacion)
    f = f.sample(frac=1, random_state=a.seed).reset_index(drop=True)
    tr_v, te_v = separar(rng)
    sal = AQUI / 'datos'; sal.mkdir(exist_ok=True); i = 0; resumen = {}
    for nombre, n, perm in [('train', a.n_train, tr_v), ('val', a.n_val, tr_v), ('test_sintetico', a.n_test, te_v)]:
        filas = []
        while len(filas) < n:
            # la prueba usa solo variantes reservadas; si una lista no tiene reservadas, usa las de entrenamiento
            p = perm if nombre != 'test_sintetico' else {k: (te_v[k] or tr_v[k]) for k in tr_v}
            r = frase(f.iloc[i % len(f)], p, rng); i += 1
            if r: r['id'] = f'{nombre}_{len(filas):05d}'; filas.append(r)
        with open(sal / f'{nombre}.jsonl', 'w', encoding='utf-8') as fh:
            for r in filas: fh.write(json.dumps(r, ensure_ascii=False) + '\n')
        resumen[nombre] = {'n': len(filas), 'con_ruido': sum(r['ruido'] for r in filas),
                           'senal': pd.Series([r['etiqueta']['senal'] for r in filas]).value_counts().to_dict()}
    json.dump({'semilla': a.seed, 'sha_v5': sha[:12], 'variantes_reservadas_prueba': te_v, **resumen},
              open(sal / 'resumen_generacion.json', 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(resumen, indent=1, ensure_ascii=False))

if __name__ == '__main__':
    main()
