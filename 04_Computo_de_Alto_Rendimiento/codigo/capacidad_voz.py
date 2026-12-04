# Capacidad y costo del asistente de voz (Whisper small) en tres configuraciones de AWS.
# 1) Fórmula del caso FinTech de clase: capacidad = servidores × 3600 / t_servicio (supone utilización de 100%).
# 2) Cola M/M/c (Erlang C; Kleinrock, 1975; Gans, Koole y Mandelbaum, 2003): mayor carga con la que 95% de los
#    mensajes espera 2 s o menos en la cola. Tiempo de respuesta W = espera + servicio (ley de Little).
# Tiempos medidos en la laptop del equipo (sección 6.5): Whisper small, 2.37 s por mensaje en CPU y 0.53 s en GPU.
# Precios AWS bajo demanda, us-east-1, Linux, consultados el 26-nov-2026: c7i.2xlarge 0.357, c7i.8xlarge 1.428,
# g5.2xlarge 1.212 USD/h; ALB 0.0225 USD/h + 0.008 USD por LCU-hora (1 LCU basta: 1 GB/h de audio procesado).
import math, csv, pathlib
T_CPU, T_GPU = 2.37, 0.53
ALB = 0.0225 + 0.008
TC = 18.6678                       # FIX Banxico, 10-nov-2026 (el mismo del presupuesto, sección 8.2)
ESPERA_MAX, NIVEL = 2.0, 0.95      # 95% de los mensajes espera 2 s o menos
OPCIONES = {'Ref. 1× c7i.2xlarge': (1, T_CPU, 0.357, 0.357),
            'A) Scale-up c7i.8xlarge': (4, T_CPU, 1.428, 1.428),
            'B) Scale-out 4× c7i.2xlarge + ALB': (4, T_CPU, 4 * 0.357 + ALB, 4 * 0.357),
            'C) g5.2xlarge (GPU A10G)': (1, T_GPU, 1.212, 1.212)}
# (servidores c, segundos por mensaje, USD/h de una unidad, USD/h por nodo sin ALB para sumar nodos)

def erlang_c(c, a):
    if a >= c: return 1.0
    s = sum(a ** k / math.factorial(k) for k in range(c)); u = a ** c / math.factorial(c) * c / (c - a)
    return u / (s + u)

def p_espera(c, t_s, lam, t):           # P(Wq > t) en M/M/c
    a = lam * t_s
    return 1.0 if a >= c else erlang_c(c, a) * math.exp(-(c / t_s - lam) * t)

def lam_max(c, t_s, t=ESPERA_MAX, p=1 - NIVEL):
    lo, hi = 0.0, c / t_s * (1 - 1e-9)
    for _ in range(100):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if p_espera(c, t_s, m, t) <= p else (lo, m)
    return lo

def respuesta(c, t_s, lam):             # W = Wq + servicio (s)
    a = lam * t_s
    return float('inf') if a >= c else erlang_c(c, a) / (c / t_s - lam) + t_s

def tabla():
    filas = []
    for k, (c, t_s, usd, _) in OPCIONES.items():
        teo = c * 3600 / t_s; lam = lam_max(c, t_s); prac = lam * 3600
        filas.append({'opcion': k, 'servidores': c, 'seg_por_mensaje': t_s, 'usd_hora': usd,
                      'capacidad_teorica_h': teo, 'capacidad_practica_h': prac, 'utilizacion': prac / teo,
                      'respuesta_media_s': respuesta(c, t_s, lam), 'usd_1000_teorico': usd / teo * 1000,
                      'usd_1000_practico': usd / prac * 1000})
    return filas

# Demanda: los mismos supuestos del plan de escalamiento (E035b): conversaciones al mes por fase, 30% por voz y
# 1.5 minutos de audio por conversación. Supuestos adicionales: mensajes de 11.5 s (la duración media medida),
# atención en 250 días hábiles de 9 horas y una hora pico con el doble de mensajes que la hora promedio.
SEG_MSJ, FRAC_VOZ, MIN_AUDIO, DIAS, HORAS, PICO = 69 / 6, 0.30, 1.5, 250, 9, 2.0
FASES = {'F1 Piloto': 5000, 'F2 Problema prototípico': 40000, 'F3 Nacional': 250000}   # conversaciones al mes
FX_PLAN = 19.0228                  # FIX del 20-nov-2026, el mismo de E035b
G5X = 1.006                        # g5.xlarge (4 vCPU, misma A10G), la instancia que costeó E035b

def pico_msj_h(conv_mes):
    msj_mes = conv_mes * FRAC_VOZ * MIN_AUDIO * 60 / SEG_MSJ
    return msj_mes / (DIAS / 12 * HORAS) * PICO

def dimensionar(filas):
    cap = {r['opcion']: r['capacidad_practica_h'] for r in filas}['C) g5.2xlarge (GPU A10G)']
    out = []
    for f, conv in FASES.items():
        pico = pico_msj_h(conv); n = math.ceil(pico / cap)
        usd_anual = (n * G5X + (ALB if n > 1 else 0)) * 8760          # encendidas todo el año, como en E035b
        out.append({'fase': f, 'conversaciones_mes': conv, 'pico_msj_h': pico, 'gpu_a10g': n,
                    'respuesta_media_pico_s': respuesta(1, T_GPU, pico / n / 3600),
                    'usd_anual_g5xlarge_24x7': usd_anual, 'mxn_anual': usd_anual * FX_PLAN,
                    'mxn_e035b': G5X * 8760 * FX_PLAN, 'diferencia_mxn': usd_anual * FX_PLAN - G5X * 8760 * FX_PLAN})
    return out

if __name__ == '__main__':
    aqui = pathlib.Path(__file__).resolve().parent / 'resultados'; aqui.mkdir(exist_ok=True)
    F = tabla(); Dm = dimensionar(F)
    for nombre, filas in [('capacidad_voz.csv', F), ('capacidad_voz_fases.csv', Dm)]:
        with open(aqui / nombre, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(filas[0])); w.writeheader(); w.writerows(filas)
    for r in F: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    for r in Dm: print({k: (round(v, 1) if isinstance(v, float) else v) for k, v in r.items()})
    print('Sensibilidad (capacidad práctica, msj/h) al multiplicar el tiempo de servicio:')
    for fac in (0.6, 1.0, 2.0):
        print(fac, {k[:2]: round(lam_max(c, t_s * fac) * 3600) for k, (c, t_s, _, _) in OPCIONES.items()})
    print('GPU escalada por ancho de banda (A10G 600 GB/s vs RTX 5060 Laptop 384 GB/s):',
          round(lam_max(1, T_GPU * 384 / 600) * 3600), 'msj/h con', round(T_GPU * 384 / 600, 2), 's por mensaje')
