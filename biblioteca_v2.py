import hashlib
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date
import pandas as pd
import streamlit as st
from PIL import Image
import zxingcpp
from supabase import create_client
from supabase.lib.client_options import SyncClientOptions

# ==================================
# CONFIGURACIÓN
# ==================================

st.set_page_config(
    page_title="Biblioteca Roberto",
    page_icon="📚",
    layout="wide"
)

st.session_state.setdefault("isbn_busqueda", "")
st.session_state.setdefault("titulo_libro", "")
st.session_state.setdefault("autor_libro", "")
st.session_state.setdefault("editorial_libro", "")
st.session_state.setdefault("isbn_libro", "")
st.session_state.setdefault("anio_libro", 0)
st.session_state.setdefault("portada_openlibrary", "")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PORTADAS_DIR = os.path.join(BASE_DIR, "portadas")

os.makedirs(PORTADAS_DIR, exist_ok=True)

# ==================================
# BASE DE DATOS
# ==================================

@st.cache_resource
def obtener_cliente_supabase():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(
        url,
        key,
        options=SyncClientOptions(
            persist_session=False,
            auto_refresh_token=False
        )
    )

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
    prestado,
    prestado_a,
    fecha_prestamo,
    leido
):
    supabase = obtener_cliente_supabase()
    supabase.table("libros").insert({
        "titulo": titulo,
        "autor": autor,
        "editorial": editorial,
        "isbn": isbn,
        "anio": anio,
        "genero": genero,
        "ubicacion": ubicacion,
        "valoracion": valoracion,
        "portada": portada,
        "prestado": prestado,
        "prestado_a": prestado_a,
        "fecha_prestamo": (
            fecha_prestamo.isoformat()
            if hasattr(fecha_prestamo, "isoformat")
            else fecha_prestamo
        ),
        "leido": leido
    }).execute()


def obtener_libros():
    try:
        respuesta = (
            obtener_cliente_supabase()
            .table("libros")
            .select(
                "id,titulo,autor,editorial,isbn,anio,genero,"
                "ubicacion,valoracion,portada,prestado,"
                "prestado_a,fecha_prestamo,leido"
            )
            .order("titulo")
            .execute()
        )
    except Exception as error:
        st.error(
            "No se pudo conectar con Supabase. "
            "Comprueba la tabla, los permisos y las políticas RLS."
        )
        st.caption(str(error))
        return []

    return [
        (
            fila.get("id"),
            fila.get("titulo") or "",
            fila.get("autor") or "",
            fila.get("editorial") or "",
            fila.get("isbn") or "",
            fila.get("anio") or 0,
            fila.get("genero") or "",
            fila.get("ubicacion") or "",
            fila.get("valoracion") or 0,
            fila.get("portada") or "",
            fila.get("prestado") or "No",
            fila.get("prestado_a") or "",
            fila.get("fecha_prestamo") or "",
            fila.get("leido") or "No"
        )
        for fila in respuesta.data
    ]


def eliminar_libro(id_libro):
    supabase = obtener_cliente_supabase()
    respuesta = (
        supabase.table("libros")
        .select("portada")
        .eq("id", id_libro)
        .execute()
    )

    if respuesta.data and respuesta.data[0].get("portada"):
        portada = respuesta.data[0]["portada"]
        ruta = os.path.join(PORTADAS_DIR, portada)
        if os.path.isfile(ruta):
            os.remove(ruta)

    supabase.table("libros").delete().eq("id", id_libro).execute()


def actualizar_libro(
    id_libro,
    titulo,
    autor,
    editorial,
    isbn,
    anio,
    genero,
    ubicacion,
    valoracion,
    prestado,
    prestado_a,
    fecha_prestamo,
    leido
):
    obtener_cliente_supabase().table("libros").update({
        "titulo": titulo,
        "autor": autor,
        "editorial": editorial,
        "isbn": isbn,
        "anio": anio,
        "genero": genero,
        "ubicacion": ubicacion,
        "valoracion": valoracion,
        "prestado": prestado,
        "prestado_a": prestado_a,
        "fecha_prestamo": (
            fecha_prestamo.isoformat()
            if hasattr(fecha_prestamo, "isoformat")
            else fecha_prestamo
        ),
        "leido": leido
    }).eq("id", id_libro).execute()

def buscar_isbn_openlibrary(isbn):

    parametros = urllib.parse.urlencode({
        "bibkeys": f"ISBN:{isbn}",
        "format": "json",
        "jscmd": "data"
    })
    url = (
        "https://openlibrary.org/api/books?"
        f"{parametros}"
    )
    solicitud = urllib.request.Request(
        url,
        headers={"User-Agent": "BibliotecaRoberto/1.0"}
    )

    with urllib.request.urlopen(solicitud, timeout=15) as respuesta:
        datos = json.load(respuesta)

    clave = f"ISBN:{isbn}"

    if clave not in datos:
        return None

    libro = datos[clave]
    autores = libro.get("authors") or []
    editoriales = libro.get("publishers") or []
    fecha_publicacion = str(libro.get("publish_date", ""))
    anio_encontrado = re.search(r"\b\d{4}\b", fecha_publicacion)
    anio = int(anio_encontrado.group()) if anio_encontrado else 0
    if not 0 <= anio <= 2100:
        anio = 0

    portada = libro.get("cover") or {}

    return {
        "titulo": libro.get("title", ""),
        "autor": autores[0].get("name", "") if autores else "",
        "anio": anio,
        "editorial": editoriales[0].get("name", "") if editoriales else "",
        "portada": portada.get("large", "")
    }


def descargar_portada_openlibrary(url):
    partes_url = urllib.parse.urlsplit(url)
    if (
        partes_url.scheme != "https"
        or partes_url.hostname != "covers.openlibrary.org"
    ):
        raise ValueError("La URL de la portada no es válida.")

    solicitud = urllib.request.Request(
        url,
        headers={"User-Agent": "BibliotecaRoberto/1.0"}
    )
    with urllib.request.urlopen(solicitud, timeout=15) as respuesta:
        return respuesta.read()


def consultar_isbn_y_rellenar_formulario(isbn_consulta):
    st.session_state.titulo_libro = ""
    st.session_state.autor_libro = ""
    st.session_state.editorial_libro = ""
    st.session_state.isbn_libro = ""
    st.session_state.anio_libro = 0
    st.session_state.portada_openlibrary = ""

    try:
        datos = buscar_isbn_openlibrary(isbn_consulta)
    except (urllib.error.URLError, TimeoutError, ValueError) as error:
        st.error(
            f"No se pudieron consultar los datos de OpenLibrary: {error}"
        )
        return

    if datos:
        st.session_state.titulo_libro = datos["titulo"]
        st.session_state.autor_libro = datos["autor"]
        st.session_state.editorial_libro = datos["editorial"]
        st.session_state.isbn_libro = isbn_consulta
        st.session_state.anio_libro = datos["anio"]
        st.session_state.portada_openlibrary = datos["portada"]
        st.success("Datos encontrados y añadidos al formulario.")
    else:
        st.error("ISBN no encontrado")


# ==================================
# CABECERA
# ==================================

st.title("📚 Biblioteca Roberto")

# Variables de sesión

if "isbn_auto" not in st.session_state:
    st.session_state.isbn_auto = ""

if "titulo_auto" not in st.session_state:
    st.session_state.titulo_auto = ""

if "autor_auto" not in st.session_state:
    st.session_state.autor_auto = ""

if "editorial_auto" not in st.session_state:
    st.session_state.editorial_auto = ""

if "portada_auto" not in st.session_state:
    st.session_state.portada_auto = ""

st.session_state.setdefault("ultima_foto_isbn", "")

# ==================================
# ESTADÍSTICAS
# ==================================

libros = obtener_libros()

total = len(libros)

leidos = len(
    [x for x in libros if x[13] == "Sí"]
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

st.header("📷 Escanear ISBN")

foto = st.camera_input(
    "Apunta al código de barras del libro"
)

if foto is not None:

    huella_foto = hashlib.sha256(foto.getvalue()).hexdigest()
    imagen = Image.open(foto)
    codigos = zxingcpp.read_barcodes(imagen)

    if codigos:

        isbn_detectado = (
            codigos[0]
            .text
        )

        st.success(f"ISBN detectado: {isbn_detectado}")

        if huella_foto != st.session_state.ultima_foto_isbn:
            st.session_state.ultima_foto_isbn = huella_foto
            st.session_state.isbn_auto = isbn_detectado
            st.session_state.isbn_busqueda = isbn_detectado
            consultar_isbn_y_rellenar_formulario(isbn_detectado)
    elif huella_foto != st.session_state.ultima_foto_isbn:
        st.session_state.ultima_foto_isbn = huella_foto
        st.warning("No se detectó ningún código de barras en la imagen.")

st.header("🔍 Buscar libro por ISBN")

st.text_input("ISBN a consultar", key="isbn_busqueda")

if st.button("Buscar ISBN", key="buscar_isbn"):
    isbn_consulta = st.session_state.isbn_busqueda.strip()

    if not isbn_consulta:
        st.error("Introduce un ISBN para buscar.")
    else:
        consultar_isbn_y_rellenar_formulario(isbn_consulta)

st.header("Nuevo libro")

with st.form("formulario_libro"):

    titulo = st.text_input("Título", key="titulo_libro")
    autor = st.text_input("Autor", key="autor_libro")
    editorial = st.text_input("Editorial", key="editorial_libro")
    isbn = st.text_input("ISBN", key="isbn_libro")
    anio = st.number_input(
        "Año",
        min_value=0,
        max_value=2100,
        key="anio_libro"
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

    prestado = st.selectbox(
        "¿Prestado?",
        ["No", "Sí"]
    )

    if prestado == "Sí":
        prestado_a = st.text_input("Prestado a")
        fecha_prestamo = st.date_input("Fecha préstamo")
    else:
        prestado_a = ""
        fecha_prestamo = ""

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

        if portada or st.session_state.portada_openlibrary:
            try:
                if portada:
                    extension = os.path.splitext(portada.name)[1].lower()
                    contenido_portada = portada.getbuffer()
                else:
                    extension = os.path.splitext(
                        urllib.parse.urlsplit(
                            st.session_state.portada_openlibrary
                        ).path
                    )[1].lower()
                    contenido_portada = descargar_portada_openlibrary(
                        st.session_state.portada_openlibrary
                    )

                if extension not in {".jpg", ".jpeg", ".png"}:
                    extension = ".jpg"
                nombre_portada = f"{uuid.uuid4().hex}{extension}"
                ruta = os.path.join(PORTADAS_DIR, nombre_portada)
                with open(ruta, "wb") as archivo:
                    archivo.write(contenido_portada)
            except (
                urllib.error.URLError,
                TimeoutError,
                OSError,
                ValueError
            ) as error:
                st.error(f"No se pudo guardar la portada: {error}")
                nombre_portada = None

        if nombre_portada is not None:
            try:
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
                    prestado,
                    prestado_a,
                    fecha_prestamo,
                    leido
                )
            except Exception as error:
                st.error("No se pudo guardar el libro en Supabase.")
                st.caption(str(error))
            else:
                st.success("Libro guardado correctamente")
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

    # Exportar a Excel

    df_export = pd.DataFrame(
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
            "Prestado",
            "Prestado a",
            "Fecha préstamo",
            "Leído"
        ]
    )

    excel_file = "biblioteca.xlsx"

    df_export.to_excel(
        excel_file,
        index=False
    )

    with open(excel_file, "rb") as f:

        st.download_button(
            label="📥 Exportar a Excel",
            data=f,
            file_name="biblioteca.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    # Tabla principal

    st.dataframe(
        df_export,
        hide_index=True
    )

    st.subheader("Detalle de libros")

    for libro in libros:

        with st.expander(
            f"{libro[1]} - {libro[2]}"
        ):

            st.write(f"ISBN: {libro[4]}")
            st.write(f"Ubicación: {libro[7]}")
            st.write(f"Valoración: {'⭐' * (libro[8] or 0)}")
            st.write(f"Leído: {libro[13]}")

            if libro[9]:

                ruta = os.path.join(
                    PORTADAS_DIR,
                    libro[9]
                )

                if os.path.exists(ruta):

                    st.image(
                        ruta,
                        width=200,
                        alt=f"Portada de {libro[1]}"
                    )

            st.write(f"Prestado: {libro[10]}")
            st.write(f"Prestado a: {libro[11]}")
            st.write(f"Fecha préstamo: {libro[12]}")

    st.subheader("✏️ Editar libro")
    id_editar = st.selectbox(
    "Selecciona un libro",
    options=[libro[0] for libro in libros],
    format_func=lambda x: next(
        libro[1]
        for libro in libros
        if libro[0] == x
    )
)

    libro_editar = next(
        libro
        for libro in libros
        if libro[0] == id_editar
    )

    with st.form("editar_libro"):
        nuevo_titulo = st.text_input(
            "Título",
            value=libro_editar[1],
            key=f"editar_titulo_{id_editar}"
        )
        nuevo_autor = st.text_input(
            "Autor",
            value=libro_editar[2],
            key=f"editar_autor_{id_editar}"
        )
        nueva_editorial = st.text_input(
            "Editorial",
            value=libro_editar[3] or "",
            key=f"editar_editorial_{id_editar}"
        )
        nuevo_isbn = st.text_input(
            "ISBN",
            value=libro_editar[4] or "",
            key=f"editar_isbn_{id_editar}"
        )
        nueva_ubicacion = st.text_input(
            "Ubicación",
            value=libro_editar[7] or "",
            key=f"editar_ubicacion_{id_editar}"
        )
        nueva_valoracion = st.slider(
            "Valoración",
            1,
            5,
            int(libro_editar[8] or 3),
            key=f"editar_valoracion_{id_editar}"
        )
        prestado_actual = libro_editar[10] if libro_editar[10] in ("Sí", "No") else "No"
        nuevo_prestado = st.selectbox(
            "¿Prestado?",
            ["No", "Sí"],
            index=1 if prestado_actual == "Sí" else 0,
            key=f"editar_prestado_{id_editar}"
        )

        if nuevo_prestado == "Sí":
            nuevo_prestado_a = st.text_input(
                "Prestado a",
                value=libro_editar[11] or "",
                key=f"editar_prestado_a_{id_editar}"
            )
            fecha_prestamo_actual = libro_editar[12] or ""
            try:
                fecha_prestamo_valor = date.fromisoformat(fecha_prestamo_actual)
            except (TypeError, ValueError):
                fecha_prestamo_valor = date.today()
            nueva_fecha_prestamo = st.date_input(
                "Fecha préstamo",
                value=fecha_prestamo_valor,
                key=f"editar_fecha_prestamo_{id_editar}"
            )
        else:
            nuevo_prestado_a = ""
            nueva_fecha_prestamo = ""

        actualizar = st.form_submit_button("Guardar cambios")

        if actualizar:
            try:
                actualizar_libro(
                    id_editar,
                    nuevo_titulo,
                    nuevo_autor,
                    nueva_editorial,
                    nuevo_isbn,
                    libro_editar[5],
                    libro_editar[6],
                    nueva_ubicacion,
                    nueva_valoracion,
                    nuevo_prestado,
                    nuevo_prestado_a,
                    nueva_fecha_prestamo.isoformat() if hasattr(nueva_fecha_prestamo, "isoformat") else nueva_fecha_prestamo,
                    libro_editar[13]
                )
            except Exception as error:
                st.error("No se pudo actualizar el libro en Supabase.")
                st.caption(str(error))
            else:
                st.success("Libro actualizado correctamente")
                st.rerun()

    st.subheader("Eliminar libro")

    id_eliminar = st.number_input(
        "ID del libro",
        min_value=1,
        step=1
    )

    if st.button("Eliminar"):
        try:
            eliminar_libro(id_eliminar)
        except Exception as error:
            st.error("No se pudo eliminar el libro en Supabase.")
            st.caption(str(error))
        else:
            st.success("Libro eliminado")
            st.rerun()

else:

    st.info(
        "No hay libros registrados"
    )