# Prueba de CÓDIGO del notebook (no de resultados): crea un Qwen2 diminuto con pesos aleatorios y un tokenizador entrenado aquí,
# y ejecuta todas las celdas de código (menos la de instalación) en CPU con pocos ejemplos.
import json, os, sys, tempfile
os.environ['USE_TF'] = '0'
from pathlib import Path
import nbformat as nbf
AQUI = Path(__file__).resolve().parent
tmp = Path(tempfile.mkdtemp()); mdir = tmp / 'qwen2_diminuto'
from tokenizers import Tokenizer, models, trainers, pre_tokenizers, decoders
from transformers import PreTrainedTokenizerFast, Qwen2Config, Qwen2ForCausalLM
sys.path.insert(0, str(AQUI)); from evaluar import SISTEMA, objetivo
textos = [SISTEMA] + [json.loads(l)['texto'] + ' ' + objetivo(json.loads(l)['etiqueta']) for l in open(AQUI / 'datos/train.jsonl', encoding='utf-8')]
esp = ['<|endoftext|>', '<|im_start|>', '<|im_end|>']
t = Tokenizer(models.BPE()); t.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False); t.decoder = decoders.ByteLevel()
t.train_from_iterator(textos, trainers.BpeTrainer(vocab_size=3000, special_tokens=esp, initial_alphabet=pre_tokenizers.ByteLevel.alphabet()))
tok = PreTrainedTokenizerFast(tokenizer_object=t, eos_token='<|im_end|>', pad_token='<|endoftext|>', additional_special_tokens=esp[1:])
tok.chat_template = ("{% for m in messages %}{{'<|im_start|>' + m['role'] + '\n' + m['content'] + '<|im_end|>' + '\n'}}{% endfor %}"
                     "{% if add_generation_prompt %}{{'<|im_start|>assistant\n'}}{% endif %}")
tok.save_pretrained(mdir)
cfg = Qwen2Config(vocab_size=len(tok), hidden_size=64, intermediate_size=128, num_hidden_layers=2, num_attention_heads=4, num_key_value_heads=2,
                  max_position_embeddings=2048, eos_token_id=tok.eos_token_id, pad_token_id=tok.pad_token_id, tie_word_embeddings=True)
Qwen2ForCausalLM(cfg).save_pretrained(mdir)

os.environ['E038_MODELO'] = str(mdir); os.environ['E038_PRUEBA'] = '1'
# El notebook espera linea_base.json junto a él (en el paquete para la laptop se copia ahí)
(AQUI / 'linea_base.json').write_text((AQUI.parents[1] / 'resultados/E038_lora_extractor/linea_base.json').read_text(encoding='utf-8'), encoding='utf-8')
os.chdir(AQUI)
nb = nbf.read(AQUI / 'E038_lora_laptop.ipynb', as_version=4); g = {}
for i, c in enumerate(nb.cells):
    if c.cell_type != 'code' or '%pip' in c.source: continue
    print(f'\n===== celda {i} =====', flush=True); exec(compile(c.source, f'celda_{i}', 'exec'), g)
print('\n✅ Todas las celdas corrieron. cumple_todo (sin sentido con modelo aleatorio):', g['salida']['cumple_todo'])
