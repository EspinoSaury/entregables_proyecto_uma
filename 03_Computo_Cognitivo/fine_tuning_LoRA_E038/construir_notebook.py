# Construye E038_lora_laptop.ipynb (celda por celda). Las celdas también se prueban aquí con un modelo diminuto (probar_notebook.py).
import nbformat as nbf
from pathlib import Path
AQUI = Path(__file__).resolve().parent
C = []   # (tipo, texto)

C.append(('md', """# E038 · Fine-tuning con LoRA del extractor del chatbot (laptop con RTX 5060)

**Qué hace:** ajusta *Qwen2.5-1.5B-Instruct* con un adaptador **LoRA** para leer mensajes con slang mexicano y errores de voz,
y devolver los datos del crédito en JSON más una **señal** (ninguna / frustración / verificar / crisis).
Lo compara contra el extractor actual (reglas) y contra el mismo modelo sin ajustar, con la regla de `PREREGISTRO.md`.

**Cómo usarlo:** abre esta carpeta en VS Code o Jupyter, corre **una celda a la vez** y revisa la salida antes de seguir.
Al final se genera `resultados_lora_laptop.json`: ese archivo reúne todas las métricas, los tiempos, la memoria y la regla de decisión.

Tiempo aproximado: instalación 5–10 min · descarga del modelo ~3 GB · evaluación base ~5 min · entrenamiento 15–30 min · evaluación LoRA ~5 min."""))

C.append(('md', "## 1. Revisar la GPU y Python"))
C.append(('code', """import sys, platform, subprocess
print('Python', sys.version.split()[0], '|', platform.platform())
try:
    r = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total,driver_version', '--format=csv'], capture_output=True, text=True)
    print(r.stdout or r.stderr)   # debe aparecer la RTX 5060 con ~8 GB
except FileNotFoundError:
    print('⚠️ No se encontró nvidia-smi: revisa que el driver de NVIDIA esté instalado.')"""))

C.append(('md', """## 2. Instalar librerías (solo la primera vez)
La RTX 5060 (arquitectura Blackwell) necesita PyTorch compilado con **CUDA 12.8 o más nuevo**. Después de instalar, **reinicia el kernel**.
No se usa `bitsandbytes` (da problemas en Windows): el modelo cabe en bf16."""))
C.append(('code', """%pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu128
%pip install transformers==4.51.3 peft==0.15.2 accelerate==1.6.0 pandas"""))

C.append(('md', "## 3. Verificar que PyTorch ve la GPU"))
C.append(('code', """import torch
print('torch', torch.__version__, '| CUDA disponible:', torch.cuda.is_available())
if torch.cuda.is_available():
    print(torch.cuda.get_device_name(0), '| capacidad', torch.cuda.get_device_capability(0), '| bf16:', torch.cuda.is_bf16_supported())
    x = torch.randn(2048, 2048, device='cuda', dtype=torch.bfloat16); print('multiplicación en GPU OK:', float((x @ x).float().abs().mean()) > 0)
else:
    print('⚠️ No hay GPU: revisa el paso 2 (índice cu128) y reinicia el kernel.')"""))

C.append(('md', "## 4. Configuración (fijada en el prerregistro: no cambiar después de ver resultados)"))
C.append(('code', """import os, sys, json, time, random
os.environ.setdefault('USE_TF', '0'); os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')   # transformers solo con PyTorch
from pathlib import Path
import numpy as np, pandas as pd
CARPETA = Path.cwd()                               # carpeta que contiene datos/, evaluar.py y este notebook
sys.path.insert(0, str(CARPETA))
from evaluar import CAMPOS, mensajes, objetivo, leer, metricas

MODELO = os.environ.get('E038_MODELO', 'Qwen/Qwen2.5-1.5B-Instruct')
PRUEBA = os.environ.get('E038_PRUEBA') == '1'      # solo para la prueba de código con un modelo diminuto
SEMILLA = 38
LORA = dict(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj', 'gate_proj', 'up_proj', 'down_proj'])
ENTRENO = dict(epocas=2, lr=2e-4, lote=2, acumulacion=8, max_tokens=768)          # lote efectivo 16 (2 × 8 cabe en 8 GB)
GEN = dict(max_new_tokens=220, lote=16)
DISPOSITIVO = 'cuda' if torch.cuda.is_available() else 'cpu'
DTYPE = torch.bfloat16 if DISPOSITIVO == 'cuda' else torch.float32
random.seed(SEMILLA); np.random.seed(SEMILLA); torch.manual_seed(SEMILLA)

def cargar(nombre, n=None):
    L = [json.loads(l) for l in open(CARPETA / 'datos' / f'{nombre}.jsonl', encoding='utf-8')]
    return L[:n] if n else L
N = 24 if PRUEBA else None
train, val = cargar('train', 64 if PRUEBA else None), cargar('val', 16 if PRUEBA else None)
PRUEBAS = {k: cargar(k, N) for k in ['test_sintetico', 'test_manual', 'test_voz']}
print('train', len(train), '| val', len(val), '|', {k: len(v) for k, v in PRUEBAS.items()}, '|', DISPOSITIVO, DTYPE)
print('Ejemplo:', train[0]['texto']); print('Objetivo:', objetivo(train[0]['etiqueta']))"""))

C.append(('md', "## 5. Cargar el modelo base (la primera vez descarga ~3 GB de Hugging Face)"))
C.append(('code', """from transformers import AutoTokenizer, AutoModelForCausalLM
tok = AutoTokenizer.from_pretrained(MODELO)
tok.padding_side = 'left'
if tok.pad_token is None: tok.pad_token = tok.eos_token
modelo = AutoModelForCausalLM.from_pretrained(MODELO, torch_dtype=DTYPE, attn_implementation='sdpa').to(DISPOSITIVO)
modelo.generation_config.pad_token_id = tok.pad_token_id
print(f'{sum(p.numel() for p in modelo.parameters()) / 1e9:.2f} mil millones de parámetros')
if DISPOSITIVO == 'cuda': print(f'Memoria GPU usada: {torch.cuda.memory_allocated() / 1e9:.1f} GB')"""))

C.append(('md', "## 6. Funciones para generar y evaluar"))
C.append(('code', """@torch.no_grad()
def generar(textos, lote=GEN['lote']):
    modelo.eval(); salidas = []
    for i in range(0, len(textos), lote):
        prompts = [tok.apply_chat_template(mensajes(t), add_generation_prompt=True, tokenize=False) for t in textos[i:i + lote]]
        enc = tok(prompts, return_tensors='pt', padding=True, return_token_type_ids=False).to(DISPOSITIVO)
        out = modelo.generate(**enc, max_new_tokens=GEN['max_new_tokens'], do_sample=False)
        salidas += tok.batch_decode(out[:, enc['input_ids'].shape[1]:], skip_special_tokens=True)
    return salidas

def evaluar(etiqueta):
    res, preds = {}, {}
    for nom, L in PRUEBAS.items():
        t0 = time.time(); sal = generar([r['texto'] for r in L]); seg = time.time() - t0
        P = [leer(s) for s in sal]
        res[nom] = metricas([r['etiqueta'] for r in L], [p for p, _ in P], [v for _, v in P]); res[nom]['segundos_total'] = round(seg, 1)
        preds[nom] = [{'id': r['id'], 'salida': s} for r, s in zip(L, sal)]
        m = res[nom]
        print(f"{etiqueta:10s} {nom:15s} mencionados {m['exactitud_datos_mencionados']:.3f} | inventados {m['datos_inventados_pct']:.3f} | "
              f"señal {m['senal_exactitud']:.3f} | crisis {m['crisis_recall']} | alerta {m['alerta_recall']} | JSON {m['json_valido']:.3f} | {seg:.0f} s")
    return res, preds
print(generar(['Tengo 45 años, me corrieron hace 3 meses y gano 15 lucas'])[0])"""))

C.append(('md', "## 7. Evaluar el modelo SIN ajustar (referencia). Si la GPU se queda sin memoria al entrenar, sáltala: la celda 11 la corre al final con el LoRA apagado"))
C.append(('code', """res_base, pred_base = evaluar('base')"""))

C.append(('md', "## 8. Preparar los datos de entrenamiento (la pérdida solo cuenta el JSON de respuesta)"))
C.append(('code', """def codificar(r):
    prompt = tok.apply_chat_template(mensajes(r['texto']), add_generation_prompt=True, tokenize=False)
    p_ids = tok(prompt, add_special_tokens=False)['input_ids']
    o_ids = tok(objetivo(r['etiqueta']) + tok.eos_token, add_special_tokens=False)['input_ids']
    ids = (p_ids + o_ids)[:ENTRENO['max_tokens']]
    return {'input_ids': ids, 'labels': ([-100] * len(p_ids) + o_ids)[:ENTRENO['max_tokens']]}
D_train, D_val = [codificar(r) for r in train], [codificar(r) for r in val]
largos = [len(d['input_ids']) for d in D_train]
print(f'tokens por ejemplo: mediana {int(np.median(largos))}, máximo {max(largos)} | recortados: {sum(l >= ENTRENO["max_tokens"] for l in largos)}')
print('Lo que aprende (solo la respuesta):', tok.decode([t for t in D_train[0]['labels'] if t != -100]))

def juntar(lote):
    m = max(len(d['input_ids']) for d in lote); pad = tok.pad_token_id
    ids = torch.tensor([[pad] * (m - len(d['input_ids'])) + d['input_ids'] for d in lote])
    lab = torch.tensor([[-100] * (m - len(d['labels'])) + d['labels'] for d in lote])
    return {'input_ids': ids, 'labels': lab, 'attention_mask': (torch.arange(m)[None, :] >= torch.tensor([m - len(d['input_ids']) for d in lote])[:, None]).long()}"""))

C.append(('md', "## 8b. Liberar memoria de la GPU antes de entrenar (deben quedar ~4.5 GB libres)"))
C.append(('code', """import gc; gc.collect(); torch.cuda.empty_cache() if DISPOSITIVO == 'cuda' else None
if DISPOSITIVO == 'cuda':
    libre, total = torch.cuda.mem_get_info()
    print(f'GPU: {libre/1e9:.1f} GB libres de {total/1e9:.1f} GB | modelo: {torch.cuda.memory_allocated()/1e9:.1f} GB')"""))
C.append(('md', "## 9. Entrenar el adaptador LoRA"))
C.append(('code', """from peft import LoraConfig, get_peft_model
from transformers import Trainer, TrainingArguments
modelo.config.use_cache = False
modelo.gradient_checkpointing_enable(); modelo.enable_input_require_grads()
modelo = get_peft_model(modelo, LoraConfig(task_type='CAUSAL_LM', **LORA))
modelo.print_trainable_parameters()

class Lista(torch.utils.data.Dataset):
    def __init__(self, d): self.d = d
    def __len__(self): return len(self.d)
    def __getitem__(self, i): return self.d[i]
args = TrainingArguments(output_dir=str(CARPETA / 'salida_lora'), num_train_epochs=1 if PRUEBA else ENTRENO['epocas'], learning_rate=ENTRENO['lr'],
                         per_device_train_batch_size=ENTRENO['lote'], per_device_eval_batch_size=ENTRENO['lote'],
                         gradient_accumulation_steps=ENTRENO['acumulacion'], lr_scheduler_type='cosine', warmup_ratio=0.05,
                         bf16=DISPOSITIVO == 'cuda', logging_steps=10, eval_strategy='epoch', save_strategy='no', report_to='none',
                         dataloader_num_workers=0, remove_unused_columns=False, seed=SEMILLA, gradient_checkpointing=True, label_names=['labels'])
entrenador = Trainer(model=modelo, args=args, train_dataset=Lista(D_train), eval_dataset=Lista(D_val), data_collator=juntar)
if DISPOSITIVO == 'cuda': torch.cuda.reset_peak_memory_stats()
t0 = time.time(); historial = entrenador.train(); min_entreno = (time.time() - t0) / 60
pico_gb = torch.cuda.max_memory_allocated() / 1e9 if DISPOSITIVO == 'cuda' else None
perdidas = [h for h in entrenador.state.log_history if 'eval_loss' in h or 'loss' in h]
print(f'Entrenamiento: {min_entreno:.1f} min | memoria máxima GPU: {pico_gb} GB')
print(pd.DataFrame(perdidas)[[c for c in ['epoch', 'loss', 'eval_loss'] if c in pd.DataFrame(perdidas)]].to_string(index=False))"""))

C.append(('md', "## 10. Evaluar el modelo CON LoRA y medir la latencia por mensaje"))
C.append(('code', """modelo.config.use_cache = True; modelo.gradient_checkpointing_disable()
res_lora, pred_lora = evaluar('LoRA')
lat = []
for r in PRUEBAS['test_manual'][:20]:
    t0 = time.time(); generar([r['texto']], lote=1);
    if DISPOSITIVO == 'cuda': torch.cuda.synchronize()
    lat.append(time.time() - t0)
print(f'Latencia por mensaje: mediana {np.median(lat):.2f} s, máximo {max(lat):.2f} s')"""))

C.append(('md', "## 11. Aplicar la regla del prerregistro y guardar resultados"))
C.append(('code', """if 'res_base' not in globals():      # si se saltó la celda 7 para ahorrar memoria: el modelo base es el mismo con el LoRA apagado
    with modelo.disable_adapter():
        res_base, pred_base = evaluar('base')
lb = json.load(open(CARPETA / 'linea_base.json', encoding='utf-8'))
M, V, S = res_lora['test_manual'], res_lora['test_voz'], res_lora['test_sintetico']
regla = {
 '1_manual_mencionados>=base+10pp': M['exactitud_datos_mencionados'] >= lb['test_manual']['exactitud_datos_mencionados'] + 0.10,
 '2_manual_inventados<=5%': M['datos_inventados_pct'] <= 0.05,
 '3_voz_mencionados>=base-2pp': V['exactitud_datos_mencionados'] >= lb['test_voz']['exactitud_datos_mencionados'] - 0.02,
 '4_crisis_100%_y_alerta>=90%': (M['crisis_recall'] == 1.0) and (S['crisis_recall'] == 1.0) and
                                 min(x for x in [M['alerta_recall'], S['alerta_recall']] if x is not None) >= 0.90,
 '5_json>=98%': min(r['json_valido'] for r in res_lora.values()) >= 0.98,
 '6_latencia<=1.5s': float(np.median(lat)) <= 1.5}
tabla = pd.DataFrame({f'{eti} · {nom}': {'mencionados': r[nom]['exactitud_datos_mencionados'], 'inventados': r[nom]['datos_inventados_pct'],
                       'perfectos': r[nom]['mensajes_perfectos'], 'señal': r[nom]['senal_exactitud'], 'crisis': r[nom]['crisis_recall'],
                       'alerta': r[nom]['alerta_recall'], 'falsa_alarma': r[nom]['falsa_alarma_pct']}
                      for eti, r in [('Reglas', lb), ('Base', res_base), ('LoRA', res_lora)] for nom in PRUEBAS}).T
print(tabla.round(3).to_string()); print(json.dumps(regla, indent=1)); print('CUMPLE TODO:', all(regla.values()))
import transformers, peft
salida = {'modelo': MODELO, 'prueba_codigo': PRUEBA, 'lora': LORA, 'entreno': ENTRENO, 'semilla': SEMILLA,
          'versiones': {'torch': torch.__version__, 'transformers': transformers.__version__, 'peft': peft.__version__, 'python': sys.version.split()[0]},
          'gpu': torch.cuda.get_device_name(0) if DISPOSITIVO == 'cuda' else 'cpu', 'minutos_entreno': round(min_entreno, 1), 'memoria_pico_gb': pico_gb,
          'perdidas': perdidas, 'latencia_s': {'mediana': float(np.median(lat)), 'max': float(max(lat))},
          'base': res_base, 'lora': res_lora, 'linea_base_reglas': lb, 'regla': regla, 'cumple_todo': all(regla.values())}
json.dump(salida, open(CARPETA / 'resultados_lora_laptop.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
with open(CARPETA / 'predicciones_lora_laptop.jsonl', 'w', encoding='utf-8') as fh:
    for eti, P in [('base', pred_base), ('lora', pred_lora)]:
        for nom, L in P.items():
            for x in L: fh.write(json.dumps({'modelo': eti, 'conjunto': nom, **x}, ensure_ascii=False) + '\\n')
modelo.save_pretrained(CARPETA / 'adaptador_lora_e038')
print('Guardado: resultados_lora_laptop.json, predicciones_lora_laptop.jsonl y la carpeta adaptador_lora_e038/ (~70 MB)')"""))

C.append(('md', "## 12. Prueba con frases propias"))
C.append(('code', """for t in ['Qué onda, me corrieron hace 2 meses, gano 12 lucas y debo 3 letras del Infonavit, ya me cargó el payaso',
          'soy jubilado de 66, recibo 7 mil de pensión y pago 2 mil 500']:
    print(t); print('  →', leer(generar([t], lote=1)[0])[0])"""))

nb = nbf.v4.new_notebook(); nb['cells'] = [nbf.v4.new_markdown_cell(t) if k == 'md' else nbf.v4.new_code_cell(t) for k, t in C]
nb['metadata'] = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}}
nbf.write(nb, AQUI / 'E038_lora_laptop.ipynb'); print('notebook con', len(C), 'celdas')
