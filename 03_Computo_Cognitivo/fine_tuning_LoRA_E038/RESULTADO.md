# E038 — Resultado del fine-tuning con LoRA

**Decisión (regla prerregistrada): NO se adopta tal como está.** Cumple 4 de las 6 condiciones.
- Falla la **4**: no clasifica como «crisis» ninguna de las frases de crisis con redacciones que no vio. Las toma todas como «verificar», es decir, sí las alerta.
- Falla la **6**: tarda 10.7 s por mensaje, contra el máximo de 1.5 s.
- En calidad de extracción mejora mucho al extractor actual.

## Entrenamiento (laptop del usuario)
| | |
|---|---|
| Equipo | RTX 5060 Laptop GPU (8 GB), Windows 11 |
| Versiones | Python 3.13.14 · torch 2.11.0+cu128 · transformers 4.51.3 · peft 0.15.2 |
| Modelo | Qwen2.5-1.5B-Instruct + LoRA (r 16, alfa 32, 7 módulos), bf16 |
| Lote | 1 × 16 de acumulación. Con 2 × 8, la GPU se quedó sin memoria: los logits del vocabulario de 152 mil tokens no cabían |
| Tiempo y memoria | **52.6 min**, pico de **4.84 GB** |
| Pérdida de validación | 0.00035 tras la época 1 y 0.00002 tras la época 2. Es casi cero porque la validación usa las mismas redacciones que el entrenamiento |

## Resultados (datos mencionados bien leídos · datos inventados · señal)
| | Reglas (actual) | Qwen sin ajustar | **Qwen + LoRA** |
|---|---|---|---|
| Frases a mano (42) | 72.2% · 0% · 66.7% | 74.4% · 24.4% · 57.1% | **90.2% · 1.4% · 90.5%** |
| Sintéticas, redacción no vista (500) | 61.3% · 0.1% · 71.8% | 67.9% · 28.5% · 68.8% | **90.3% · 0.3% · 84.0%** |
| Voz real (15) | 93.2% · 0% · 100% | 86.4% · 33.9% · 86.7% | **100% · 0% · 100%** |
| JSON válido | — | 91–100% | **100%** |

## Regla
| Condición | Resultado | ¿Cumple? |
|---|---|---|
| 1. A mano ≥ 82.2% | 90.2% (+18 pp sobre reglas) | ✔ |
| 2. Inventados ≤ 5% | 1.4% | ✔ |
| 3. Voz ≥ 91.2% | 100% | ✔ |
| 4. Crisis 100% y alerta ≥ 90% | Crisis: 0/28 sintéticas y 2/3 a mano. Alerta: 56/57 y 6/6 | ✖ |
| 5. JSON ≥ 98% | 100% | ✔ |
| 6. Latencia ≤ 1.5 s | Mediana 10.7 s | ✖ |

## Errores (revisión frase por frase de `predicciones_lora_laptop.jsonl`)
- **Situación laboral en las sintéticas (58%).** Casi todos los errores son «con empleo formal» dicho con redacciones que no vio, como «estoy dado de alta en el seguro» (101 casos) o «sigo en la misma empresa» (83). Ahí el modelo responde null.
  - Es la señal clara de **sobreajuste a las plantillas** que anticipaba la pérdida casi cero: aprendió frases, no el concepto.
  - En las frases a mano sale 86%.
- **Crisis.** Las 28 frases de crisis no vistas las clasificó como «verificar». Ninguna se quedó sin alerta.
  - De las 57 alertas sintéticas, solo 1 «verificar» terminó como «frustración».
  - Falsas alarmas: 23 de 443 en las sintéticas (5.2%) y 2 de 36 a mano. Las dos a mano son «ya no puedo pagarla» y «me quiero morir de la vergüenza».
- **Frases a mano.** Los errores son casos difíciles:
  - «medio año» y «un año» no los convierte en meses;
  - «me bajaron el sueldo» lo interpreta como desempleo;
  - «ando en ceros» lo lee como saldo de 0;
  - la tarjeta de 15 mil la toma como saldo del crédito;
  - el chofer de Uber queda en null.

## Por qué tarda 10.7 s (lectura de HPC)
- **El tiempo lo domina la generación token por token, que no se puede paralelizar.** Son unos 110 tokens de JSON, cada uno con una pasada completa del modelo (~90 ms por token).
- **En lote rinde 16 veces más.** 500 mensajes tardaron 317 s, unos 0.63 s por mensaje, mientras que uno solo tarda 10.7 s. Que un lote de 16 tarde lo mismo que un mensaje indica que **el costo por paso no es de cómputo**: es de memoria y de lanzar kernels.
- **El LoRA sin fusionar suma pasos a cada token.** Agrega 196 capas pequeñas (7 módulos × 28 capas), cada una con varios kernels adicionales; en Windows el costo de lanzar kernels es alto.
- **Optimizaciones candidatas** (no medidas; requieren otro experimento):
  1. Fusionar el LoRA en los pesos (`merge_and_unload`): mismo resultado matemático, sin capas extra.
  2. Un servidor de inferencia (llama.cpp o vLLM).
  3. Respuesta compacta, solo con los campos no nulos.

## Detección de crisis combinada (análisis descriptivo, no prerregistrado)
| Prueba | Reglas E031 | LoRA | Unión |
|---|---|---|---|
| Sintéticas: alerta en crisis | 28/28 | 28/28 | 28/28 |
| Sintéticas: alerta (crisis + verificar) | 43/57 | 56/57 | **57/57** |
| Sintéticas: falsas alarmas | 0/443 | 23/443 | 23/443 |
| A mano: alerta | 6/6 | 6/6 | 6/6 |

**Advertencia:** las reglas de E031 se escribieron conociendo estas frases de prueba, así que su resultado no es evidencia independiente. El del LoRA sí lo es.

## Qué sigue (propuesta, requiere autorización)
- **E038b (latencia):** fusionar el LoRA y medir la latencia con el mismo protocolo.
- **Si baja de 1.5 s:** proponer un extractor híbrido. El LoRA extrae los datos, y la alerta de crisis es la unión de las reglas y el LoRA.
- **Mejorar la generalización** (situación laboral, crisis) requiere más variedad de redacciones y **un conjunto de prueba nuevo**: los actuales ya se usaron para ver los errores.

---

# E038b — Latencia del LoRA fusionado (resultado)

**Decisión (regla prerregistrada):**
- **Condición 1 (equivalencia): ✔.** El modelo fusionado da los mismos resultados (diferencia ≤ 0.04 pp) y JSON válido al 100%.
- **Condición 2 (latencia ≤ 1.5 s): ✖.** La mediana bajó de **10.7 s a 5.0 s** (2.1 veces más rápido), con un máximo de 10.0 s.
- Por eso la integración al chatbot queda como **trabajo futuro**, y el chatbot sigue con el extractor de reglas.

| Un mensaje a la vez | Sin fusionar (E038) | Fusionado (E038b) |
|---|---|---|
| Latencia mediana | 10.7 s | **5.0 s** |
| Latencia máxima | 13.2 s | 10.0 s |
| Tokens generados (mediana) | — | 95.5 |
| Tokens del prompt (mediana) | — | 535 |
| Velocidad de generación | — | 19.4 tokens/s |

## Rendimiento según el tamaño del lote (32 mensajes, modelo fusionado; para HPC)
| Lote | Segundos | Mensajes/s | Aceleración sobre lote 1 | Memoria pico |
|---|---|---|---|---|
| 1 | 171.6 | 0.19 | 1.0× | 3.16 GB |
| 4 | 62.5 | 0.51 | 2.7× | 3.37 GB |
| 8 | 27.8 | 1.15 | 6.2× | 3.57 GB |
| 16 | 20.8 | 1.54 | 8.3× | 4.02 GB |
| 32 | 18.1 | 1.77 | 9.5× | 4.93 GB |

**Lectura de HPC:**
- **Generar es un trabajo limitado por memoria y por el costo de lanzar kernels, no por cálculo.** Procesar 32 mensajes por paso cuesta casi lo mismo que procesar 1, así que el rendimiento sube 9.5 veces con solo +1.8 GB de memoria.
- **La ganancia se satura después de lote 8–16.** De 16 a 32 solo mejora 15%: la GPU empieza a estar ocupada de verdad.
- **Esto sirve para el uso masivo, no para la conversación.** Para procesar en lote (por ejemplo, 917 mil mensajes) el lote grande es lo correcto: ~1.8 mensajes/s en una laptop. Para una conversación en vivo importa la latencia de un mensaje, y ahí el lote no ayuda.
- **Fusionar el LoRA duplicó la velocidad.** Confirma que las capas sin fusionar (kernels pequeños extra en cada token) eran la mitad del costo.

**Para bajar de 1.5 s (trabajo futuro, sin medir):**
1. Salida compacta, solo con los campos mencionados: ~35 tokens en vez de ~95. Requiere reentrenar.
2. Un servidor de inferencia con cuantización (llama.cpp, GGUF Q4) o vLLM, que suele generar varias veces más tokens por segundo que la generación por defecto de Hugging Face.
3. Reutilizar el caché del prompt de sistema: los 535 tokens de instrucciones son iguales en todos los mensajes.
