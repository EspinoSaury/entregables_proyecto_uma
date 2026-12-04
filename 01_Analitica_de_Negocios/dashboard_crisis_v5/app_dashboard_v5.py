"""Informe ejecutivo para directivos: crisis del modelo de riesgo (UCA Analítica de Negocios), cifras v5.
Versión v5 del dashboard entregado (originales/entregados/app_dashboard.py, que no se modifica).
Cifras: experimento E040 (modelo oficial v5, prueba 2022-2024, semilla 42), generadas con construir_datos.py.
Costo: $1,255,808 (tabla de salarios de México 2024 de la clase 13-15), igual que el informe de Analítica.
Archivo único: los resultados ya vienen dentro del código.
Ejecutar:  pip install streamlit pandas plotly   y luego   streamlit run app_dashboard_v5.py
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

GRIS, AZUL, ROJO, VERDE = "#9AA3AD", "#2E6FBA", "#C4504A", "#3B8B5A"

# ---------------------------------------------------------------- Resultados del análisis (E040, v5)
D = {'fotos_prueba': 73751,
 'moras_total': 11157,
 'creditos_prueba': 33239,
 'faltante_ingreso_pct': 29.6,
 'ingresos_cero': 1051,
 'faltante_historial_pct': 18.0,
 'empleo_desactualizado': 6331,
 'perdieron_empleo_y_figuran_empleados': 4052,
 'clasificaciones_invertidas': 4932,
 'alto_a_bajo': 4263,
 'bajo_a_alto': 669,
 'moras_excluidas': 1474,
 'saldo_excluidas_mdp': 697.8,
 'excluidas_bajo_ingreso': 92,
 'excluidas_60_mas': 234,
 'escenarios': {'A. Datos limpios (referencia)': {'AUC': 0.8844864601581321,
                                                  'sensibilidad': 0.8194855247826477,
                                                  'especificidad': 0.8267565581365626,
                                                  'precision': 0.45744734077150145,
                                                  'alertas_pct': 0.2710064948271888,
                                                  'FN_escapan': 2014.0,
                                                  'FP': 10844.0},
                'B. Sistema actual: faltante = 0, datos de junio': {'AUC': 0.8204253277749838,
                                                                    'sensibilidad': 0.6898807923276866,
                                                                    'especificidad': 0.8610729462887817,
                                                                    'precision': 0.46952967730128714,
                                                                    'alertas_pct': 0.22227495220403792,
                                                                    'FN_escapan': 3460.0,
                                                                    'FP': 8696.0},
                'C1. Validación + MICE (empleo aún de junio)': {'AUC': 0.822631014276568,
                                                                'sensibilidad': 0.7165904813121807,
                                                                'especificidad': 0.8275553567434578,
                                                                'precision': 0.4255149289477886,
                                                                'alertas_pct': 0.2547626472861385,
                                                                'FN_escapan': 3162.0,
                                                                'FP': 10794.0},
                'C2. Validación + MICE + empleo actualizado': {'AUC': 0.8844660681334646,
                                                               'sensibilidad': 0.8208299722147531,
                                                               'especificidad': 0.8226028053807074,
                                                               'precision': 0.45197907412891125,
                                                               'alertas_pct': 0.2747352578270125,
                                                               'FN_escapan': 1999.0,
                                                               'FP': 11104.0}},
 'escapes_por_grupo': [{'grupo': 'Ingreso > 2.6 UMA', 'escapan_A': 0.1828, 'escapan_B': 0.3091, 'escapan_C2': 0.1819},
                       {'grupo': 'Ingreso ≤ 2.6 UMA', 'escapan_A': 0.1236, 'escapan_B': 0.3341, 'escapan_C2': 0.1121},
                       {'grupo': '60 años o más', 'escapan_A': 0.1096, 'escapan_B': 0.2121, 'escapan_C2': 0.1063},
                       {'grupo': 'Menos de 60', 'escapan_A': 0.1972, 'escapan_B': 0.3332, 'escapan_C2': 0.1963},
                       {'grupo': 'Hombre', 'escapan_A': 0.1823, 'escapan_B': 0.3122, 'escapan_C2': 0.1812},
                       {'grupo': 'Mujer', 'escapan_A': 0.1783, 'escapan_B': 0.3075, 'escapan_C2': 0.1767}]}
kpi = {k: v for k, v in D.items() if k not in ("escenarios", "escapes_por_grupo")}
NOM = {"A. Datos limpios (referencia)": "Datos limpios", "B. Sistema actual: faltante = 0, datos de junio": "Sistema actual",
       "C1. Validación + MICE (empleo aún de junio)": "Validación + MICE", "C2. Validación + MICE + empleo actualizado": "Corregido"}
esc = pd.DataFrame([{"escenario": NOM[k], **v} for k, v in D["escenarios"].items()]).set_index("escenario")
limpio, actual, corregido = esc.loc["Datos limpios"], esc.loc["Sistema actual"], esc.loc["Corregido"]
ETQ = {"Ingreso ≤ 2.6 UMA": "≤2.6 UMA", "Ingreso > 2.6 UMA": ">2.6 UMA", "60 años o más": "60+", "Menos de 60": "<60",
       "Mujer": "Mujer", "Hombre": "Hombre"}
fn = pd.DataFrame([{"grupo": ETQ[r["grupo"]], "limpio": r["escapan_A"], "deteriorado": r["escapan_B"], "corregido": r["escapan_C2"]}
                   for r in D["escapes_por_grupo"]])

# Costos: tabla "Salarios de Analista de Datos en México 2024" (punto medio del costo empresa, CDMX +10%,
# sector financiero +30%, 168 h al mes). Mismos rubros y horas que el informe; total $1,255,808.
def tarifa(costo_mes):
    return round(costo_mes * 1.10 * 1.30 / 168)
T_ANALISTA, T_TECNICO, T_SEGURIDAD = tarifa(30000), tarifa(50000), tarifa(107000)   # 255, 426, 911
costos = pd.DataFrame([
    ["Corrección", f"Validaciones, MICE, reentrenamiento y cruce del empleo (260 h × ${T_TECNICO})", 260 * T_TECNICO],
    ["Corrección", f"Auditoría de reestructuras, contacto a excluidos y revisión humana (2,033 h × ${T_ANALISTA})", 2033 * T_ANALISTA],
    ["Corrección", "Auditoría externa del modelo (supuesto)", 120000],
    ["Corrección", "Comunicación con deudores (supuesto)", 60000],
    ["Mantenimiento", f"Vigilancia mensual y reentrenamiento trimestral (352 h × ${T_TECNICO})", 352 * T_TECNICO],
    ["Mantenimiento", "Servidores ($3,000 al mes, supuesto)", 36000],
    ["Seguridad", f"Control de accesos, cifrado y bitácoras (80 h × ${T_SEGURIDAD})", 80 * T_SEGURIDAD],
    ["Seguridad", "Respaldos ($2,000 al mes, supuesto)", 24000]], columns=["categoria", "rubro", "costo_mxn"])
costos.loc[len(costos)] = ["Contingencia", "Imprevistos (15%)", round(costos.costo_mxn.sum() * 0.15)]   # total $1,255,808

st.set_page_config(page_title="Crisis del modelo de riesgo", layout="wide")
st.title("Crisis del modelo de riesgo hipotecario")
st.caption(f"Infonavit CDMX · base sintética v5 calibrada a la cartera real de dic-2025 · prueba 2022-2024: "
           f"{kpi['fotos_prueba']:,} cortes anuales de {kpi['creditos_prueba']:,} créditos · Informe ejecutivo para directivos")

# ---------------------------------------------------------------- 1. ¿Qué pasó?
st.header("1. ¿Qué pasó?")
st.markdown(
    f"El modelo dejó de detectar **{int(actual.FN_escapan):,} de {kpi['moras_total']:,}** créditos que cayeron en mora "
    f"(antes {int(limpio.FN_escapan):,}). La causa fueron los datos, no el algoritmo: el ingreso faltante entraba como cero "
    "y el empleo y el salario tenían seis meses de atraso.")
c = st.columns(4)
c[0].metric("Sin dato de ingreso", f"{kpi['faltante_ingreso_pct']:.0f}%",
            help=f"Más en ingresos bajos; además {kpi['faltante_historial_pct']:.0f}% sin historial laboral")
c[1].metric("Ingresos imposibles ($0)", f"{kpi['ingresos_cero']:,}")
c[2].metric("Empleo desactualizado", f"{kpi['empleo_desactualizado']:,}",
            help=f"{kpi['perdieron_empleo_y_figuran_empleados']:,} perdieron el empleo y siguen figurando como empleados")
c[3].metric("Clasificaciones invertidas", f"{kpi['clasificaciones_invertidas']:,}",
            help=f"{kpi['alto_a_bajo']:,} de alto a bajo riesgo y {kpi['bajo_a_alto']:,} de bajo a alto")

c = st.columns(3)
c[0].metric("AUC-ROC", f"{actual.AUC:.3f}", f"{actual.AUC - limpio.AUC:+.3f} vs. datos limpios", delta_color="normal")
c[1].metric("Sensibilidad", f"{actual.sensibilidad:.1%}", f"{(actual.sensibilidad - limpio.sensibilidad) * 100:+.1f} puntos")
c[2].metric("Moras no detectadas", f"{int(actual.FN_escapan):,}", f"{(actual.FN_escapan / limpio.FN_escapan - 1) * 100:+.0f}%",
            delta_color="inverse")

# ---------------------------------------------------------------- 2. ¿Qué se está haciendo?
st.header("2. ¿Qué se está haciendo?")
st.markdown("**Decisión: Opción B con transición.** Se suspenden las recomendaciones automáticas, no el programa: "
            "las solicitudes las revisa una persona mientras se corrigen los datos.")
izq, der = st.columns([1.1, 1])
with izq:
    plan = pd.DataFrame({
        "Acción": ["Suspender recomendaciones automáticas", "Revisión humana de solicitudes",
                   "Auditar las reestructuras aprobadas", "Contactar a los excluidos",
                   "Corregir datos y reentrenar", "Reactivar si cumple criterios"],
        "Inicio": [0, 0, 0, 0, 1, 8], "Semanas": [0.3, 8, 4, 4, 7, 0.3]})
    fig = go.Figure(go.Bar(y=plan["Acción"], x=plan["Semanas"], base=plan["Inicio"], orientation="h",
                           marker_color=[AZUL, GRIS, GRIS, AZUL, GRIS, AZUL],
                           hovertemplate="%{y}: semana %{base} a %{x}<extra></extra>"))
    fig.update_layout(title="Plan de acción (semanas)", height=300, margin=dict(l=10, r=10, t=40, b=10),
                      yaxis=dict(autorange="reversed"), xaxis=dict(title="Semana", range=[0, 9]), plot_bgcolor="white")
    st.plotly_chart(fig, width='stretch')
with der:
    fig = go.Figure()
    nombres = ["Datos limpios", "Sistema actual", "Corregido"]
    for col, color in [("AUC", AZUL), ("sensibilidad", GRIS)]:
        vals = [limpio[col], actual[col], corregido[col]]
        fig.add_bar(name="AUC-ROC" if col == "AUC" else "Sensibilidad", x=nombres, y=vals, marker_color=color,
                    text=[f"{v:.3f}" for v in vals], textposition="outside")
    fig.add_hline(y=0.80, line_dash="dot", line_color=ROJO)
    fig.update_layout(title="La corrección recupera el desempeño (línea roja: meta de sensibilidad 0.80)", barmode="group", height=300,
                      yaxis=dict(range=[0, 1.08]), margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
                      legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width='stretch')
st.markdown(f"**Criterios para reactivar el modelo:** AUC ≥ {limpio.AUC - 0.01:.3f} (la de datos limpios menos 0.01) · sensibilidad ≥ 0.80 · "
            "faltantes < 5% · los grupos vulnerables no quedan peor protegidos que el resto · PSI < 0.10 · empleo verificado en los últimos 30 días.")
with st.expander("Qué tanto ayuda cada corrección"):
    t = esc[["AUC", "sensibilidad", "alertas_pct", "FN_escapan"]].rename(columns={"sensibilidad": "Sensibilidad", "alertas_pct": "Alertas",
                                                                                 "FN_escapan": "Moras no detectadas"})
    st.dataframe(t.style.format({"AUC": "{:.3f}", "Sensibilidad": "{:.1%}", "Alertas": "{:.1%}", "Moras no detectadas": "{:,.0f}"}), width='stretch')
    st.caption("Validar y completar los faltantes (MICE) no basta: la sensibilidad solo vuelve a la meta cuando el empleo se actualiza con la fuente de cotización.")

# ---------------------------------------------------------------- 3. ¿Qué impacto tendrá en los deudores?
st.header("3. ¿Qué impacto tendrá en los deudores?")
izq, der = st.columns([1.3, 1])
with izq:
    orden = ["≤2.6 UMA", ">2.6 UMA", "60+", "<60", "Mujer", "Hombre"]
    f = fn.set_index("grupo").loc[orden].reset_index()
    fig = go.Figure()
    for col, color, nom in [("limpio", GRIS, "Datos limpios"), ("deteriorado", ROJO, "Sistema actual"), ("corregido", AZUL, "Corregido")]:
        fig.add_bar(name=nom, y=f["grupo"], x=f[col] * 100, orientation="h", marker_color=color,
                    text=[f"{v * 100:.0f}%" for v in f[col]], textposition="outside")
    fig.update_layout(title="Moras que el modelo NO detecta, por grupo", barmode="group", height=420,
                      xaxis=dict(title="% de moras no detectadas", range=[0, 45]),
                      yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
                      legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width='stretch')
with der:
    b = fn.set_index("grupo")
    st.metric("Moras que el sistema dejó fuera", f"{kpi['moras_excluidas']:,}",
              help="Con datos limpios se detectaban y con el sistema actual no")
    st.caption(f"Saldo conjunto: {kpi['saldo_excluidas_mdp']:,.1f} millones de pesos")
    st.markdown(f"- Serán **contactadas de forma activa**, primero quienes ganan ≤ 2.6 UMA ({kpi['excluidas_bajo_ingreso']}) "
                f"y quienes tienen 60 años o más ({kpi['excluidas_60_mas']}).\n"
                "- **Nadie pierde una reestructura ya aprobada**; las aprobadas durante la crisis se revisan caso por caso.\n"
                f"- Las familias de ≤ 2.6 UMA son las más afectadas: sus moras no detectadas pasan de {b.loc['≤2.6 UMA', 'limpio']:.0%} "
                f"a {b.loc['≤2.6 UMA', 'deteriorado']:.0%}. Con la corrección bajan a {b.loc['≤2.6 UMA', 'corregido']:.0%}, "
                f"por debajo del resto ({b.loc['>2.6 UMA', 'corregido']:.0%}).")

# ---------------------------------------------------------------- 4. ¿Cuánto costará y quién lo debe pagar?
st.header("4. ¿Cuánto costará y quién lo debe pagar?")
total = round(costos.costo_mxn.sum())
izq, der = st.columns([1.3, 1])
with izq:
    cat = costos.groupby("categoria", sort=False).costo_mxn.sum().reset_index()
    fig = go.Figure(go.Bar(x=cat.costo_mxn / 1000, y=cat.categoria, orientation="h", marker_color=[AZUL, GRIS, GRIS, GRIS],
                           text=[f"${v / 1000:,.0f} mil" for v in cat.costo_mxn], textposition="outside"))
    fig.update_layout(title=f"Costo del primer año: ${total:,.0f} MXN", height=280,
                      xaxis=dict(title="Miles de pesos", range=[0, cat.costo_mxn.max() / 1000 * 1.3]),
                      yaxis=dict(autorange="reversed"), margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white")
    st.plotly_chart(fig, width='stretch')
    with st.expander("Detalle por rubro (personal: tabla de salarios 2024; resto: supuestos)"):
        st.dataframe(costos.assign(costo_mxn=costos.costo_mxn.map("${:,.0f}".format)), hide_index=True, width='stretch')
with der:
    st.metric("Costo frente al saldo en riesgo", f"{total / (kpi['saldo_excluidas_mdp'] * 1e6) * 100:.2f}%")
    st.caption(f"{total / 1e6:.2f} millones de pesos de costo contra {kpi['saldo_excluidas_mdp']:,.1f} millones de saldo de las moras excluidas")
    st.markdown("**Paga la institución financiera**, como dueña del sistema y responsable del tratamiento de los datos.\n"
                "- Corrección: fondo de contingencia operativa.\n"
                "- Mantenimiento y seguridad: presupuesto anual del área de riesgos.\n"
                "- Proveedor de datos: penalizaciones si el retraso fue suyo.\n"
                "- **Ningún costo se traslada a los acreditados.**")

st.divider()
st.caption("Datos sintéticos (base v5, calibrada a la cartera real del Infonavit de dic-2025); el deterioro se simuló con los supuestos del informe "
           "(experimento E040). Costos de personal: tabla Salarios de Analista de Datos en México 2024 (+10% CDMX, +30% sector financiero); "
           "demás rubros: supuestos. Elaborado por el equipo del proyecto prototípico, UNRC.")
