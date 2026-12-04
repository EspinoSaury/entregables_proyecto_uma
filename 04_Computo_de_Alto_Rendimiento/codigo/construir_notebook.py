# Construye HPC_componente_cognitivo.ipynb (celda por celda) a partir de este guion.
import nbformat as nbf
nb = nbf.v4.new_notebook(); C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s.strip()))
code = lambda s: C.append(nbf.v4.new_code_cell(s.strip()))

md("""
# Cómputo de Alto Rendimiento — Escalabilidad del componente de Cómputo Cognitivo
**Incidente crítico UCA Cómputo de Alto Rendimiento** · Proyecto «Ciencia de datos para la gestión del riesgo en carteras hipotecarias indexadas a UMAs» · Equipo 801 (UNRC)

**Qué pide el incidente:** identificar las etapas del componente inteligente con más requerimiento de cómputo, elegir la estrategia de alto rendimiento, **demostrar con métricas** que mejora el procesamiento (secuencial contra paralelo) y reflexionar sobre beneficios, limitaciones, **costos** y mejoras.

**Componente que se escala:** el asistente de riesgo hipotecario (Cómputo Cognitivo). Para cada crédito calcula la probabilidad calibrada de caer en cartera vencida en 12 meses, su **nivel de confianza** con un conjunto de 30 modelos bootstrap, la **explicación** (contribuciones tipo SHAP) y los **casos parecidos**. Base sintética oficial **v2** (Infonavit CDMX 2017–2025). *Datos sintéticos: los tiempos describen el componente, no la operación real del Infonavit.*

| Etapa | Qué hace | Tipo de paralelismo (Flynn) |
|---|---|---|
| **E1** | Entrenar los 30 modelos bootstrap del nivel de confianza | Tareas independientes → MIMD con procesos |
| **E2** | Puntuar toda la cartera (probabilidad + intervalo + explicación) | SISD (bucle) → SIMD (vectorizado) → MIMD (bloques en procesos) |
| **E3** | Buscar casos parecidos en la referencia | SISD (bucle) → SIMD (agrupación vectorizada) |
""")
code("""
import os, sys, json
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path.cwd()))
import hpc_bench as hb, hpc_analisis as ha
from IPython.display import Image, display
pd.set_option('display.width', 200); pd.set_option('display.max_columns', 20)
print(hb.info_equipo())
""")
md("""
## 1. Ejecutar el benchmark
Corre las tres etapas con P = 1, 2, 4, 6, 8, 12 procesos (hasta los núcleos lógicos del equipo) y guarda `resultados/resultados_<equipo>.csv`.
Cada versión paralela se **verifica contra la secuencial** (`np.allclose`): solo cambia el tiempo, nunca el resultado.

- En una laptop de 12–16 hilos tarda unos 3–5 minutos. Cambia `EQUIPO` por un nombre único.
- `DATOS` es la ruta a `fotos_anuales_infonavit_v2.csv` de la base oficial.
- Para una prueba de 15 segundos agrega `--rapido`.
""")
code("""
EQUIPO = 'laptop_equipo'          # p. ej. 'laptop_equipo', 'colab'
DATOS = '../../originales/trabajo/v2/s_v2/fotos_anuales_infonavit_v2.csv'
EJECUTAR = False                  # True para medir en ESTE equipo (los resultados del contenedor ya están en resultados/)
if EJECUTAR:
    !python hpc_ejecutar.py --datos "{DATOS}" --equipo {EQUIPO}
""")
md("## 2. Resultados crudos")
code("""
R = ha.cargar_resultados()
EQ = 'laptop_intel_16hilos'          # equipo principal del informe; el contenedor de 2 núcleos queda como comparación
print('Equipos medidos:', R.equipo.unique().tolist())
print(R[R.equipo == EQ][['sistema', 'procesador', 'nucleos_logicos']].iloc[0].to_dict())
print('Verificaciones (resultado paralelo = secuencial):', R[R.equipo == EQ].verificaciones.iloc[0])
R[R.equipo == EQ][['etapa', 'version', 'P', 'N', 'segundos']]
""")
md("""
El equipo principal es una laptop Windows 11 con **Intel Core i7-13620H** (13ª generación, híbrido): 6 núcleos de rendimiento **P** con 2 hilos cada uno + 4 núcleos de eficiencia **E** de 1 hilo = 10 núcleos y 16 hilos; 16 GB de RAM y GPU NVIDIA RTX 5060 de 8 GB (no usada en esta prueba). Las cuatro verificaciones salieron `True`: con 1 o con 16 procesos el resultado es el mismo.
""")
md("""
## 3. Métricas de escalamiento fuerte (problema fijo, Amdahl)
Con las fórmulas de la UCA:

- Speedup $S(P)=T(1)/T(P)$ · Eficiencia $E(P)=S/P$ (buena si $E>0.70$; mala si $E<0.50$)
- Sobrecosto $T_O(P)=P\\,T(P)-T(1)$ · Costo paralelo $C(P)=P\\,T(P)$
- Fracción serial medida (Amdahl inverso) $f=\\dfrac{1/S-1/P}{1-1/P}$; además se ajusta una sola $f$ a todos los puntos por mínimos cuadrados.
""")
code("""
versiones = [('E1_ensamble_bootstrap', 'procesos'), ('E1_ensamble_bootstrap', 'procesos_optimizado'),
             ('E2_puntuar_fuerte', 'c_vectorizado+procesos'), ('E2_puntuar_fuerte', 'd_numpy_optimizado+procesos')]
M = pd.concat([ha.metricas_escalamiento(R, e, v) for e, v in versiones])
ML = M[M.equipo == EQ]
print({v: round(ha.f_ajustada(ML[ML.version == v]), 3) for _, v in versiones[1:]})
ML.drop(columns=['equipo', 'nucleos_logicos']).round(3)
""")
code("""
ha.fig_fuerte([ML[ML.version == 'c_vectorizado+procesos'], ML[ML.version == 'd_numpy_optimizado+procesos'], ML[ML.version == 'procesos_optimizado']],
              'resultados/fig_fuerte_laptop.png', 'Escalamiento fuerte en la laptop (i7-13620H, 16 hilos)')
display(Image('resultados/fig_fuerte_laptop.png'))
""")
md("""
**Lectura.**

1. **El paralelismo paga cuando cada proceso tiene trabajo pesado.** La versión con scikit-learn (24 s en serie) llega a S = 4.9 con 8 procesos (E = 0.62, f ≈ 0.09).
2. **Sobre código ya optimizado, paga poco.** El núcleo NumPy tarda 4.1 s en serie y con 8 procesos baja a 2.2 s (S = 1.9, E = 0.23). Crear procesos en Windows, repartir 917 mil filas y juntar los resultados cuesta casi lo mismo que el cálculo. Lo mismo en E1 (S = 1.2): entrenar 30 modelos pequeños es poco trabajo frente al sobrecosto.
3. **El E1 ingenuo es la lección de la UCA:** serializar los datos a cada proceso lo hizo 3.5 veces más lento (4.9 s → 17 s), con cualquier número de procesos.
4. **P = 12 es más lento que P = 8 en todas las versiones.** El i7-13620H tiene 6 núcleos P (12 hilos) y 4 núcleos E. Con 8 procesos, el sistema puede dar casi un núcleo P completo a cada uno. Con 12, varios procesos comparten un núcleo P (dos hilos del mismo núcleo) o caen en núcleos E más lentos. Como los bloques son iguales, el tiempo total es el del bloque más lento (**desbalance de carga**). Con 16 todos los hilos están ocupados y el reparto vuelve a emparejarse.
""")
md("## 4. Mismo resultado, tres arquitecturas (SISD → SIMD → MIMD)")
code("""
N = ha.niveles_arquitectura(R); NL = N[N.equipo == EQ]; display(N.round(4))
ha.fig_niveles(NL, 'resultados/fig_arquitecturas.png'); display(Image('resultados/fig_arquitecturas.png'))
b = NL[NL.nivel.str.startswith('SISD')].horas_por_millon.min(); m = NL[NL.nivel.str.startswith('MIMD')].horas_por_millon.min()
print(f'Puntuar 917 mil créditos en la laptop: bucle ≈ {b*0.917:,.1f} h  →  NumPy + procesos ≈ {m*0.917*3600:,.1f} s  (aceleración ≈ {b/m:,.0f}×)')
""")
md("""
## 5. Escalamiento débil: el techo de memoria (Gustafson y roofline)
La cartera crece con los procesos (100 mil créditos por proceso). Si el cómputo fuera el límite, el rendimiento (créditos por segundo) crecería proporcional a P.
""")
code("""
Rend = ha.rendimiento_debil(R, EQ); display(Rend.round(3))
ha.fig_rendimiento(Rend, 'resultados/fig_rendimiento.png'); display(Image('resultados/fig_rendimiento.png'))
""")
md("""
El rendimiento sube hasta unos 6–8 procesos y luego se aplana, cerca de 1.3 millones de créditos por segundo. Multiplicar 30 modelos por 917 mil filas mueve muchos datos y hace pocas operaciones por byte. Es un núcleo **limitado por memoria** (modelo roofline, Arquitecturas Paralelas I): todos los núcleos comparten el mismo bus de RAM (UMA), y al llenarlo, más núcleos no ayudan. Escalar más exige **más memoria independiente**, o sea más máquinas (scale-out), no una máquina con más núcleos.
""")
md("""
## 6. ¿Hasta dónde escalar y seguir siendo rentable? (fórmulas del notebook *Leyes de Escalabilidad*)
**Carga de trabajo:** simular alternativas de reestructuración (Producto 2), es decir, re-puntuar los 917 mil casos bajo **1,000 escenarios** de conversión UMA → pesos, inflación y plazo. Los escenarios son independientes: cada proceso toma escenarios completos, igual que en la prueba débil.

- Tiempo con P procesos: $T(P)=T_1/S_{medido}(P)$, con el speedup medido arriba, sin suponer Amdahl.
- Costo de cómputo: $P\\cdot T(P)\\cdot$ precio por vCPU-hora (c7i: USD 0.357/h por 8 vCPU, caso FinTech de clase).
- Costo de espera: $w\\cdot T(P)$, el valor del tiempo del equipo que espera. La clase lo resume así: *el ROI del paralelismo no es solo tiempo de cómputo*.
""")
code("""
t1 = 1000 * 917_000 / Rend.creditos_por_s.iloc[0] / 3600
print(f'T1 (1 proceso) para 1,000 escenarios × 917 mil créditos: {t1*60:.0f} min')
W_HORA = 20
D = ha.costo_medido(t1, Rend, W_HORA); display(D.round(3))
ha.fig_costo(D, 'resultados/fig_costo.png', f'Costo por corrida de 1,000 escenarios en una máquina (w = USD {W_HORA}/h)'); display(Image('resultados/fig_costo.png'))
""")
md("""
En una sola máquina casi toda la ganancia llega con 6 procesos: la corrida baja de 50 a 14 minutos. Con 12 apenas baja a 11.6 minutos (el mínimo de costo total), pero con eficiencia de 0.36: se pagan núcleos que esperan a la memoria. **Recomendación para la laptop: 6 procesos** (E ≈ 0.60, el mejor equilibrio medido).
""")
md("""
### Scale-up contra scale-out (caso FinTech de la clase, adaptado al proyecto)
Como el límite es la memoria, escalar hacia arriba (una instancia de 32 vCPU con el mismo bus) aporta poco. Escalar hacia afuera (varias instancias de 8 vCPU, cada una con su memoria) multiplica el rendimiento, porque los escenarios no se comunican entre sí.
*Supuesto: cada nodo rinde como la laptop con 8 procesos; un servidor real puede tener más canales de memoria.*
""")
code("""
S8 = float(Rend[Rend.P == 8].S_rendimiento.iloc[0])
H = ha.escala_horizontal(t1, S8, 8, W_HORA); display(H.round(3))
t_cred = 1 / Rend.creditos_por_s.iloc[0]
print(f'Puntuación diaria (sin escenarios): 45 mil = {45_000*t_cred:.2f} s · 917 mil = {917_000*t_cred:.1f} s · ~5.5 M nacional = {5.5e6*t_cred:.0f} s con 1 proceso')
""")
md("""
## 7. Conclusiones
*Cifras de la laptop i7-13620H (16 hilos); el contenedor de 2 núcleos queda como comparación.*

1. **El mayor beneficio vino de vectorizar (SIMD), no de agregar núcleos.** Puntuar crédito por crédito, como responde el chatbot, tomaría unas 25 horas para los 917 mil casos (extrapolado de 300 créditos; esa ruta atiende a una persona a la vez y no se optimizó). La carga mensual usa la versión en lote: 24.9 s con scikit-learn, 4.1 s con el núcleo NumPy en un proceso y 2.2 s con 8 procesos, con el mismo resultado verificado.
2. **El paralelismo con procesos paga cuando hay trabajo pesado por proceso** (scikit-learn: S = 4.9 con 8 procesos). Sobre código ya optimizado aporta menos de 2×: el sobrecosto de crear procesos y mover datos pesa tanto como el cálculo.
3. **Comunicar mal anula el paralelismo** (E1 ingenuo, 3.5 veces más lento), y **repartir mal en un CPU híbrido también** (P = 12 más lento que P = 8). Hay que medir, no suponer.
4. **El límite real es la memoria.** El rendimiento se satura cerca de 1.3 M créditos/s con 6–8 procesos. Para crecer conviene más máquinas (scale-out), no más núcleos en una.
5. **Costo:** la puntuación diaria, incluso a escala nacional, toma segundos en la laptop; no se necesita nube. El paralelismo se justifica en la simulación de 1,000 escenarios: con 6–8 procesos la corrida baja de unos 50 a unos 13 minutos sin costo extra. En la nube, repartir entre 4 instancias pequeñas cuesta lo mismo en cómputo (unos 8 centavos de dólar por corrida) y termina en 3 minutos en vez de 13.
6. **Limitaciones:** datos sintéticos; la cartera de 917 mil se formó replicando la base CDMX; una sola repetición por medición en la laptop (ruido de pocos décimos de segundo); precios del caso de clase.
7. **Siguiente cuello de botella:** el reconocimiento de voz (Whisper) del asistente y las redes neuronales del modelo. Ahí la GPU y la concurrencia (`asyncio` para atender varias consultas al LLM a la vez) sí cambian la escala.
""")
nb['cells'] = C
nb['metadata'] = {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}, 'language_info': {'name': 'python'}}
nbf.write(nb, 'HPC_componente_cognitivo.ipynb'); print('ok', len(C), 'celdas')
