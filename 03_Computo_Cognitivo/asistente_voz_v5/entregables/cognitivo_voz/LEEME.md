# Asistente de riesgo con voz (Cómputo Cognitivo)

Demo en Streamlit: la persona **habla o escribe**, el sistema **transcribe con Whisper en la computadora**, estima el riesgo con el **modelo oficial v5** (logística calibrada, E037; en el chatbot desde E039), dice qué opción le corresponde (E031) y **contesta por escrito y en voz alta** con gTTS.

Está pensado para personas mayores: letra grande, voz lenta, un resumen hablado corto con una sola recomendación, y la transcripción se puede corregir antes de enviarla.

## Instalar (Windows, una sola vez)
```powershell
cd ruta\a\asistente_voz
python -m venv .venv
.venv\Scripts\activate
pip install -r entregables\cognitivo_voz\requirements_voz.txt
```

## Correr
```powershell
streamlit run entregables\cognitivo_voz\app_voz.py
```
- La primera vez que hablas se descarga el modelo de Whisper ("small", unos 480 MB). Después ya no.
- Chrome pide permiso para usar el micrófono: dale **Permitir**.
- **Si sale el error de versión de scikit-learn al cargar el modelo**, instala la misma versión con la que se guardó: `pip install scikit-learn==1.9.1`.
- **Para usar el modelo anterior (v2)**, antes de correr: `$env:UMA_MODELO="v2"` (PowerShell). Sin esa variable, la app usa el oficial v5.

## Prueba automática (para los informes de Cómputo Cognitivo y HPC)
```powershell
python entregables\cognitivo_voz\prueba_voz.py --equipo laptop_intel_16hilos --modelos base,small
```
- Para medir también la GPU (RTX 5060), agrega `--gpu`. Necesita `python -m pip install nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"` (voz.py agrega sus DLL a la ruta en Windows); si faltan o la GPU no es compatible, Whisper sigue en CPU y la prueba omite la medición de GPU.
- Por cada frase de prueba mide la tasa de error por palabra (WER), si el chatbot extrae los mismos datos que del texto original y cuántas veces más rápido que el tiempo real transcribe Whisper.
- Guarda `resultados_voz_<equipo>.csv`, que es la fuente de las tablas de voz del informe de Alto Rendimiento.

## Privacidad
- **Whisper corre en tu computadora:** el audio no sale del equipo y no se guarda.
- **gTTS usa el servicio de Google:** solo envía el resumen hablado, que no lleva datos personales. Con datos reales conviene cambiarlo por un sintetizador local (pyttsx3 o Piper).
- No digas tu nombre, CURP, NSS ni número de crédito. Si los escribes, el chatbot los borra.
