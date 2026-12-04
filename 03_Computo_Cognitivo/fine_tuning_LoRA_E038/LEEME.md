# E038 · Fine-tuning LoRA en laptop (Windows + RTX 5060)

Reproduce el ajuste fino de Qwen2.5-1.5B-Instruct con LoRA para extraer los datos del crédito en JSON y lo compara con el extractor actual (reglas), con la regla de `PREREGISTRO.md`.

## 1. Preparar un entorno nuevo
Conviene un entorno aparte del de voz para que no choquen las versiones. En PowerShell, dentro de esta carpeta:
```
python -m venv .venv_lora
.\.venv_lora\Scripts\Activate.ps1
python -m pip install --upgrade pip jupyter ipykernel
```

## 2. Abrir el notebook
Abrir `E038_lora_laptop.ipynb` en VS Code, elegir el kernel `.venv_lora` y correr **una celda a la vez**.
- La celda 2 instala PyTorch con CUDA 12.8 (necesario para la RTX 5060) y las librerías. Después de instalar, **reiniciar el kernel**.
- La celda 5 descarga *Qwen2.5-1.5B-Instruct* (~3 GB) la primera vez.
- El entrenamiento (celda 9) tarda entre 15 y 30 minutos. Con la laptop conectada a la corriente: con batería, la GPU baja su velocidad.

## 3. Qué se obtiene
- `resultados_lora_laptop.json`: todas las métricas, tiempos, memoria y la regla de decisión.
- `predicciones_lora_laptop.jsonl` (opcional): las respuestas del modelo, frase por frase, para revisar errores.
- `adaptador_lora_e038/` (~70 MB): el modelo ajustado.

## Si algo falla
- **`CUDA out of memory`:** cerrar otros programas que usen la GPU (navegador con video, juegos) y volver a correr desde la celda 5.
- **`torch.cuda.is_available()` es False:** reinstalar con la celda 2 y reiniciar el kernel.

## Qué contiene la carpeta
| Archivo | Qué es |
|---|---|
| `E038_lora_laptop.ipynb` | Notebook de entrenamiento y evaluación (se genera con `construir_notebook.py`) |
| `evaluar.py` | Prompt y métricas; es el mismo que se usó para medir la línea base |
| `linea_base.json` | Resultados del extractor actual (reglas) |
| `PREREGISTRO.md`, `PREREGISTRO_E038b.md` | La regla de decisión, escrita antes de entrenar |
| `RESULTADO.md` | Resultados y decisión: extrae bien 90.2% de los datos contra 72.2% de las reglas, pero tarda 5 s por mensaje y no se adopta |
| `resultados_lora_laptop.json`, `resultados_e038b.json` | Resultados medidos |
