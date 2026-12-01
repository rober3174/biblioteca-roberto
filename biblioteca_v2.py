import os
import sqlite3
import uuid
import pandas as pd
import streamlit as st

# ==================================
# CONFIGURACIÓN
# ==================================

st.set_page_config(
    page_title="Biblioteca Roberto",
    page_icon="📚",
    layout="wide"
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "biblioteca.db")
PORTADAS_DIR = os.path.join(BASE_DIR, "portadas")

os.makedirs(PORTADAS_DIR, exist_ok=True)

# ==================================
# BASE DE DATOS
# ==================================

conn = sqlite3.connect(
    DB_PATH,
    check_same_thread=False
)

cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS libros (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    autor TEXT NOT NULL,
    editorial TEXT,
    isbn TEXT,
    anio INTEGER,
    genero TEXT,
    ubicacion TEXT,
    valoracion INTEGER,
    portada TEXT,
    leido TEXT
)
""")

# Migración: la primera versión no tenía la valoración.
columnas = {
    fila[1]
    for fila in cursor.execute("PRAGMA table_info(libros)").fetchall()
}

if "valoracion" not in columnas:
    cursor.execute(
        "ALTER TABLE libros ADD COLUMN valoracion INTEGER DEFAULT 3"
    )

conn.commit()

# ==================================
# FUNCIONES
# ==================================

def insertar_libro(
    titulo,
    autor,
    editorial,
    isbn,
    anio,
    genero,
    ubicacion,
    valoracion,
    portada,
    leido
):

    cursor.execute("""
    INSERT INTO libros (
        titulo,
        autor,
        editorial,
        isbn,
        anio,
        genero,
        ubicacion,
        valoracion,
        portada,
        leido
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        titulo,
        autor,
        editorial,
        isbn,
        anio,
        genero,
        ubicacion,
        valoracion,
        portada,
        leido
    ))

    conn.commit()


def obtener_libros():

    cursor.execute("""
    SELECT
        id,
        titulo,
        autor,
        editorial,
        isbn,
        anio,
        genero,
        ubicacion,
        valoracion,
        portada,
        leido
    FROM libros
    ORDER BY titulo
    """)

    return cursor.fetchall()


def eliminar_libro(id_libro):

    cursor.execute(
        "SELECT portada FROM libros WHERE id = ?",
        (id_libro,)
    )
    fila = cursor.fetchone()

    if fila and fila[0]:
        ruta = os.path.join(PORTADAS_DIR, fila[0])
        if os.path.isfile(ruta):
            os.remove(ruta)

    cursor.execute("""
    DELETE FROM libros
    WHERE id = ?
    """, (id_libro,))

    conn.commit()


# ==================================
# CABECERA
# ==================================

st.title("📚 Biblioteca Roberto v2")

# ==================================
# ESTADÍSTICAS
# ==================================

libros = obtener_libros()

total = len(libros)

leidos = len(
    [x for x in libros if x[10] == "Sí"]
)

pendientes = total - leidos

if total > 0:

    valoracion_media = round(
        sum(libro[8] for libro in libros)
        / total,
        2
    )

else:

    valoracion_media = 0

col1, col2, col3, col4 = st.columns(4)

with col1:

    st.metric(
        "Total libros",
        total
    )

with col2:

    st.metric(
        "Leídos",
        leidos
    )

with col3:

    st.metric(
        "Pendientes",
        pendientes
    )

with col4:

    st.metric(
        "Valoración media",
        valoracion_media
    )

st.divider()

# ==================================
# FORMULARIO
# ==================================

st.header("Nuevo libro")

with st.form("formulario_libro"):

    titulo = st.text_input("Título")

    autor = st.text_input("Autor")

    editorial = st.text_input("Editorial")

    isbn = st.text_input("ISBN")

    anio = st.number_input(
        "Año",
        min_value=0,
        max_value=2100,
        value=2024
    )

    genero = st.selectbox(
        "Género",
        [
            "Novela",
            "Ensayo",
            "Historia",
            "Ciencia",
            "Tecnología",
            "Biografía",
            "Otros"
        ]
    )

    ubicacion = st.text_input(
        "Ubicación",
        placeholder="Despacho - Estantería 2 - Balda 3"
    )

    valoracion = st.slider(
        "Valoración",
        min_value=1,
        max_value=5,
        value=3
    )


    portada = st.file_uploader(
        "Portada",
        type=["jpg", "jpeg", "png"]
    )

    leido = st.selectbox(
        "¿Leído?",
        ["Sí", "No"]
    )

    guardar = st.form_submit_button("Guardar")

if guardar:

    if titulo.strip() and autor.strip():

        nombre_portada = ""

        if portada:

            extension = os.path.splitext(portada.name)[1].lower()
            nombre_portada = f"{uuid.uuid4().hex}{extension}"

            ruta = os.path.join(
                PORTADAS_DIR,
                nombre_portada
            )

            with open(ruta, "wb") as f:
                f.write(
                    portada.getbuffer()
                )

        insertar_libro(
            titulo.strip(),
            autor.strip(),
            editorial,
            isbn,
            anio,
            genero,
            ubicacion,
            valoracion,
            nombre_portada,
            leido
        )

        st.success(
            "Libro guardado correctamente"
        )

        st.rerun()

    else:

        st.error(
            "Título y Autor son obligatorios"
        )

# ==================================
# BÚSQUEDA
# ==================================

st.header("Buscar")

texto_busqueda = st.text_input(
    "Título, Autor o ISBN"
)

libros = obtener_libros()

if texto_busqueda:

    texto = texto_busqueda.lower()

    libros = [

        libro

        for libro in libros

        if texto in libro[1].lower()
        or texto in libro[2].lower()
        or (libro[4] and texto in libro[4].lower())
    ]

# ==================================
# TABLA
# ==================================

st.header("Mis libros")

if libros:

    df = pd.DataFrame(
        libros,
        columns=[
            "ID",
            "Título",
            "Autor",
            "Editorial",
            "ISBN",
            "Año",
            "Género",
            "Ubicación",
            "Valoración",
            "Portada",
            "Leído"
        ]
    )

    st.dataframe(
        df,
        width="stretch"
    )

    st.subheader(
        "Detalle de libros"
    )

    for libro in libros:

        with st.expander(
            f"{libro[1]} - {libro[2]}"
        ):

            st.write(
                f"ISBN: {libro[4]}"
            )

            st.write(
                f"Ubicación: {libro[7]}"
            )

            st.write(
                f"Valoración: {'⭐' * (libro[8] or 0)}"
            )

            st.write(
                f"Leído: {libro[10]}"
            )

            if libro[9]:

                ruta = os.path.join(
                    PORTADAS_DIR,
                    libro[9]
                )

                if os.path.exists(ruta):

                    st.image(
                        ruta,
                        width=200
                    )

    st.subheader(
        "Eliminar libro"
    )

    id_eliminar = st.number_input(
        "ID del libro",
        min_value=1,
        step=1
    )

    if st.button("Eliminar"):

        eliminar_libro(
            id_eliminar
        )

        st.success(
            "Libro eliminado"
        )

        st.rerun()

else:

    st.info(
        "No hay libros registrados"
    )