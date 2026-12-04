"""Asistente de riesgo hipotecario CON VOZ (demo de Cómputo Cognitivo).
Ejecutar desde la carpeta del proyecto:   streamlit run entregables/cognitivo_voz/app_voz.py
Motor por omisión: E031 (riesgo con el modelo oficial v5 + qué opción le corresponde, por reglas del Producto 3). El v2 sigue disponible y sin cambios.
E039: el modelo de riesgo se elige con la variable UMA_MODELO (v5 por omisión; v2 para el modelo anterior).
Se puede hablar (Whisper local) o escribir; la respuesta se muestra y se lee en voz alta (gTTS)."""
import base64, re, sys, time
from pathlib import Path
import pandas as pd
import streamlit as st

AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI)); sys.path.insert(0, str(RAIZ / 'experimentos/E007_chatbot_v2'))
sys.path.insert(0, str(RAIZ / 'experimentos/E031_chatbot_prescriptivo'))
import os
os.environ.setdefault('UMA_MODELO', 'v5')   # E039: modelo oficial v5 por omisión
import voz
try:
    from pln_cc_copia import extraer as extraer_v2
    from motor_v2 import responder as responder_v2
    import motor_e031 as E031
except Exception as e:   # típico: versión distinta de scikit-learn al cargar el .joblib
    st.error(f'No se pudo cargar el modelo ({type(e).__name__}). Vuelve a construirlo en tu computadora con:\n\n'
             '`pip install scikit-learn==1.9.1` (la versión con la que se guardó el modelo v5). '
             'Para el modelo anterior: `python experimentos/E007_chatbot_v2/construir_v2.py`'); st.stop()

st.set_page_config(page_title='Asistente de riesgo con voz', page_icon='🏠', layout='centered')
# Letra grande y botones amplios: pensado para personas mayores
st.markdown('<style>html, body, [class*="st-"] {font-size: 1.15rem;} .stButton button {font-size: 1.2rem; padding: .6rem 1.4rem;}</style>',
            unsafe_allow_html=True)
DATO_PERSONAL = r'(?i)\b[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z0-9]\d\b|\b\d{10,11}\b|\S+@\S+'   # CURP, teléfono, NSS, correo
ETQ = {'edad': 'Edad', 'anio_credito': 'Año del crédito', 'ingreso_mensual': 'Ingreso mensual', 'mensualidad': 'Mensualidad',
       'situacion_laboral': 'Situación laboral', 'meses_sin_empleo': 'Meses sin empleo', 'mensualidades_atrasadas': 'Mensualidades atrasadas',
       'tipo_credito': 'Tipo de crédito', 'producto': 'Producto', 'institucion': 'Institución', 'saldo': 'Lo que debe'}
INSTITUCIONES = {'(no lo he dicho)': None, 'Infonavit': 'Infonavit', 'Fovissste': 'Fovissste', 'INVI': 'INVI', 'Banco u otro': 'Otro'}

def reproductor(mp3, velocidad, auto=False):
    """st.audio no permite fijar la velocidad: reproductor HTML con playbackRate (el MP3 no se modifica)."""
    b64 = base64.b64encode(mp3).decode()
    html = (f'''<audio id="a" controls {'autoplay' if auto else ''} style="width:100%"
        src="data:audio/mp3;base64,{b64}"></audio>
        <script>const a=document.getElementById("a"); a.defaultPlaybackRate={velocidad}; a.playbackRate={velocidad};
        a.addEventListener("play", () => a.playbackRate={velocidad});</script>''')
    # HTML propio (no viene del usuario): st.iframe en Streamlit nuevo; components.html en versiones anteriores
    if hasattr(st, 'iframe'): st.iframe(html, height=60)
    else:
        import streamlit.components.v1 as components
        components.html(html, height=60)


ss = st.session_state
for k, v in {'campos': {}, 'mensajes': [], 'tiempos': [], 'borrador': '', 'ultimo_audio': None, 'consulta': 1}.items():
    if k not in ss: ss[k] = v
if ss.pop('reiniciar_inst', False): ss.inst_sel = '(no lo he dicho)'   # se aplica antes de dibujar el selector

def nueva_consulta(por_voz=False):
    """Varias consultas en la misma sesión: se borran los datos (no el historial) y se separa la conversación."""
    ss.campos = {}; ss.borrador = ''; ss.consulta += 1; ss.reiniciar_inst = True
    if not por_voz:
        ss.mensajes.append({'role': 'assistant', 'content': f'🆕 **Consulta {ss.consulta}.** Cuénteme la situación de esta persona o de este crédito.'})

with st.sidebar:
    st.subheader('Su crédito')
    inst_sel = st.selectbox('¿Con quién es su crédito?', list(INSTITUCIONES), index=0, key='inst_sel')
    if INSTITUCIONES[inst_sel]: ss.campos['institucion'] = INSTITUCIONES[inst_sel]
    st.subheader('Ajustes')
    motor = st.radio('Respuesta', ['E031: riesgo + qué le corresponde', 'v2: solo riesgo (modelo anterior)'], index=0)
    st.caption('Modelo de riesgo: **oficial v5** (AUC 0.884)' if E031.MODELO == 'v5' else 'Modelo de riesgo: **v2** (anterior)')
    usar_e031 = motor.startswith('E031')
    tamano = st.selectbox('Modelo de reconocimiento de voz (Whisper)', ['base', 'small', 'medium'], index=1,
                          help='Más grande = entiende mejor pero tarda más. "small" es un buen equilibrio.')
    lento = st.toggle('Hablar despacio', value=True)
    velocidad = st.select_slider('Velocidad de la voz', [1.0, 1.25, 1.5, 1.75, 2.0], value=1.5,
                                 format_func=lambda v: f'{v:g}x')
    auto = st.toggle('Leer la respuesta en voz alta', value=True)
    d, c = voz.dispositivo(); st.caption(f'Whisper corre en: **{"GPU" if d == "cuda" else "CPU"}** ({c})')
    st.divider()
    st.subheader(f'Lo que entendí · consulta {ss.consulta}')
    if ss.campos:
        st.table(pd.DataFrame({'Dato': [ETQ[k] for k in ss.campos],
                               'Valor': [f'${v:,.0f}' if k in ('ingreso_mensual', 'mensualidad', 'saldo') else str(v) for k, v in ss.campos.items()]}))
    if st.button('Borrar todo'):
        for k in ['campos', 'mensajes', 'tiempos']: ss[k] = {} if k == 'campos' else []
        ss.borrador = ''; ss.consulta = 1; ss.reiniciar_inst = True; st.rerun()
    st.caption('Prototipo académico con datos sintéticos. El audio se procesa en esta computadora y no se guarda. '
               'Para leer la respuesta, su texto (sin datos personales) pasa por el servicio de voz de Google.')

st.title('🏠 Asistente de riesgo de su crédito')
st.write('**Presione el micrófono y cuénteme su situación**: con quién es su crédito (Infonavit, Fovissste o INVI), su edad, cuánto gana, '
         'cuánto paga, si tiene empleo formal, si debe mensualidades, de qué año es su crédito y, si lo sabe, cuánto debe en total. '
         '**No diga su nombre, CURP ni número de crédito.** También puede escribir.')
extraer = E031.extraer if usar_e031 else extraer_v2

for n, m in enumerate(ss.mensajes):
    with st.chat_message(m['role']):
        st.markdown(m['content'])
        if m.get('detalle'):
            with st.expander('Detalle del modelo (factores y escenarios)'): st.markdown(m['detalle'])
        if m.get('audio'): reproductor(m['audio'], velocidad, auto=(n == len(ss.mensajes) - 1 and auto))

if usar_e031 and any(m['role'] == 'assistant' for m in ss.mensajes):
    st.button('🆕 Nueva consulta (otra persona u otro crédito)', on_click=nueva_consulta)
audio = st.audio_input('Grabar mi mensaje')
if audio is not None:
    datos = audio.getvalue()
    if datos != ss.ultimo_audio:                     # evita transcribir dos veces la misma grabación
        ss.ultimo_audio = datos
        with st.spinner('Escuchando…'):
            texto, seg, info = voz.transcribir(datos, tamano)
        ss.borrador = texto
        ss.tiempos.append({'etapa': f'Whisper {tamano}', 'segundos': round(seg, 2), 'audio_s': info['duracion_audio_s'],
                           'veces_tiempo_real': round(info['duracion_audio_s'] / seg, 1) if seg else None})

if ss.borrador:
    st.info('Esto es lo que entendí. Si algo está mal, corríjalo antes de enviar.')
    ss.borrador = st.text_area('Su mensaje', ss.borrador, height=110)
    # Vista previa: qué datos sacaría el chatbot de este texto, ANTES de enviarlo. Si la transcripción
    # cambió una palabra clave («me despieron», «de vos») el dato no aparece y la persona lo nota y corrige.
    prev = extraer(ss.borrador)
    if prev:
        st.caption('Con este texto entiendo: ' + ' · '.join(
            f"{ETQ[k]}: {'$' + format(v, ',.0f') if k in ('ingreso_mensual', 'mensualidad', 'saldo') else v}" for k, v in prev.items()))
    faltan = [ETQ[k] for k in ('situacion_laboral', 'mensualidades_atrasadas') + (('institucion',) if usar_e031 else ())
              if k not in prev and k not in ss.campos]
    if faltan:
        st.warning('No entendí: ' + ', '.join(faltan).lower() + '. Si lo dijo, revise esas palabras en el texto.')
    enviar_voz = st.button('✅ Enviar', type='primary')
else:
    enviar_voz = False
escrito = st.chat_input('O escriba aquí…')

texto = ss.borrador if enviar_voz else escrito
if texto:
    aviso = None
    if re.search(DATO_PERSONAL, texto):
        texto = re.sub(DATO_PERSONAL, '[dato personal omitido]', texto)
        aviso = 'Quité un dato personal de su mensaje: no lo necesito.'
    nueva = usar_e031 and E031.es_nueva_consulta(texto) and any(m['role'] == 'assistant' for m in ss.mensajes)
    if nueva: nueva_consulta(por_voz=True)
    ss.mensajes.append({'role': 'user', 'content': texto})
    nuevos = extraer(texto); ss.campos.update(nuevos)
    if usar_e031:
        if nueva and not nuevos:          # «nueva consulta» sin datos: se empieza en limpio y se piden los datos
            resp, info = E031.pedir_datos({}, '', 'faltan_datos')
            resp = f'🆕 **Listo, empezamos la consulta {ss.consulta}.** ' + resp
            hablado = 'Listo, empezamos una nueva consulta. ' + E031.resumen_hablado(info)
        else:
            resp, info = E031.responder(ss.campos, texto); hablado = E031.resumen_hablado(info) or voz.resumen_hablado(resp, info)
            if nueva: resp = f'🆕 **Consulta {ss.consulta}.**\n\n' + resp
    else:
        resp, info = responder_v2(ss.campos); hablado = voz.resumen_hablado(resp, info)
    if aviso: resp = '🔒 ' + aviso + '\n\n' + resp
    msg = {'role': 'assistant', 'content': resp, 'detalle': info.get('detalle_v2') if usar_e031 else None}
    if auto:
        try:
            mp3, seg = voz.hablar(hablado, lento)
            msg['audio'] = mp3; ss.tiempos.append({'etapa': 'gTTS', 'segundos': round(seg, 2)})
        except Exception as e:
            msg['content'] += f'\n\n_(No se pudo generar el audio: {type(e).__name__}. ¿Hay conexión a internet?)_'
    ss.mensajes.append(msg); ss.borrador = ''
    st.rerun()

if ss.tiempos:
    with st.expander('Tiempos de procesamiento (para el informe de Alto Rendimiento)'):
        st.dataframe(pd.DataFrame(ss.tiempos), hide_index=True)
