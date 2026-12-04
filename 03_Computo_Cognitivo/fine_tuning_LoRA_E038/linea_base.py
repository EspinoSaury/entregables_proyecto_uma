# E038 — Línea base: el extractor actual del chatbot (E031 = reglas del v2 + institución y saldo), sin cambios.
# Para la señal, que el extractor actual no tiene, se usa una regla de palabras clave construida SOLO con las expresiones que el
# generador usa al entrenar (la misma información que verá el LoRA); las variantes reservadas para prueba no se usan.
# Uso: python linea_base.py → resultados/E038_lora_extractor/linea_base.json
import json, sys
from pathlib import Path
AQUI = Path(__file__).resolve().parent; RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI)); sys.path.insert(0, str(RAIZ / 'experimentos/E031_chatbot_prescriptivo'))
from evaluar import CAMPOS, normalizar, metricas, sin_acentos
from motor_e031 import extraer
import generar_frases as G

gen = json.load(open(AQUI / 'datos/resumen_generacion.json')); reserv = gen['variantes_reservadas_prueba']
CLAVES = {s: [sin_acentos(t) for i, t in enumerate(L) if t and i not in reserv[f'senal_{s}']] for s, L in G.SENAL.items() if s != 'ninguna'}

def senal_regla(texto):
    t = sin_acentos(texto)
    for s in ['crisis', 'verificar', 'frustracion']:
        if any(k in t for k in CLAVES[s]): return s
    return 'ninguna'

def predecir(texto):
    d = extraer(texto); d['senal'] = senal_regla(texto); return normalizar(d)

def main():
    out = {}
    for nom in ['test_sintetico', 'test_manual', 'test_voz']:
        L = [json.loads(l) for l in open(AQUI / f'datos/{nom}.jsonl', encoding='utf-8')]
        P = [predecir(r['texto']) for r in L]; r = metricas([x['etiqueta'] for x in L], P, [True] * len(L)); out[nom] = r
        print(f"{nom:15s} campos {r['exactitud_campos']:.3f} {[round(x, 3) for x in r['exactitud_campos_ic95']]} | mencionados {r['exactitud_datos_mencionados']:.3f} | "
              f"perfectos {r['mensajes_perfectos']:.3f} | inventados {r['datos_inventados_pct']:.3f} | señal {r['senal_exactitud']:.3f} | "
              f"crisis {r['crisis_recall']} | alerta {r['alerta_recall']} | falsa alarma {r['falsa_alarma_pct']:.3f}")
        if nom == 'test_manual':
            for x, p in zip(L, P):
                mal = [c for c in CAMPOS if (x['etiqueta'][c] != p[c])]
                if mal: print('   ', x['id'], '|', ', '.join(f"{c}: {x['etiqueta'][c]}≠{p[c]}" for c in mal)[:200])
    sal = RAIZ / 'resultados/E038_lora_extractor'; sal.mkdir(parents=True, exist_ok=True)
    json.dump(out, open(sal / 'linea_base.json', 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
