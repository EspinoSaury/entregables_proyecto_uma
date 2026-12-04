D = {
'D1 Modelo de riesgo': (['Precisión medida', 'Interpretabilidad', 'Costo de cómputo', 'Integración', 'Curva de aprendizaje'], [0.25, 0.30, 0.15, 0.15, 0.15], {
  'Regresión logística calibrada': [5, 5, 5, 5, 5],
  'Redes neuronales (MLP, Wide & Deep, stacking)': [5, 2, 3, 3, 3],
  'XGBoost': [5, 3, 4, 4, 4],
  'AutoML (DataRobot)': [5, 2, 1, 3, 4]}),
'D2 Voz a texto': (['Privacidad', 'Precisión', 'Costo', 'Latencia', 'Integración'], [0.30, 0.25, 0.20, 0.10, 0.15], {
  'Whisper small local (CPU o GPU)': [5, 4, 5, 4, 4],
  'Whisper base local': [5, 3, 5, 5, 4],
  'API de transcripción en la nube': [2, 5, 3, 3, 5],
  'Sin voz (solo texto)': [5, 2, 5, 5, 5]}),
'D3 Comprensión del mensaje': (['Control (no inventa cifras)', 'Entiende lenguaje coloquial', 'Costo', 'Privacidad', 'Dependencia de terceros'], [0.30, 0.25, 0.15, 0.15, 0.15], {
  'Reglas de PLN + LLM solo para redactar (actual)': [5, 3, 5, 4, 3],
  'Solo reglas de PLN': [5, 2, 5, 5, 5],
  'LLM por API (Groq/Gemini) extrae y responde': [2, 5, 4, 2, 2],
  'LLM pequeño con LoRA, local': [4, 4, 4, 5, 5]}),
'D4 Texto a voz': (['Privacidad', 'Naturalidad de la voz', 'Costo', 'Facilidad de instalación'], [0.35, 0.30, 0.15, 0.20], {
  'gTTS (servicio de Google)': [2, 4, 5, 5],
  'Sintetizador local (Piper)': [5, 4, 5, 3],
  'Voz del sistema (pyttsx3)': [5, 2, 5, 4]}),
'D5 Interfaz y tablero': (['Facilidad de uso para el usuario', 'Costo', 'Interactividad con el modelo', 'Esfuerzo del equipo', 'Comparte con un enlace'], [0.30, 0.20, 0.20, 0.15, 0.15], {
  'Streamlit': [4, 5, 5, 4, 3],
  'Power BI': [4, 3, 2, 4, 3],
  'Chat en n8n + Netlify': [5, 4, 4, 3, 5],
  'Página HTML (artifact)': [4, 5, 3, 4, 5]}),
}
for k,(cr,w,ops) in D.items():
    assert abs(sum(w)-1)<1e-9
    print(k)
    res=sorted(((sum(a*b for a,b in zip(w,s)),o) for o,s in ops.items()), reverse=True)
    for v,o in res: print(f'  {v:.2f} {o}')
print('--- pesos iguales')
import csv, os
filas=[]
for k,(cr,w,ops) in D.items():
    eq=[1/len(cr)]*len(cr)
    a=sorted(((sum(x*y for x,y in zip(w,s)),o) for o,s in ops.items()), reverse=True)
    b=sorted(((sum(x*y for x,y in zip(eq,s)),o) for o,s in ops.items()), reverse=True)
    print(k, '| ganador con pesos del contexto:', a[0][1], '| con pesos iguales:', b[0][1], f'{b[0][0]:.2f} vs {b[1][0]:.2f} {b[1][1]}')
    for o,s in ops.items():
        filas.append([k,o]+[f'{c} ({p:.0%})={v}' for c,p,v in zip(cr,w,s)]+[round(sum(x*y for x,y in zip(w,s)),2), round(sum(x*y for x,y in zip(eq,s)),2)])
os.makedirs('/mnt/user-data/outputs/proyecto_uma/entregables/matriz_herramientas', exist_ok=True)
with open('/mnt/user-data/outputs/proyecto_uma/entregables/matriz_herramientas/matriz_decision.csv','w',newline='') as f:
    wr=csv.writer(f); wr.writerow(['decision','opcion','c1','c2','c3','c4','c5','ponderado_contexto','ponderado_pesos_iguales'])
    for r in filas: wr.writerow(r[:7] if len(r)==9 else r[:6]+[''] ) if False else wr.writerow(r if len(r)==9 else r[:6]+['']+r[6:])
