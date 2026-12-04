# Voz para el asistente de riesgo hipotecario (Cómputo Cognitivo): dictado con Whisper LOCAL y respuesta hablada con gTTS.
# - Whisper (faster-whisper) corre en la computadora: el audio no sale del equipo y se procesa en memoria.
# - gTTS convierte el TEXTO de la respuesta en audio usando el servicio de Google: por eso lo que se lee en voz alta
#   es un resumen sin datos personales (estrategia de ciberseguridad, sección 10).
import io, os, re, sys, time
from functools import lru_cache

# Vocabulario del dominio: ayuda a Whisper a escribir bien términos poco comunes.
PROMPT_DOMINIO = ('Tengo 52 años. Me despidieron hace 4 meses y no tengo empleo formal. Debo 2 mensualidades. '
                  'Mi crédito Infonavit es del 2014 en veces salario mínimo, VSM. Ganaba 14 mil y pago 4,800 de mensualidad. '
                  'Sigo trabajando, me descuentan por nómina. Cofinavit, UMA, pesos, prórroga, reestructura, estoy pensionado.')
# Frases completas como las que dice la gente: Whisper sesga su vocabulario hacia este texto
# («me despidieron», «debo», «mi crédito», «ganaba»), que es justo lo que el extractor necesita reconocer.


_CUDA_FALLO = False     # se vuelve True si la GPU existe pero faltan librerías CUDA (cuBLAS/cuDNN)


def _habilitar_dlls_cuda():
    """Windows: si se instalaron nvidia-cublas-cu12 / nvidia-cudnn-cu12 con pip, sus DLL quedan en
    site-packages/nvidia/*/bin y Python no las encuentra solo. Se agregan a la ruta de búsqueda."""
    if os.name != 'nt': return
    import site, glob
    rutas = site.getsitepackages() + [site.getusersitepackages()]
    for r in rutas:
        for d in glob.glob(os.path.join(r, 'nvidia', '*', 'bin')):
            try: os.add_dll_directory(d)
            except OSError: pass
            os.environ['PATH'] = d + os.pathsep + os.environ.get('PATH', '')


_habilitar_dlls_cuda()


def dispositivo():
    """GPU NVIDIA si existe y funciona (p. ej. RTX 5060 de la laptop del equipo); si no, CPU."""
    if _CUDA_FALLO: return 'cpu', 'int8'
    try:
        import ctranslate2
        if ctranslate2.get_cuda_device_count() > 0:
            return 'cuda', 'float16'
    except Exception:
        pass
    return 'cpu', 'int8'


@lru_cache(maxsize=4)
def modelo_whisper(tamano='small', device=None, compute_type=None):
    from faster_whisper import WhisperModel
    d, c = dispositivo(); d, c = device or d, compute_type or c
    try:
        return WhisperModel(tamano, device=d, compute_type=c)
    except Exception:
        if d == 'cpu': raise
        # GPU sin librerías CUDA compatibles (cuBLAS/cuDNN): se sigue en CPU en vez de fallar
        return WhisperModel(tamano, device='cpu', compute_type='int8')


def _transcribir_con(m, audio):
    fuente = io.BytesIO(audio) if isinstance(audio, (bytes, bytearray)) else audio
    t0 = time.perf_counter()
    segs, info = m.transcribe(fuente, language='es', beam_size=5, vad_filter=True, initial_prompt=PROMPT_DOMINIO)
    texto = ' '.join(s.text.strip() for s in segs).strip()      # el generador se consume aquí (aquí ocurre el cómputo)
    return texto, time.perf_counter() - t0, info


def transcribir(audio, tamano='small', device=None, compute_type=None):
    """audio: bytes (WAV/MP3) o ruta. Devuelve (texto, segundos, info).
    Si la GPU falla al calcular (p. ej. 'cublas64_12.dll is not found'), sigue en CPU y lo indica en info['dispositivo']."""
    global _CUDA_FALLO
    d, c = dispositivo(); d, c = device or d, compute_type or c
    try:
        texto, seg, info = _transcribir_con(modelo_whisper(tamano, d, c), audio)
    except RuntimeError as e:
        if d != 'cuda': raise
        _CUDA_FALLO = True; d, c = 'cpu', 'int8'
        print(f'[voz] GPU no disponible ({e}); se usa CPU.', file=sys.stderr)
        texto, seg, info = _transcribir_con(modelo_whisper(tamano, d, c), audio)
    return palabras_a_numeros(texto), seg, {'duracion_audio_s': round(info.duration, 2), 'idioma': info.language,
                                            'prob_idioma': round(info.language_probability, 3), 'dispositivo': d}


_U = {'cero': 0, 'un': 1, 'uno': 1, 'una': 1, 'dos': 2, 'tres': 3, 'cuatro': 4, 'cinco': 5, 'seis': 6, 'siete': 7, 'ocho': 8, 'nueve': 9,
      'diez': 10, 'once': 11, 'doce': 12, 'trece': 13, 'catorce': 14, 'quince': 15, 'dieciseis': 16, 'diecisiete': 17, 'dieciocho': 18,
      'diecinueve': 19, 'veinte': 20, 'veintiun': 21, 'veintiuno': 21, 'veintiuna': 21, 'veintidos': 22, 'veintitres': 23, 'veinticuatro': 24,
      'veinticinco': 25, 'veintiseis': 26, 'veintisiete': 27, 'veintiocho': 28, 'veintinueve': 29, 'treinta': 30, 'cuarenta': 40,
      'cincuenta': 50, 'sesenta': 60, 'setenta': 70, 'ochenta': 80, 'noventa': 90, 'cien': 100, 'ciento': 100, 'doscientos': 200,
      'doscientas': 200, 'trescientos': 300, 'trescientas': 300, 'cuatrocientos': 400, 'cuatrocientas': 400, 'quinientos': 500,
      'quinientas': 500, 'seiscientos': 600, 'seiscientas': 600, 'setecientos': 700, 'setecientas': 700, 'ochocientos': 800,
      'ochocientas': 800, 'novecientos': 900, 'novecientas': 900}
_ESCALA = {'mil': 1000, 'millon': 1_000_000, 'millones': 1_000_000}


def palabras_a_numeros(texto):
    """'gano veinticinco mil y pago cinco mil quinientos' -> 'gano 25000 y pago 5500'.
    Whisper a veces escribe las cifras con letra; el extractor del chatbot solo entiende dígitos."""
    import unicodedata
    sin_acento = lambda w: ''.join(c for c in unicodedata.normalize('NFD', w) if unicodedata.category(c) != 'Mn')
    toks = re.findall(r'\w+|\W+', texto); out, i = [], 0
    while i < len(toks):
        w = sin_acento(toks[i].lower())
        previo = out[-2] if len(out) >= 2 and out[-1].isspace() else ''
        if w in _ESCALA and previo.isdigit():          # «15 mil»: ya lo entiende el extractor
            out.append(toks[i]); i += 1; continue
        if w in _U or w in _ESCALA:
            total, parcial, j, ult = 0, 0, i, i
            while j < len(toks):
                t = sin_acento(toks[j].lower())
                if t in _U: parcial += _U[t]; ult = j
                elif t in _ESCALA:
                    total += max(parcial, 1) * _ESCALA[t]; parcial = 0; ult = j
                elif t == 'y' or t.isspace(): pass     # «treinta y tres», espacios
                else: break
                j += 1
            n = total + parcial
            if w == 'un' and n == 1 and (ult + 2 >= len(toks) or sin_acento(toks[ult + 2].lower()) not in _ESCALA):
                out.append(toks[i]); i += 1; continue  # «un crédito»: artículo, no número
            out.append(str(n)); i = ult + 1
        else:
            out.append(toks[i]); i += 1
    r = ''.join(out)
    # «4 mil 500» (dígito + mil + resto) -> 4500
    return re.sub(r'\b(\d{1,3})\s+mil\s+(?:y\s+)?(\d{1,3})\b(?!\s*mil)', lambda m: str(int(m.group(1)) * 1000 + int(m.group(2))), r)


def limpiar_para_voz(md):
    """Markdown -> texto que se pueda leer en voz alta."""
    t = re.sub(r'[*_`#>]', '', md)
    t = re.sub(r'^\s*-\s*', '', t, flags=re.M)
    t = t.replace('⚠️', 'Aviso:').replace('ℹ️', 'Nota:').replace('🔒', '')
    t = re.sub(r'\s+\n', '\n', t)
    return t.strip()


def resumen_hablado(respuesta_md, info):
    """Mensaje corto y claro para escuchar (pensado para personas mayores): primero lo esencial y una sola acción."""
    est = info.get('estado')
    if est != 'estimado':
        return limpiar_para_voz(respuesta_md.split('\n\n')[0] if est != 'faltan_datos' else respuesta_md)
    p = info['prob']; nivel = {'bajo': 'bajo', 'vigilancia': 'para vigilar', 'alto': 'alto'}.get(info.get('nivel'), info.get('nivel'))
    cifra = 'menos de una' if p < 0.01 else ('casi todas' if p > 0.99 else f'alrededor de {p * 100:.0f}')
    partes = [f'Su riesgo es {nivel}. De cada cien personas con una situación como la suya, {cifra} se atrasarían tres mensualidades en el próximo año.']
    if info.get('contrafactuales'):
        d, q = info['contrafactuales'][0]
        partes.append(f'Por ejemplo, {d.lower()}, bajaría a {q * 100:.0f} de cada cien.')
    m = re.search(r'Opciones que podrías revisar.*?\n- (.+?)(\n|$)', respuesta_md, flags=re.S)
    if m: partes.append('Lo que le recomendamos revisar: ' + limpiar_para_voz(m.group(1)))
    partes.append('Esto es una orientación, no una decisión. Una persona del Infonavit revisa cada caso.')
    return ' '.join(partes)


def hablar(texto, lento=True):
    """Texto -> MP3 (bytes) con gTTS, acento de México. Devuelve (bytes, segundos)."""
    from gtts import gTTS
    t0 = time.perf_counter(); buf = io.BytesIO()
    gTTS(texto, lang='es', tld='com.mx', slow=lento).write_to_fp(buf)
    return buf.getvalue(), time.perf_counter() - t0
