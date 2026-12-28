import streamlit as st
from supabase import create_client

st.title("Prueba de conexión Supabase")

url = st.secrets["SUPABASE_URL"]
key = st.secrets["SUPABASE_KEY"]

try:
    supabase = create_client(url, key)

    respuesta = (
        supabase.table("libros")
        .select("id")
        .limit(1)
        .execute()
    )

    st.success("Conexión con Supabase establecida")

    st.write("La consulta se ha ejecutado correctamente.")

except Exception as error:

    st.error("No se ha podido completar la conexión.")

    st.write(str(error))