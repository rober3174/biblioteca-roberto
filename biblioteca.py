import os
import sqlite3
import pandas as pd
import streamlit as st

# =========================
# CONFIGURACIÓN INICIAL
# =========================

os.makedirs("portadas", exist_ok=True)

conn = sqlite3.connect(
    "biblioteca.db",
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
    portada TEXT,
    leido TEXT
)
""")

conn.commit()

# =========================
# FUNCIONES
# =========================

def insertar_libro(
    titulo,
    autor,
    editorial,
    isbn,
    anio,
    genero,
    ubicacion,
    portada,
    leido
):
    cursor.execute("""
    INSERT INTO libros
    (
        titulo,
        autor,
        editorial,
        isbn,
        anio,
        genero,
        ubicacion,
        portada,
        leido
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
    (
        titulo,
        autor,
        editorial,
        isbn,
        anio,
        genero,
        ubicacion,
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
        portada,
        leido
    FROM libros
    ORDER BY titulo
    """)

    return cursor.fetchall()


def eliminar_libro(id_libro):

    cursor.execute("""
    DELETE FROM libros
    WHERE id = ?
    """, (id_libro,))

    conn.commit()


# =========================
# INTERFAZ
# =========================

st.set_page_config(
    page_title="Biblioteca Roberto v2",
    page_icon="📚",
    layout="wide"
)

st.title("📚 Biblioteca Roberto")

# =========================
# NUEVO LIBRO
# =========================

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
        placeholder="Salón - Trastero - Balda"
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

    if titulo and autor:

        nombre_portada = ""

        if portada is not None:

            nombre_portada = portada.name

            ruta_portada = os.path.join(
                "portadas",
                nombre_portada
            )

            with open(ruta_portada, "wb") as f:
                f.write(portada.getbuffer())

        insertar_libro(
            titulo,
            autor,
            editorial,
            isbn,
            anio,
            genero,
            ubicacion,
            nombre_portada,
            leido
        )

        st.success("Libro guardado correctamente")

    else:

        st.error(
            "Título y Autor son obligatorios"
        )

# =========================
# BÚSQUEDA
# =========================

st.header("Buscar")

texto_busqueda = st.text_input(
    "Buscar por título, autor o ISBN"
)

libros = obtener_libros()

if texto_busqueda:

    libros = [

        libro

        for libro in libros

        if texto_busqueda.lower() in libro[1].lower()
        or texto_busqueda.lower() in libro[2].lower()
        or (
            libro[4]
            and texto_busqueda.lower()
            in libro[4].lower()
        )
        or (
            libro[7]
            and texto_busqueda.lower()
            in libro[7].lower()
        )
    ]

# =========================
# LISTADO
# =========================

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
            "Portada",
            "Leído"
        ]
    )

    st.dataframe(
        df,
        width="stretch",
        alt="Listado de libros de la biblioteca"
    )

    st.subheader("Detalle")

    for libro in libros:

        with st.expander(
            f"{libro[1]} - {libro[2]}"
        ):

            st.write(f"Autor: {libro[2]}")
            st.write(f"Editorial: {libro[3]}")
            st.write(f"ISBN: {libro[4]}")
            st.write(f"Año: {libro[5]}")
            st.write(f"Género: {libro[6]}")
            st.write(f"Ubicación: {libro[7] or 'No especificada'}")
            st.write(f"Leído: {libro[9]}")

            if libro[8]:
                ruta_portada = os.path.join(
                    "portadas",
                    libro[8]
                )

                if os.path.exists(ruta_portada):

                    st.image(
                        ruta_portada,
                        width=200,
                        alt=f"Portada de {libro[1]}"
                    )

    st.subheader("Eliminar libro")

    id_eliminar = st.number_input(
        "ID del libro",
        min_value=1,
        step=1
    )

    if st.button("Eliminar"):

        eliminar_libro(id_eliminar)

        st.success(
            "Libro eliminado correctamente"
        )

        st.rerun()

else:

    st.info(
        "No hay libros registrados"
    )