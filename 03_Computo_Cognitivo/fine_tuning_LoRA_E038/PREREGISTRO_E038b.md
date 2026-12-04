# E038b — Latencia del LoRA fusionado (prerregistro)

Escrito ANTES de medir. Fecha: 23-nov-2026. Autorizado por el usuario («Dámelo»). **No cambia la decisión de E038**: es un experimento aparte.

## Hipótesis
Los 10.7 s por mensaje de E038 vienen de dos cosas:
- la generación token por token, que no se puede paralelizar;
- las 196 capas LoRA sin fusionar, que suman varios kernels pequeños a cada token. En Windows lanzar cada kernel cuesta caro.

Al fusionar el LoRA dentro de los pesos (`merge_and_unload`), el resultado es matemáticamente igual (salvo redondeo en bf16) y desaparecen esas capas.

## Protocolo (el mismo de E038)
- **Equipo:** el mismo, la RTX 5060 Laptop.
- **Modelo:** el adaptador `adaptador_lora_e038` fusionado con Qwen2.5-1.5B-Instruct, en bf16.
- **Latencia:** las primeras 20 frases a mano, de una en una, con decodificación codiciosa.
  - Se descartan 2 llamadas de calentamiento.
  - Se reporta la mediana, el máximo y los tokens por segundo.
- **Equivalencia:** se vuelven a evaluar las 3 pruebas con el modelo fusionado.
- **Descriptivo para HPC (no decide):** rendimiento con lotes de 1, 4, 8, 16 y 32 mensajes sobre las primeras 32 frases sintéticas.

## Regla
1. **Equivalencia:** en cada prueba, «datos mencionados bien leídos» del modelo fusionado difiere en ≤ 1 pp del modelo sin fusionar (E038), y el JSON válido sigue ≥ 98%.
2. **Latencia:** mediana ≤ **1.5 s** por mensaje.

- **Si cumple 1 y 2:** se propone el extractor híbrido. El LoRA fusionado extrae los datos, y la alerta de crisis es la unión de las reglas de E031 y el LoRA. Se propone sin cambiar el chatbot hasta que el usuario lo autorice.
- **Si cumple 1 pero no 2:** se reporta la latencia lograda, y la integración queda como trabajo futuro, con salida compacta o con un servidor de inferencia.
- **Si falla 1:** el fusionado no es equivalente y no se usa.
