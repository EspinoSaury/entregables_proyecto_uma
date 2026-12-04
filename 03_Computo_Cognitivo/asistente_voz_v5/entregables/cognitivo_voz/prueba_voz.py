"""Prueba automática de la voz (PLN de voz) y de su costo de cómputo.
Ida y vuelta: frase de prueba -> gTTS (audio) -> Whisper -> texto -> extractor del chatbot.
Mide: tasa de error por palabra (WER), si el extractor obtiene los mismos datos que con el texto original,
y el tiempo de Whisper por tamaño de modelo y dispositivo (CPU contra GPU). Guarda resultados_voz_<equipo>.csv
Uso:  python entregables/cognitivo_voz/prueba_voz.py --equipo laptop_intel_16hilos [--modelos base,small] [--gpu]
Necesita internet (gTTS) y la primera vez descarga los modelos de Whisper."""
import argparse, sys, time, io, platform, os
from pathlib import Path
import pandas as pd
AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI)); sys.path.insert(0, str(RAIZ / 'experimentos/E007_chatbot_v2'))
import voz
from pln_cc_copia import extraer

FRASES = [
    'Tengo 52 años, me despidieron hace 4 meses, debo 2 mensualidades de mi crédito del 2014 en salarios mínimos. Ganaba 14 mil y pago 4,800.',
    'Sigo trabajando, me descuentan por nómina, gano 25 mil y pago 5,500, crédito del 2022 con pago fijo. Tengo 33 años.',
    'Tengo 40 años, sin empleo desde hace 6 meses, crédito Cofinavit del 2019 en salarios mínimos, gano 12 mil y pago 3,000, al corriente.',
    'Tengo 67 años, ya estoy pensionado, mi crédito es de 2017, recibo 9 mil al mes y pago 2,500.',
    'Gano 18 mil pesos, pago 6 mil de mensualidad, tengo empleo formal y mi crédito es en pesos y sube cada año.',
    '¿Me pueden ayudar? Debo una mensualidad y quiero saber qué opciones tengo.',
]

def wer(ref, hyp):
    import re
    n = lambda s: re.sub(r'[^\w\s]', ' ', s.lower()).split()
    r, h = n(ref), n(hyp); d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1): d[i][0] = i
    for j in range(len(h) + 1): d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (r[i - 1] != h[j - 1]))
    return d[len(r)][len(h)] / max(len(r), 1)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--equipo', default='equipo'); ap.add_argument('--modelos', default='base,small')
    ap.add_argument('--gpu', action='store_true', help='además de CPU, medir en GPU NVIDIA'); a = ap.parse_args()
    audios = []
    for f in FRASES:
        mp3, s = voz.hablar(f, lento=False); audios.append(mp3)
    dispositivos = [('cpu', 'int8')] + ([('cuda', 'float16')] if a.gpu else [])
    filas = []
    for tam in a.modelos.split(','):
        for dev, ct in dispositivos:
            voz.modelo_whisper(tam, dev, ct)                     # carga (y descarga la 1a vez) fuera de la medición
            _, _, inf0 = voz.transcribir(audios[0], tam, dev, ct)  # calentamiento
            if inf0['dispositivo'] != dev:                       # la GPU falló: no se repite la medición de CPU
                print(f'{tam}: GPU no disponible, se omite la medición en {dev}. Ver LEEME (librerías CUDA).'); continue
            for f, au in zip(FRASES, audios):
                txt, seg, info = voz.transcribir(au, tam, dev, ct)
                ref, hyp = extraer(f), extraer(txt)
                filas.append({'equipo': a.equipo, 'cpu': platform.processor(), 'modelo': tam, 'dispositivo': dev, 'frase': f[:40] + '…',
                              'audio_s': info['duracion_audio_s'], 'segundos': round(seg, 3), 'veces_tiempo_real': round(info['duracion_audio_s'] / seg, 1),
                              'WER': round(wer(f, txt), 3), 'datos_iguales': ref == hyp,
                              'datos_distintos': ';'.join(k for k in set(ref) | set(hyp) if ref.get(k) != hyp.get(k)), 'transcripcion': txt})
                print(f"{tam:6s} {dev:4s} {seg:6.2f}s WER={filas[-1]['WER']:.2f} datos_iguales={ref == hyp} | {txt}", flush=True)
    R = pd.DataFrame(filas); out = AQUI / f'resultados_voz_{a.equipo}.csv'; R.to_csv(out, index=False)
    print(R.groupby(['modelo', 'dispositivo']).agg(seg_medio=('segundos', 'mean'), veces_tiempo_real=('veces_tiempo_real', 'mean'),
                                                     WER=('WER', 'mean'), datos_iguales=('datos_iguales', 'mean')).round(3))
    print('Guardado en', out)
