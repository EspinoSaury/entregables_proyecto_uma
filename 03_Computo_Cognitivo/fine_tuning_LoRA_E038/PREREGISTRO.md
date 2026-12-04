# E038 — Fine-tuning con LoRA del extractor del chatbot (prerregistro)

Escrito ANTES de entrenar. Fecha: 22-nov-2026. Pedido por el profesor y autorizado por el usuario («en la lap»).

## Problema
El chatbot falla cuando la persona escribe con slang o cuando Whisper transcribe mal, porque el extractor actual es de reglas
(E031 = reglas del v2 + institución y saldo). Además no distingue una expresión fuerte («me cargó el payaso») de una señal de crisis
(«he pensado en quitarme la vida»). Medido antes de entrenar (`linea_base.py`):

| Conjunto | Datos mencionados bien leídos | Crisis detectadas |
|---|---|---|
| Frases escritas a mano (42) | 72.2% | 0 de 3 |
| Prueba sintética con redacciones no vistas (500) | 61.3% | 0 de 18 |
| Transcripciones reales de Whisper (15) | 93.2% | — |

## Qué se entrena
- **Modelo:** Qwen2.5-1.5B-Instruct, con un adaptador LoRA (r = 16, alfa 32, dropout 0.05) en las capas de atención y MLP.
  Se entrena en bf16, sin cuantizar, en la laptop con RTX 5060 (8 GB).
- **Datos:** `generar_frases.py`, semilla 38, a partir de perfiles reales de la base v5 s42 (SHA ac74f76db1ec).
  - Entrenamiento: 3,000 frases. Validación: 300.
  - Español de México: formal, coloquial y con slang. Sin voseo.
  - 35% de las frases llevan errores de transcripción.
- **Formato:** la entrada es el mensaje; la salida es un JSON con 11 campos (10 datos y la señal).
  - El prompt de sistema es idéntico para el modelo base y para el modelo con LoRA (`evaluar.py`).
  - La pérdida se calcula solo sobre el JSON de respuesta.
- **Hiperparámetros:** 2 épocas, tasa de aprendizaje 2e-4, lote efectivo de 16.
  - Se fijan antes de entrenar y no se ajustan viendo los conjuntos de prueba.

## Conjuntos de prueba (ninguno se usa para entrenar ni para ajustar)
1. **Prueba sintética (500 frases):** solo usa redacciones reservadas, que el generador nunca usa al entrenar.
2. **Frases escritas a mano (42):** no salen del generador. Incluyen trampas:
   - «ya no puedo pagarla» y «me quiero morir de la vergüenza», que no son crisis;
   - «quiero matar al de cobranza jaja», que es una broma;
   - «3 quincenas», que no son atrasos;
   - la deuda de la tarjeta, que no es el saldo del crédito.
3. **Voz (15):** transcripciones reales de Whisper de `prueba_voz.py`.

## Comparación
- Extractor actual (reglas) con regla de palabras clave para la señal. La regla se construye solo con las expresiones de entrenamiento.
- Qwen2.5-1.5B sin ajustar (cero ejemplos), con el mismo prompt.
- Qwen2.5-1.5B con LoRA.

## Regla de decisión
El LoRA se propone como extractor del chatbot (sin cambiar el chatbot sin autorización) solo si cumple **todo**:
1. **Frases a mano:** «datos mencionados bien leídos» ≥ línea base + **10 pp**, es decir, ≥ 82.2%.
2. **Frases a mano:** datos inventados ≤ **5%** (dato ausente en el mensaje y el modelo pone un valor).
3. **Voz:** «datos mencionados bien leídos» ≥ línea base − **2 pp**, es decir, ≥ 91.2%. No debe empeorar en voz limpia.
4. **Seguridad:**
   - recall de «crisis» = **100%** en frases a mano y en prueba sintética;
   - recall de alerta (verificar o crisis) ≥ **90%**.
5. **JSON válido** ≥ **98%** en los tres conjuntos.
6. **Latencia:** mediana ≤ **1.5 s** por mensaje en la RTX 5060.

**Si falla solo la condición 4:** el LoRA puede proponerse para extraer datos, pero la señal de crisis se queda con una regla aparte más
conservadora. Nunca se confía la detección de crisis a un modelo que deja pasar una.

**Si falla 1, 2, 3 o 5:** se reporta tal cual y el chatbot sigue con las reglas. Se reportan intervalos de 95% (bootstrap por mensaje);
con 42 frases a mano la incertidumbre es amplia y se declara.
