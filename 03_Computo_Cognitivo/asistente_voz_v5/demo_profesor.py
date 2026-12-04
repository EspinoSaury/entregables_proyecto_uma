# Demostración para la revisión: el texto se interpreta, pero el número SIEMPRE lo calcula el modelo v5.
# Uso:  python demo_profesor.py
import os, sys
from pathlib import Path
R = Path(__file__).resolve().parent
os.environ['UMA_MODELO'] = 'v5'
sys.path.insert(0, str(R / 'experimentos/E031_chatbot_prescriptivo'))
from motor_e031 import extraer, responder
casos = [
  ("Con empleo, sin atrasos", "Tengo 40 años, tengo empleo formal, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, voy al corriente"),
  ("Mismo caso, SIN empleo",   "Tengo 40 años, me despidieron hace 3 meses, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, voy al corriente"),
  ("Mismo caso, 2 atrasos",    "Tengo 40 años, tengo empleo formal, gano 15 mil, pago 3 mil, mi crédito es de 2019 en pesos con pago fijo, debo 2 mensualidades"),
]
for titulo, msg in casos:
    datos = extraer(msg)
    print('=' * 90); print(titulo); print('Mensaje :', msg); print('Extraído:', datos)
    texto, _ = responder(datos, msg)
    linea = next(l for l in texto.splitlines() if 'de cada 100' in l)
    print('Respuesta (línea con el número):', linea[:300])
