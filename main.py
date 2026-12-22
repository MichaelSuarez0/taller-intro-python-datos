"""
================================================================================
 DASHBOARD DE GASTOS — TODO EN UNA SOLA PÁGINA
================================================================================
El script está dividido en grandes bloques, separados visualmente con
st.divider(), de lo más simple a lo más avanzado:

  0. Configuración de la página
  1. Texto y títulos
  2. Carga de datos
  3. Estadística descriptiva (KPI cards: media, moda, desviación)
  4. Preguntas de negocio (rankings, join contra presupuesto)
  5. Dashboard interactivo (filtros + gráficos + descarga de CSV)

Cómo correrlo:
    streamlit run sesiones/sesion_3/dashboard.py

Streamlit no es un script normal: cada vez que alguien interactúa con un
widget, Streamlit vuelve a ejecutar TODO el archivo de arriba hacia abajo.
Por eso el orden del código = el orden en que aparece en pantalla, y por eso
usamos @st.cache_data para no releer los CSV en cada interacción.

NOTA SOBRE POLARS: evitamos la indexación con corchetes (`df["Columna"]`).
En su lugar usamos siempre `.select(pl.col("Columna"))`, que es más
explícito y es la forma recomendada de trabajar con polars.
================================================================================
"""

import polars as pl
import streamlit as st
from config import DATA_PROCESSED

# ==============================================================================
# PASO 0: CONFIGURACIÓN DE LA PÁGINA
# ------------------------------------------------------------------------------
# Método: st.set_page_config()
# ==============================================================================
# DEBE ser el primer comando de Streamlit que se ejecuta en el script (antes
# de cualquier otro st.algo()). Configura el título de la pestaña del
# navegador, el ícono, y si el layout usa todo el ancho ("wide") o queda
# centrado ("centered").
st.set_page_config(
    page_title="Dashboard de Gastos",
    page_icon="💸",
    layout="wide",
)

# A cambiarlo:
# st.set_page_config(
#     page_title="Dashboard de Gastos",
#     page_icon="💸",
#     layout="wide",
# )

# ==============================================================================
# PASO 1: TEXTO Y TÍTULOS
# ------------------------------------------------------------------------------
# Métodos: st.title() / st.header() / st.subheader() / st.markdown()
# ==============================================================================
# Streamlit tiene varios niveles de texto, del más grande al más chico:
#   st.title()     -> título principal de la página (como un <h1>)
#   st.header()    -> encabezado de sección (como un <h2>)
#   st.subheader()  -> subtítulo (como un <h3>)
#   st.markdown()   -> texto libre en formato Markdown (admite **negrita**,
#                      *cursiva*, listas, etc.)
st.title("💸 Dashboard de Gastos")
st.subheader("Explora tus gastos por categoría y mes, y compara contra tu presupuesto.")
st.markdown("Este dashboard fue construido con **Streamlit + Polars.**")

# st.title("")
# st.header("")
# st.subheader("")
# st.markdown("")


# ==============================================================================
# PASO 2: CARGA DE DATOS (con caché)
# ------------------------------------------------------------------------------
# Métodos: @st.cache_data / pl.read_csv()
# ==============================================================================
# @st.cache_data le dice a Streamlit: "guarda el resultado de esta función en
# memoria en lugar de volverla a ejecutar en cada interacción.
# Es clave para no releer los CSV cada vez que haya cambios en la página.
@st.cache_data
def cargar_datos():
    gastos = pl.read_csv(DATA_PROCESSED / "gastos.csv", try_parse_dates=True)
    presupuesto = pl.read_csv(DATA_PROCESSED / "presupuesto.csv")
    return gastos, presupuesto


GASTOS, PRESUPUESTO = cargar_datos()


st.divider()

# ==============================================================================
# PASO 3: ESTADÍSTICA DESCRIPTIVA (KPI cards: media, moda, desviación)
# ------------------------------------------------------------------------------
# Métodos (polars): pl.col().mean() / .mode() / .std()
# Métodos (streamlit): st.columns() / st.metric()
# ==============================================================================
# .mean()  -> promedio
# .mode()  -> el valor que más se repite (puede haber empates, por eso
#             usamos .first() para quedarnos con uno solo)
# .std()   -> desviación estándar: qué tan dispersos están los montos
#             respecto al promedio
st.header("📐 Estadística descriptiva")

col1, col2, col3 = st.columns(3)

promedio_gasto = GASTOS.select(pl.col("Monto").mean()).item()
moda_categoria = GASTOS.select(pl.col("Categoría").mode().first()).item()
desviacion_gasto = GASTOS.select(pl.col("Monto").std()).item()

with col1:
    st.metric("Gasto promedio", f"S/ {promedio_gasto:,.2f}")
with col2:
    st.metric("Categoría más frecuente", moda_categoria)
with col3:
    st.metric("Desviación estándar", f"S/ {desviacion_gasto:,.2f}")

st.divider()


# ==============================================================================
# PASO 4: PREGUNTAS DE NEGOCIO
# ==============================================================================
# Nota: las preguntas que dependen de UN MES en particular (por ejemplo,
# "¿en qué categoría gasté más ESTE mes?") no van acá. Esas se responden
# con los filtros del Dashboard interactivo del paso 5 (filtrando por mes).
st.header("❓ Preguntas de negocio")

# ---- 1. ¿En qué categoría gasté más dinero? (ranking) ----------------------
# Métodos: .group_by() / .agg() / .sort() / st.dataframe() / st.bar_chart()

st.subheader("1. ¿En qué categoría gasté más dinero?")

monto_por_categoria = (
    GASTOS.group_by("Categoría")
    .agg(pl.col("Monto").sum().alias("Monto"))
    .sort("Monto", descending=True)
)

col_izq, col_der = st.columns(2)
with col_izq:
    # Streamlit entiende DataFrames de polars directamente: no hace falta
    # pasar por pandas ni por .set_index().
    st.dataframe(monto_por_categoria, width="stretch")
with col_der:
    # x / y reemplazan al .set_index() que se usaría con pandas.
    st.bar_chart(monto_por_categoria, x="Categoría", y="Monto")

st.divider()

# ---- 2. ¿En qué mes gasté más dinero? (ranking) ----------------------------
# Métodos: .group_by() / .agg() / .sort()
#
# Igual que la pregunta 1, pero agrupando por "Mes" en vez de "Categoría".
st.subheader("2. ¿En qué mes gasté más dinero?")

monto_por_mes = (
    GASTOS.group_by("Mes")
    .agg(pl.col("Monto").sum().alias("Monto"))
    .sort("Monto", descending=True)
)
st.dataframe(monto_por_mes, width="stretch")

st.divider()

# ---- 3. ¿Qué % de mis gastos son "por amor" vs normales? -------------------
# Métodos: .group_by() / .agg() / .with_columns() / .iter_rows()
#
# Primero sumamos el Monto agrupado por "Amor" (0 o 1). Después dividimos
# cada grupo entre el total general y multiplicamos por 100 para tener un
# porcentaje. .with_columns() agrega esa nueva columna calculada al DataFrame.
st.subheader("3. ¿Qué porcentaje de mis gastos son 'por amor'? 💕")

monto_por_amor = GASTOS.group_by("Amor").agg(pl.col("Monto").sum().alias("Monto"))
total_general = monto_por_amor.select(pl.col("Monto").sum()).item()

monto_por_amor = monto_por_amor.with_columns(
    (pl.col("Monto") / total_general * 100).alias("Porcentaje")
)

col_normal, col_amor = st.columns(2)
for fila in monto_por_amor.iter_rows(named=True):
    columna = col_amor if fila["Amor"] == 1 else col_normal
    etiqueta = "Por amor 💕" if fila["Amor"] == 1 else "Gasto normal"
    with columna:
        st.metric(etiqueta, f"{fila['Porcentaje']:.1f}%", f"S/ {fila['Monto']:,.2f}")

st.divider()

# ---- 4. ¿Me pasé del presupuesto en alguna categoría? ----------------------
# Métodos: .join() / .fill_null() / .with_columns() / .iter_rows() /
#          st.progress() / st.error() / n_unique()
#
# OJO: el presupuesto es MENSUAL (ej. "Comida: 500" es para UN mes), pero
# GASTOS acumula VARIOS meses (abril, mayo, junio...). Si comparamos el
# gasto TOTAL acumulado contra el presupuesto de un solo mes, vamos a
# parecer sobregirados aunque en realidad estemos bien mes a mes.
#
# La solución: calculamos el GASTO PROMEDIO MENSUAL por categoría (total
# gastado / número de meses distintos que hay en los datos) y comparamos
# ESO contra el presupuesto mensual. Así seguimos sin depender de "un mes
# puntual" (eso lo deja para el Dashboard interactivo), pero la comparación
# es justa.
#
# .join(..., how="left")  -> se queda con TODAS las categorías del
#                             presupuesto, aunque no hayan tenido gastos
# .fill_null(0)            -> si una categoría no tuvo gastos, el join deja
#                             un valor nulo; lo reemplazamos por 0
# .with_columns(...)        -> calculamos qué % del presupuesto se usó
st.subheader("4. ¿Me paso del presupuesto en alguna categoría, en un mes típico?")

# n_unique() cuenta cuántos meses distintos hay en los datos (ej. 3, si
# tenemos abril, mayo y junio).
n_meses = GASTOS.select(pl.col("Mes").n_unique()).item()
st.caption(f"Calculado como el promedio de {n_meses} meses de datos.")

gasto_promedio_mensual_por_categoria = GASTOS.group_by("Categoría").agg(
    (pl.col("Monto").sum() / n_meses).alias("Gastado")
)

# La tabla de presupuesto trae una fila "Total" que no es una categoría de
# gasto real, así que la sacamos antes de cruzar los datos.
presupuesto_categorias = PRESUPUESTO.filter(pl.col("Categoría") != "Total")

comparacion = (
    presupuesto_categorias.join(
        gasto_promedio_mensual_por_categoria, on="Categoría", how="left"
    )
    .fill_null(0)
    .with_columns((pl.col("Gastado") / pl.col("Presupuesto")).alias("pct"))
)

for fila in comparacion.iter_rows(named=True):
    pct = min(max(fila["pct"], 0.0), 1.0)  # st.progress necesita un valor 0..1
    st.write(
        f"**{fila['Categoría']}** — S/ {fila['Gastado']:,.2f} promedio/mes de "
        f"S/ {fila['Presupuesto']:,.2f} presupuestados"
    )
    st.progress(pct)
    if fila["pct"] > 1:
        st.error(f"⚠️ En promedio, te pasas del presupuesto en {fila['Categoría']}")

st.divider()


# ==============================================================================
# PASO 5: DASHBOARD INTERACTIVO
# ==============================================================================
# Acá es donde SÍ filtramos por mes (entre otras cosas), en vez de tenerlo
# como una pregunta de negocio fija más arriba.
st.header("🎛️ Dashboard interactivo")
st.markdown("Usá los filtros de la izquierda para explorar tus gastos.")

# ---- Widgets simples de una sola opción -------------------------------------
# Métodos: st.checkbox() / st.radio()
with st.sidebar:
    st.header("🔍 Filtros")

    # st.checkbox(): la opción más simple de todas. Devuelve True o False.
    solo_amor = st.checkbox("Mostrar solo gastos 'Amor' 💕", value=False)

    # st.radio(): elegir UNA sola opción entre pocas, mostradas todas a la vez.
    orden = st.radio(
        "Ordenar tabla por",
        options=["Fecha", "Monto"],
        horizontal=True,
    )

    # ---- Widgets de selección múltiple, armados a partir de los datos ------
    # Métodos: pl.col() / .select() / .unique() / .sort() / .to_series() /
    #          .to_list() / st.multiselect()
    categorias_disponibles = (
        GASTOS.select(pl.col("Categoría"))
        .unique()
        .sort("Categoría")
        .to_series()
        .to_list()
    )

    # st.multiselect(): elegir VARIAS opciones de una lista.
    # `default=categorias_disponibles` hace que arranque con TODAS
    # seleccionadas. Sin `default`, arranca vacío -> el filtro no muestra
    # nada hasta que el usuario elija algo a mano.
    categorias_seleccionadas = st.multiselect(
        "Categorías",
        options=categorias_disponibles,
        default=categorias_disponibles,
    )

    # Acá es donde se filtra por mes -> reemplaza a las preguntas de negocio
    # "de este mes" que sacamos del paso 4.
    meses_disponibles = (
        GASTOS.select(pl.col("Mes")).unique().sort("Mes").to_series().to_list()
    )
    meses_seleccionados = st.multiselect(
        "Mes",
        options=meses_disponibles,
        default=meses_disponibles,
    )

    # ---- Widgets numéricos ---------------------------------------------------
    # Métodos: pl.col().min() / .max() / .item() / st.slider()
    #
    # st.slider() SÍ sirve para números, porque interpola entre un mínimo y
    # un máximo. Para texto o categorías la herramienta correcta es
    # st.multiselect (como arriba), no un slider.
    monto_minimo = GASTOS.select(pl.col("Monto").min()).item()
    monto_maximo = GASTOS.select(pl.col("Monto").max()).item()

    rango_monto = st.slider(
        "Rango de monto (S/)",
        min_value=float(monto_minimo),
        max_value=float(monto_maximo),
        value=(float(monto_minimo), float(monto_maximo)),
    )

# ---- Aplicar los filtros con polars -----------------------------------------
# Métodos: .filter() / pl.col().is_in() / pl.col().is_between() / .sort()
gastos_filtrados = GASTOS.filter(
    pl.col("Categoría").is_in(categorias_seleccionadas)
    & pl.col("Mes").is_in(meses_seleccionados)
    & pl.col("Monto").is_between(rango_monto[0], rango_monto[1])
)

if solo_amor:
    gastos_filtrados = gastos_filtrados.filter(pl.col("Amor") == 1)

gastos_filtrados = gastos_filtrados.sort(orden)

# ---- Layout en columnas y métricas (KPIs) -----------------------------------
# Métodos: st.columns() / st.metric() / pl.col().sum() / .item() / .height
col1, col2, col3 = st.columns(3)

total_gastado = gastos_filtrados.select(pl.col("Monto").sum()).item() or 0.0
total_presupuesto = PRESUPUESTO.select(pl.col("Presupuesto").sum()).item() or 0.0
diferencia = total_presupuesto - total_gastado
n_transacciones = gastos_filtrados.height  # .height es un atributo, no un método

with col1:
    st.metric("Total gastado", f"S/ {total_gastado:,.2f}")
with col2:
    st.metric(
        "Vs. presupuesto",
        f"S/ {total_presupuesto:,.2f}",
        delta=f"S/ {diferencia:,.2f} disponible"
        if diferencia >= 0
        else f"S/ {abs(diferencia):,.2f} excedido",
        delta_color="normal" if diferencia >= 0 else "inverse",
    )
with col3:
    st.metric("N° de transacciones", n_transacciones)

# ---- Gráfico de barras: gasto por categoría (según filtros) ----------------
# Métodos: .group_by() / .agg() / .sort() / st.bar_chart()
st.subheader("Gasto por categoría (según filtros)")

gasto_por_categoria_filtrado = (
    gastos_filtrados.group_by("Categoría")
    .agg(pl.col("Monto").sum().alias("Monto"))
    .sort("Monto", descending=True)
)
st.bar_chart(gasto_por_categoria_filtrado, x="Categoría", y="Monto")

# ---- Tabla detallada ---------------------------------------------------------
# Métodos: st.dataframe() con column_config
st.subheader("Transacciones filtradas")

st.dataframe(
    gastos_filtrados,
    width="stretch",
    column_config={
        "Monto": st.column_config.NumberColumn("Monto", format="S/ %.2f"),
        "Amor": st.column_config.CheckboxColumn("¿Amor?"),
    },
    hide_index=True,
)

# ---- Evolución mensual (gráfico de líneas) -----------------------------------
# Métodos: .group_by() / .agg() / .sort() / st.line_chart()
st.subheader("Evolución mensual")

gasto_por_mes_filtrado = (
    gastos_filtrados.group_by("Mes")
    .agg(pl.col("Monto").sum().alias("Monto"))
    .sort("Mes")
)
st.line_chart(gasto_por_mes_filtrado, x="Mes", y="Monto")

# ---- Descargar CSV filtrado ---------------------------------------------------
# Métodos: .write_csv() / st.download_button()
#
# .write_csv() genera el CSV como texto; lo codificamos a bytes porque
# st.download_button() los necesita en ese formato.
csv_bytes = gastos_filtrados.write_csv().encode("utf-8")
st.download_button(
    "⬇️ Descargar CSV filtrado",
    data=csv_bytes,
    file_name="gastos_filtrados.csv",
    mime="text/csv",
)